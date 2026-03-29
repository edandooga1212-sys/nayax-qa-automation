"""
base_agent.py — Shared Foundation for All QA Agents
=====================================================
Every agent (Explorer, Generator, Decision, Analyst) inherits from this class.
Think of BaseAgent like a toolbox that all 4 agents share so they don't each
have to re-implement the same plumbing (connecting to Claude, connecting to the
device, taking screenshots, logging, tracking costs, etc).

WHAT THIS FILE TEACHES YOU:
----------------------------
1. How to initialize the Anthropic Python SDK
2. How to make a Claude API call (basic + streaming)
3. How to track token usage and estimate cost
4. How to connect to an Android device via uiautomator2
5. How to capture screenshots and UI element dumps via ADB
6. How to set up structured logging

ANTHROPIC SDK CONCEPTS:
-----------------------
- client.messages.create()  → One complete request → one complete response
- client.messages.stream()  → Same request but response comes as a live stream
                               (better for long outputs, prevents timeouts)
- response.content          → List of content blocks (text, thinking, tool_use)
- response.usage            → How many tokens were used (input + output)
- thinking={type:adaptive}  → Lets Claude reason internally before answering
                               (better for complex decisions)
"""

import os
import sys
import time
import json
import base64
import hashlib
import subprocess
import logging
from datetime import datetime
from pathlib import Path

import anthropic

# ─────────────────────────────────────────────────────────────
# CONSTANTS — used by all agents
# ─────────────────────────────────────────────────────────────

# The Nayax POS app identifiers on the Android device
APP_PACKAGE = "com.nayax.pos"
APP_ACTIVITY = ".features.splash.SplashActivity"

# The resource-ID of the main catalog screen (how we know app is ready)
MAIN_SCREEN_ID = "ecr:id/Phone.ItemsGrid"

# Which Claude models to use for different tasks.
# Opus   = smartest, best for complex reasoning and vision.
# Sonnet = fast + smart, best for code generation and decisions.
# Haiku  = fastest + cheapest, best for simple yes/no decisions (70% cheaper).
MODEL_SMART = "claude-opus-4-6"     # Flow Explorer + Failure Analyst
MODEL_FAST  = "claude-sonnet-4-6"   # Test Generator + QA Decision Agent
MODEL_HAIKU = "claude-haiku-4-5"    # Simple go/no-go decisions, quick checks

# Pricing per million tokens (as of 2026-03)
# Used to estimate cost after each API call.
PRICING = {
    "claude-opus-4-6":   {"input": 5.00,  "output": 25.00},
    "claude-sonnet-4-6": {"input": 3.00,  "output": 15.00},
    "claude-haiku-4-5":  {"input": 1.00,  "output": 5.00},
}

# Where all agent outputs are saved
BASE_DIR   = Path(__file__).parent.parent          # project root
AGENTS_DIR = BASE_DIR / "agents"
OUTPUT_DIR = BASE_DIR / "agent_output"             # maps, reports, generated tests
OUTPUT_DIR.mkdir(exist_ok=True)


# ─────────────────────────────────────────────────────────────
# BASE AGENT CLASS
# ─────────────────────────────────────────────────────────────

class BaseAgent:
    """
    Shared foundation for all 4 QA agents.

    Every agent gets:
      - self.client         → Anthropic API client
      - self.device         → uiautomator2 device connection (lazy-loaded)
      - self.serial         → ADB device serial number
      - self.log            → Python logger (prints to console + file)
      - self.total_tokens   → Running count of tokens used this session
      - self.total_cost_usd → Running cost estimate in USD

    Useful methods every agent inherits:
      - self.ask(prompt, system, model, stream)  → Call Claude API
      - self.screenshot()                        → Base64 PNG from device
      - self.ui_dump()                           → XML element tree from device
      - self.adb(*args)                          → Run any adb shell command
      - self.save_json(data, filename)           → Save dict to agent_output/
      - self.load_json(filename)                 → Load dict from agent_output/
    """

    def __init__(self, name: str, device_serial: str = "af8e6020"):
        """
        Initialize the agent.

        Args:
            name:          Agent name for logging (e.g. "FlowExplorer")
            device_serial: ADB serial of the Nova 55F device.
                           Run 'adb devices' to find yours.
        """
        self.name   = name
        self.serial = device_serial
        self._device = None          # lazy-loaded: only connects when first needed
        self._screenshot_cache = {}  # hash → base64; avoids re-pulling same frame

        # ── Set up the Anthropic client ───────────────────────────────────
        # .apikey file takes priority over env var (env var may be a Claude
        # Code session token that is invalid for direct API use)
        api_key = None
        key_file = BASE_DIR / ".apikey"
        if key_file.exists():
            api_key = key_file.read_text(encoding="utf-8").strip() or None
        if not api_key:
            api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "\n\n  ANTHROPIC_API_KEY is not set!\n"
                "  Either:\n"
                "    set ANTHROPIC_API_KEY=your-key-here   (terminal)\n"
                f"    or save your key to: {BASE_DIR / '.apikey'}\n"
            )
        self.client = anthropic.Anthropic(api_key=api_key)

        # ── Token + cost tracking ─────────────────────────────────────────
        # We accumulate these across the entire agent session so you can
        # see the total cost at the end.
        self.total_input_tokens  = 0
        self.total_output_tokens = 0
        self.total_cost_usd      = 0.0
        self.api_calls           = 0

        # ── Logger setup ──────────────────────────────────────────────────
        # Logs print to console AND to agent_output/<AgentName>.log
        self.log = self._setup_logger(name)

        self.log.info(f"{'='*60}")
        self.log.info(f"  {self.name} Agent initialized")
        self.log.info(f"  Device serial : {self.serial}")
        self.log.info(f"  Smart model   : {MODEL_SMART}")
        self.log.info(f"  Fast model    : {MODEL_FAST}")
        self.log.info(f"{'='*60}")

    # ─────────────────────────────────────────────────────────────
    # ANTHROPIC API — the core of every agent
    # ─────────────────────────────────────────────────────────────

    def ask(
        self,
        prompt: str,
        system: str = "",
        model: str = MODEL_FAST,
        stream: bool = False,
        use_thinking: bool = False,
        image_b64: str = None,
        max_tokens: int = 8192,
    ) -> str:
        """
        Send a message to Claude and return the text response.

        This is the main way every agent talks to Claude.

        HOW A CLAUDE API CALL WORKS:
        -----------------------------
        You send:
          - model     : which Claude model to use
          - max_tokens: maximum response length
          - system    : background instructions / persona for Claude
          - messages  : the conversation so far (always ends with your message)
          - thinking  : optional — lets Claude reason before answering

        You receive:
          - response.content : list of content blocks
              Each block has a .type:
              - "text"     → Claude's actual answer (block.text)
              - "thinking" → Claude's internal reasoning (block.thinking)
              - "tool_use" → Claude wants to call a tool (not used here)
          - response.usage:
              - input_tokens  → tokens in your request
              - output_tokens → tokens in Claude's response

        Args:
            prompt:       What you're asking Claude
            system:       Background instructions (like a persona / role)
            model:        Which Claude model (default: claude-sonnet-4-6)
            stream:       If True, response streams token by token (good for
                          long outputs — prevents HTTP timeouts)
            use_thinking: If True, Claude thinks step-by-step before answering
                          (better for complex decisions, slightly more tokens)
            image_b64:    Optional base64 PNG image to include in the message
                          (Claude can see screenshots!)
            max_tokens:   Max response length in tokens (~4 chars = 1 token)

        Returns:
            Claude's text response as a plain string.
        """
        self.api_calls += 1
        self.log.info(f"  → Calling Claude ({model}) | call #{self.api_calls}")

        # ── Build the message content ─────────────────────────────────────
        # Messages can contain text AND images.
        # If an image is provided, we package it as a vision block.
        if image_b64:
            # Multi-modal message: image + text
            # Claude will literally see the screenshot when reading your prompt.
            content = [
                {
                    "type": "image",
                    "source": {
                        "type":       "base64",
                        "media_type": "image/png",
                        "data":       image_b64,
                    }
                },
                {"type": "text", "text": prompt}
            ]
        else:
            # Text-only message
            content = prompt

        # ── Build the messages list ───────────────────────────────────────
        # The API always takes a list of messages. Even for a single question
        # it's still a list with one item.
        messages = [{"role": "user", "content": content}]

        # ── Optional: adaptive thinking ───────────────────────────────────
        # When use_thinking=True, Claude reasons internally before answering.
        # This is like showing your work — Claude writes out its thought
        # process before giving the final answer.
        # Use it for: complex decisions, diagnosing failures, planning test order.
        thinking_param = {"type": "adaptive"} if use_thinking else None

        # ── Make the API call ─────────────────────────────────────────────
        try:
            if stream:
                # STREAMING MODE: response arrives token by token.
                # Use this for long outputs (>1000 words) to avoid timeouts.
                # .get_final_message() collects all the streaming chunks into
                # one complete Message object.
                text = self._call_streaming(
                    model=model,
                    messages=messages,
                    system=system,
                    max_tokens=max_tokens,
                    thinking=thinking_param,
                )
            else:
                # STANDARD MODE: wait for the full response.
                # Good for short responses (summaries, decisions, labels).
                text = self._call_standard(
                    model=model,
                    messages=messages,
                    system=system,
                    max_tokens=max_tokens,
                    thinking=thinking_param,
                )
        except anthropic.RateLimitError:
            self.log.warning("  Rate limited — waiting 60 seconds...")
            time.sleep(60)
            return self.ask(prompt, system, model, stream, use_thinking, image_b64, max_tokens)
        except anthropic.APIError as e:
            self.log.error(f"  Claude API error: {e}")
            raise

        return text

    def _call_standard(self, model, messages, system, max_tokens, thinking):
        """Standard (non-streaming) Claude call."""
        kwargs = dict(
            model=model,
            max_tokens=max_tokens,
            messages=messages,
        )
        if system:
            kwargs["system"] = system
        if thinking:
            kwargs["thinking"] = thinking

        response = self.client.messages.create(**kwargs)
        self._track_usage(response.usage, model)

        # Extract text from content blocks.
        # Content is a list — we skip thinking blocks and join all text blocks.
        text_parts = [
            block.text for block in response.content
            if block.type == "text"
        ]
        return "\n".join(text_parts)

    def _call_streaming(self, model, messages, system, max_tokens, thinking):
        """
        Streaming Claude call.

        The stream context manager yields events as Claude generates them.
        We print a dot for each token so you can see it's working,
        then call .get_final_message() to get the complete response object
        (which includes the full usage stats).
        """
        kwargs = dict(
            model=model,
            max_tokens=max_tokens,
            messages=messages,
        )
        if system:
            kwargs["system"] = system
        if thinking:
            kwargs["thinking"] = thinking

        text_parts = []
        print("  ", end="", flush=True)  # indent before streaming dots

        with self.client.messages.stream(**kwargs) as stream:
            for text_chunk in stream.text_stream:
                text_parts.append(text_chunk)
                print(".", end="", flush=True)  # progress indicator

            final = stream.get_final_message()

        print()  # newline after streaming dots
        self._track_usage(final.usage, model)

        return "".join(text_parts)

    def _track_usage(self, usage, model: str):
        """
        Record token usage after each API call.
        Accumulates totals and estimates cost in USD.
        """
        inp  = usage.input_tokens
        outp = usage.output_tokens

        self.total_input_tokens  += inp
        self.total_output_tokens += outp

        # Calculate cost for this call
        pricing  = PRICING.get(model, PRICING[MODEL_FAST])
        call_cost = (inp / 1_000_000 * pricing["input"]) + \
                    (outp / 1_000_000 * pricing["output"])
        self.total_cost_usd += call_cost

        self.log.info(
            f"  ← Tokens: {inp} in / {outp} out | "
            f"Call cost: ${call_cost:.4f} | "
            f"Session total: ${self.total_cost_usd:.4f}"
        )

    def cost_summary(self):
        """Print a summary of all token usage for this agent session."""
        self.log.info(f"\n{'─'*50}")
        self.log.info(f"  COST SUMMARY — {self.name}")
        self.log.info(f"  API calls made   : {self.api_calls}")
        self.log.info(f"  Input tokens     : {self.total_input_tokens:,}")
        self.log.info(f"  Output tokens    : {self.total_output_tokens:,}")
        self.log.info(f"  Total cost       : ${self.total_cost_usd:.4f}")
        self.log.info(f"{'─'*50}\n")

    # ─────────────────────────────────────────────────────────────
    # DEVICE INTERACTION — ADB + uiautomator2
    # ─────────────────────────────────────────────────────────────

    @property
    def device(self):
        """
        Lazy device connection.
        The device only connects when first accessed.
        This avoids failing on import if no device is plugged in.
        """
        if self._device is None:
            try:
                import uiautomator2 as u2
                self.log.info(f"  Connecting to device: {self.serial}")
                self._device = u2.connect(self.serial)
                self.log.info("  Device connected ✓")
            except Exception as e:
                self.log.error(f"  Could not connect to device: {e}")
                raise
        return self._device

    def adb(self, *args) -> str:
        """
        Run an ADB shell command and return its stdout output.

        Example:
            self.adb("dumpsys", "battery")
            self.adb("getprop", "ro.product.model")
        """
        result = subprocess.run(
            ["adb", "-s", self.serial, "shell"] + list(args),
            capture_output=True, text=True, timeout=30
        )
        return result.stdout.strip()

    def screenshot(self) -> str:
        """
        Take a screenshot of the device and return it as a base64 PNG string.

        WHY BASE64?
        -----------
        The Claude API accepts images as base64-encoded strings.
        Base64 is a way to represent binary data (like a PNG image) as
        a plain text string that can be sent in a JSON request body.

        Claude can literally SEE this image — it will describe what's on
        the screen just like a human looking at it would.

        Returns:
            Base64-encoded PNG string, or empty string on failure.
        """
        try:
            # Capture screenshot to a temp file on the device, then pull it
            tmp = "/data/local/tmp/qa_screenshot.png"
            self.adb("screencap", "-p", tmp)

            result = subprocess.run(
                ["adb", "-s", self.serial, "pull", tmp, "-"],
                capture_output=True, timeout=15
            )
            if result.returncode == 0 and result.stdout:
                # ── Screenshot caching ────────────────────────────────────
                # Hash the raw PNG bytes. If the screen hasn't changed since
                # the last call, return the cached base64 instead of
                # re-encoding (saves ~10ms and avoids redundant API vision
                # tokens when the frame is identical).
                img_hash = hashlib.md5(result.stdout).hexdigest()
                if img_hash in self._screenshot_cache:
                    self.log.debug("  Screenshot cache hit — screen unchanged")
                    return self._screenshot_cache[img_hash]
                b64 = base64.standard_b64encode(result.stdout).decode("utf-8")
                self._screenshot_cache = {img_hash: b64}  # keep only last frame
                return b64
        except Exception as e:
            self.log.warning(f"  Screenshot failed: {e}")
        return ""

    def screenshot_file(self, filename: str) -> Path:
        """
        Take a screenshot and save it as a PNG file in agent_output/.

        Args:
            filename: e.g. "failure_test_purchase.png"

        Returns:
            Path to the saved file.
        """
        path = OUTPUT_DIR / filename
        try:
            tmp = "/data/local/tmp/qa_screenshot.png"
            self.adb("screencap", "-p", tmp)
            subprocess.run(
                ["adb", "-s", self.serial, "pull", tmp, str(path)],
                capture_output=True, timeout=15, check=True
            )
            self.log.info(f"  Screenshot saved → {path.name}")
        except Exception as e:
            self.log.warning(f"  Screenshot save failed: {e}")
        return path

    def ui_dump(self) -> str:
        """
        Dump the current screen's UI element hierarchy as XML.

        WHY THIS MATTERS:
        -----------------
        Android's accessibility system exposes every visible UI element
        as an XML tree. Each element has:
          - text       : the label (e.g. "OPEN DAY")
          - resource-id: the code identifier (e.g. "com.nayax.pos:id/btn_open_cashier")
          - bounds     : screen coordinates [left,top][right,bottom]
          - clickable  : whether it can be tapped
          - class      : Android widget type (Button, TextView, etc.)

        We send this XML to Claude so it can understand the screen structure
        WITHOUT needing to visually see it (though we also send screenshots).
        Having both is best — the screenshot shows layout/design,
        the XML shows exact element IDs and properties.

        Returns:
            XML string of the current screen hierarchy.
        """
        try:
            tmp = "/data/local/tmp/qa_ui_dump.xml"
            self.adb("uiautomator", "dump", tmp)
            result = subprocess.run(
                ["adb", "-s", self.serial, "pull", tmp, "-"],
                capture_output=True, timeout=15
            )
            if result.returncode == 0:
                return result.stdout.decode("utf-8", errors="replace")
        except Exception as e:
            self.log.warning(f"  UI dump failed: {e}")
        return ""

    def current_app_info(self) -> dict:
        """
        Return the package and activity currently on screen.
        Useful for verifying the right app/screen is active.
        """
        out = self.adb("dumpsys", "window", "windows")
        package  = ""
        activity = ""
        for line in out.splitlines():
            if "mCurrentFocus" in line or "mFocusedApp" in line:
                # Parse "com.nayax.pos/.features.splash.SplashActivity" format
                parts = line.split("/")
                if len(parts) >= 2:
                    pkg_part = parts[0].split()[-1].strip()
                    act_part = parts[1].split("}")[0].strip()
                    package  = pkg_part
                    activity = act_part
                    break
        return {"package": package, "activity": activity}

    # ─────────────────────────────────────────────────────────────
    # FILE I/O — saving and loading agent data
    # ─────────────────────────────────────────────────────────────

    def save_json(self, data: dict, filename: str) -> Path:
        """
        Save a Python dict as a JSON file in agent_output/.

        All agents save their work here so other agents can read it.
        For example, FlowExplorer saves the app map → TestGenerator reads it.

        Args:
            data:     Python dict to save
            filename: e.g. "app_map.json"

        Returns:
            Path to the saved file.
        """
        path = OUTPUT_DIR / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        self.log.info(f"  Saved → {path.name}")
        return path

    def load_json(self, filename: str) -> dict:
        """
        Load a JSON file from agent_output/.

        Returns:
            Python dict, or empty dict if file doesn't exist.
        """
        path = OUTPUT_DIR / filename
        if not path.exists():
            self.log.warning(f"  File not found: {filename}")
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_text(self, text: str, filename: str) -> Path:
        """Save plain text to agent_output/."""
        path = OUTPUT_DIR / filename
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.log.info(f"  Saved → {path.name}")
        return path

    def load_text(self, filename: str) -> str:
        """Load plain text from agent_output/."""
        path = OUTPUT_DIR / filename
        if not path.exists():
            return ""
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    # ─────────────────────────────────────────────────────────────
    # LOGGING
    # ─────────────────────────────────────────────────────────────

    def _setup_logger(self, name: str) -> logging.Logger:
        """
        Create a logger that writes to both console and a log file.
        Each agent gets its own log file: agent_output/<AgentName>.log
        """
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)

        # Avoid duplicate handlers if logger already exists
        if logger.handlers:
            return logger

        fmt = logging.Formatter(
            "%(asctime)s  [%(name)s]  %(message)s",
            datefmt="%H:%M:%S"
        )

        # Console handler — prints to terminal
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        ch.setFormatter(fmt)
        logger.addHandler(ch)

        # File handler — saves to agent_output/AgentName.log
        log_path = OUTPUT_DIR / f"{name}.log"
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(fmt)
        logger.addHandler(fh)

        return logger

    def section(self, title: str):
        """Print a visual section separator in the logs."""
        self.log.info(f"\n{'─'*50}")
        self.log.info(f"  {title}")
        self.log.info(f"{'─'*50}")
