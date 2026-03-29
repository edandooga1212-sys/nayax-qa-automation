"""
Nayax QA Platform — Desktop App
One-click launcher for all 4 AI agents + test suites.
"""

import customtkinter as ctk
import tkinter as tk
import threading
import time
import os
import subprocess
from pathlib import Path

import uiautomator2 as u2
from device import get_connected_devices, get_device_info
from tests import ui_sanity, hardware_sanity, transaction_tests, regression_tests

# ── Paths ─────────────────────────────────────────────────────────────────────
APP_DIR  = Path(__file__).parent
KEY_FILE = APP_DIR / ".apikey"

# ── Theme ─────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

PASS_COLOR       = "#2ecc71"
FAIL_COLOR       = "#e74c3c"
INFO_COLOR       = "#3498db"
WARN_COLOR       = "#f39c12"
REGR_COLOR       = "#e67e22"

EXPLORER_COLOR   = "#1a6b9a"
GENERATOR_COLOR  = "#7b2fa0"
SMART_COLOR      = "#b7600a"
PIPELINE_COLOR   = "#1e8449"
ANALYST_COLOR    = "#922b21"

# Hide black console windows from subprocesses on Windows
CREATE_NO_WINDOW = 0x08000000


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🤖 Nayax QA Platform")
        self.geometry("1080x740")
        self.resizable(True, True)
        self.device        = None
        self.device_serial = None
        self._logcat_proc    = None
        self._logcat_running = False
        self._agent_running  = False
        self._agent_btns     = []
        self._test_btns      = []

        self._build_ui()
        self._load_api_key()
        self._refresh_devices()

    # ── UI Layout ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Left sidebar (scrollable) ──────────────────────────────────────────
        self.left = ctk.CTkScrollableFrame(self, width=290, corner_radius=0)
        self.left.pack(side="left", fill="y", padx=0, pady=0)

        # Header
        ctk.CTkLabel(
            self.left, text="🤖  Nayax QA Platform",
            font=("Arial", 16, "bold")
        ).pack(pady=(20, 2))
        ctk.CTkLabel(
            self.left, text="by Edan  ✦  AI-Powered Testing",
            font=("Arial", 10), text_color="gray"
        ).pack(pady=(0, 10))

        self._divider()

        # ── API Key ────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self.left, text="🔑  API Key",
            font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=15, pady=(10, 4))

        self.key_entry = ctk.CTkEntry(
            self.left, placeholder_text="sk-ant-...",
            show="●", height=34, font=("Arial", 11)
        )
        self.key_entry.pack(padx=15, fill="x")

        key_row = ctk.CTkFrame(self.left, fg_color="transparent")
        key_row.pack(padx=15, fill="x", pady=(6, 4))

        self.key_status = ctk.CTkLabel(
            key_row, text="⬤  Not set", text_color="gray", font=("Arial", 11)
        )
        self.key_status.pack(side="left")

        ctk.CTkButton(
            key_row, text="Save", width=64, height=28,
            command=self._save_api_key,
            fg_color="#1e6b3c", hover_color="#27ae60"
        ).pack(side="right")

        self._divider()

        # ── Device ─────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self.left, text="📱  Device",
            font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=15, pady=(10, 4))

        self.device_label = ctk.CTkLabel(
            self.left, text="Scanning...", font=("Arial", 11),
            text_color="gray", wraplength=255
        )
        self.device_label.pack(anchor="w", padx=15, pady=(0, 6))

        ctk.CTkButton(
            self.left, text="↺  Refresh Device",
            command=self._refresh_devices,
            height=30, fg_color="gray30", hover_color="gray40"
        ).pack(padx=15, fill="x", pady=(0, 4))

        self._divider()

        # ── Pixel Agents ───────────────────────────────────────────────────────
        ctk.CTkLabel(
            self.left, text="✦  AI AGENTS  ✦",
            font=("Arial", 13, "bold"), text_color="#a78bfa"
        ).pack(pady=(12, 6))

        agents = [
            ("🗺️   Explorer",      "Maps the app UI",        "--explore",  EXPLORER_COLOR,  "#2471a3"),
            ("✍️   Generator",     "Writes your tests",      "--generate", GENERATOR_COLOR, "#8e44ad"),
            ("⚡   Smart Run",     "Run + auto-diagnose",    "--smart",    SMART_COLOR,     "#d35400"),
            ("🚀   Full Pipeline", "All 4 agents go!",       "--all",      PIPELINE_COLOR,  "#1e8449"),
            ("🔍   Analyst",       "Diagnose failures",      "--analyze",  ANALYST_COLOR,   "#c0392b"),
        ]

        for label, tip, flag, color, hover in agents:
            btn = ctk.CTkButton(
                self.left,
                text=f"{label}\n          {tip}",
                command=lambda f=flag: self._run_agent(f),
                height=54, anchor="w",
                fg_color=color, hover_color=hover,
                font=("Arial", 12, "bold"),
                corner_radius=10
            )
            btn.pack(padx=15, pady=4, fill="x")
            self._agent_btns.append(btn)

        self._divider()

        # ── Test Suites ────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self.left, text="🧪  TEST SUITES",
            font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=15, pady=(10, 6))

        suite_buttons = [
            ("▶   UI / UX Tests",      "ui",         None,      None),
            ("▶   Transaction Tests",  "transaction", None,      None),
            ("▶   Hardware Tests",     "hardware",    None,      None),
            ("▶▶  Run ALL Tests",      "all",         "#1a5276", "#2980b9"),
            ("⟳   Regression Test",   "regression",  "#6e2fa0", "#8e44ad"),
        ]

        for text, suite, color, hover in suite_buttons:
            kwargs = dict(
                text=text,
                command=lambda s=suite: self._run_test(s),
                height=40, anchor="w"
            )
            if color:
                kwargs["fg_color"]    = color
                kwargs["hover_color"] = hover
            btn = ctk.CTkButton(self.left, **kwargs)
            btn.pack(padx=15, pady=3, fill="x")
            self._test_btns.append(btn)

        self._divider()

        # ── Utilities ──────────────────────────────────────────────────────────
        ctk.CTkButton(
            self.left, text="💾  Save Baseline",
            command=self._save_baseline, height=34,
            fg_color="gray30", hover_color="gray40"
        ).pack(padx=15, pady=3, fill="x")

        ctk.CTkButton(
            self.left, text="📸  Screenshot",
            command=self._screenshot, height=34
        ).pack(padx=15, pady=3, fill="x")

        self.btn_logcat = ctk.CTkButton(
            self.left, text="📋  Start Logcat",
            command=self._toggle_logcat, height=34,
            fg_color="gray30", hover_color="gray40"
        )
        self.btn_logcat.pack(padx=15, pady=3, fill="x")

        ctk.CTkButton(
            self.left, text="🗑   Clear Log",
            command=self._clear_log, height=34,
            fg_color="gray30", hover_color="gray40"
        ).pack(padx=15, pady=(3, 20), fill="x")

        # ── Right panel ────────────────────────────────────────────────────────
        self.right = ctk.CTkFrame(self)
        self.right.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.summary = ctk.CTkLabel(
            self.right,
            text="Ready — set your API key, connect a device, then pick an agent or test suite.",
            font=("Arial", 12), text_color="gray"
        )
        self.summary.pack(anchor="w", padx=5, pady=(5, 5))

        log_frame = ctk.CTkFrame(self.right, fg_color="transparent")
        log_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.log_box = tk.Text(
            log_frame, font=("Courier", 12), wrap="word",
            bg="#10101e", fg="#d0d0f0", insertbackground="white",
            selectbackground="#2980b9", relief="flat", borderwidth=0,
            state="disabled"
        )
        scrollbar = ctk.CTkScrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scrollbar.set)
        self.log_box.tag_configure("pass",       foreground=PASS_COLOR)
        self.log_box.tag_configure("fail",       foreground=FAIL_COLOR)
        self.log_box.tag_configure("blue",       foreground=INFO_COLOR)
        self.log_box.tag_configure("warn",       foreground=WARN_COLOR)
        self.log_box.tag_configure("regression", foreground=REGR_COLOR)
        self.log_box.tag_configure("agent",      foreground="#a78bfa")
        self.log_box.tag_configure("cost",       foreground="#f1c40f")
        scrollbar.pack(side="right", fill="y")
        self.log_box.pack(side="left", fill="both", expand=True)

        self._log("🤖  Welcome to Nayax QA Platform", color="agent")
        self._log("Set your API key above, connect a device, then pick an agent or test suite.\n")

    def _divider(self):
        ctk.CTkFrame(self.left, height=1, fg_color="gray25").pack(fill="x", padx=15, pady=5)

    # ── API Key ────────────────────────────────────────────────────────────────

    def _load_api_key(self):
        if KEY_FILE.exists():
            key = KEY_FILE.read_text(encoding="utf-8").strip()
            if key:
                self.key_entry.insert(0, key)
                os.environ["ANTHROPIC_API_KEY"] = key
                self.key_status.configure(text="⬤  Key loaded ✓", text_color=PASS_COLOR)
                self._log("API key loaded. All agents are ready.", color="pass")

    def _save_api_key(self):
        key = self.key_entry.get().strip()
        if not key:
            self._log("Enter an API key first.", color="warn")
            return
        KEY_FILE.write_text(key, encoding="utf-8")
        os.environ["ANTHROPIC_API_KEY"] = key
        self.key_status.configure(text="⬤  Key saved ✓", text_color=PASS_COLOR)
        self._log("API key saved. All 4 agents will use this key.", color="pass")

    # ── AI Agents ──────────────────────────────────────────────────────────────

    def _run_agent(self, flag: str):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            self._log("No API key set! Enter your key above and click Save first.", color="fail")
            return
        if self._agent_running:
            self._log("An agent is already running — wait for it to finish.", color="warn")
            return

        self._agent_running = True
        self._set_all_buttons("disabled")

        names = {
            "--explore":  "🗺️  Flow Explorer",
            "--generate": "✍️  Test Generator",
            "--smart":    "⚡  Smart Run",
            "--all":      "🚀  Full Pipeline",
            "--analyze":  "🔍  Failure Analyst",
        }
        name = names.get(flag, flag)

        self._log(f"\n{'═' * 48}", color="agent")
        self._log(f"   Starting  {name}", color="agent")
        self._log(f"{'═' * 48}", color="agent")
        self.summary.configure(text=f"Running {name}...", text_color="#a78bfa")

        threading.Thread(
            target=self._agent_thread, args=(flag, name), daemon=True
        ).start()

    def _agent_thread(self, flag: str, name: str):
        env    = os.environ.copy()
        script = str(APP_DIR / "run_agents.py")

        try:
            proc = subprocess.Popen(
                ["python", script, flag],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(APP_DIR),
                env=env,
                creationflags=CREATE_NO_WINDOW,
            )
            for raw in proc.stdout:
                line = raw.rstrip()
                if not line:
                    continue
                lo = line.lower()
                if "pass" in lo or "✓" in line or "passed" in lo:
                    color = "pass"
                elif "fail" in lo or "error" in lo or "✗" in line:
                    color = "fail"
                elif "cost" in lo or "$" in line:
                    color = "cost"
                elif any(x in line for x in ["═", "─", "Agent", "agent"]):
                    color = "agent"
                else:
                    color = None
                self._log(line, color=color)

            proc.wait()
            if proc.returncode == 0:
                self._log(f"\n✓  {name} finished successfully.", color="pass")
                self.after(0, lambda: self.summary.configure(
                    text=f"{name} — done ✓", text_color=PASS_COLOR
                ))
            else:
                self._log(f"\n⚠  {name} exited with code {proc.returncode}.", color="warn")
                self.after(0, lambda: self.summary.configure(
                    text=f"{name} — check log for details", text_color=WARN_COLOR
                ))

        except FileNotFoundError:
            self._log(
                "Python not found. Make sure Python is installed and in your PATH.",
                color="fail"
            )
        except Exception as e:
            self._log(f"Error running agent: {e}", color="fail")
        finally:
            self._agent_running = False
            self.after(0, lambda: self._set_all_buttons("normal"))

    # ── Device ─────────────────────────────────────────────────────────────────

    def _refresh_devices(self):
        devices = get_connected_devices()
        if not devices:
            self.device_label.configure(text="No device found", text_color=FAIL_COLOR)
            self.device = None
            self._log("No ADB device found. Connect device and try Refresh.", color="warn")
            return
        serial = devices[0]
        info   = get_device_info(serial)
        label  = f"{info['manufacturer']} {info['model']}\nAndroid {info['android_version']}\n{serial}"
        self.device_label.configure(text=label, text_color=PASS_COLOR)
        self.device_serial = serial
        self._log(
            f"Device: {info['manufacturer']} {info['model']} "
            f"(Android {info['android_version']})",
            color="pass"
        )

    def _connect_device(self):
        if not self.device_serial:
            return None
        try:
            return u2.connect(self.device_serial)
        except Exception as e:
            self._log(f"Could not connect to device: {e}", color="fail")
            return None

    # ── Test Suites ────────────────────────────────────────────────────────────

    def _run_test(self, suite):
        if not self.device_serial:
            self._log("No device connected. Connect a device first.", color="warn")
            return
        self._set_all_buttons("disabled")
        threading.Thread(target=self._run_test_thread, args=(suite,), daemon=True).start()

    def _run_test_thread(self, suite):
        device = self._connect_device()
        if not device:
            self.after(0, lambda: self._set_all_buttons("normal"))
            return

        all_results = []

        if suite in ("ui", "all", "regression"):
            self._log("\n── UI/UX Sanity Tests ──────────────────", color="blue")
            all_results.extend(ui_sanity.run(device, self._log))

        if suite in ("transaction", "all", "regression"):
            self._log("\n── Transaction Tests ───────────────────", color="blue")
            all_results.extend(transaction_tests.run(device, self._log))

        if suite in ("hardware", "all", "regression"):
            self._log("\n── Hardware Sanity Tests ───────────────", color="blue")
            all_results.extend(hardware_sanity.run(device, self._log))

        passed = sum(1 for r in all_results if r[0] == "PASS")
        failed = sum(1 for r in all_results if r[0] == "FAIL")
        total  = len(all_results)

        self._log(f"\n{'=' * 45}", color="blue")
        self._log(f"RESULTS: {passed}/{total} passed  |  {failed} failed",
                  color="pass" if failed == 0 else "fail")
        self._log(f"{'=' * 45}\n", color="blue")

        if suite in ("all", "regression") and all_results:
            regressions = regression_tests.run(all_results, self._log)
            if regressions:
                msg   = f"REGRESSION: {len(regressions)} new failure(s)  |  {passed}/{total} passed"
                color = REGR_COLOR
            else:
                msg   = f"Last run: {passed}/{total} passed — No regressions"
                color = PASS_COLOR if failed == 0 else FAIL_COLOR
        else:
            msg   = f"Last run: {passed}/{total} passed  |  {failed} failed"
            color = PASS_COLOR if failed == 0 else FAIL_COLOR

        self.after(0, lambda m=msg, c=color: self.summary.configure(text=m, text_color=c))
        self.after(0, lambda: self._set_all_buttons("normal"))

    # ── Logcat ─────────────────────────────────────────────────────────────────

    def _toggle_logcat(self):
        if self._logcat_running:
            self._stop_logcat()
        else:
            self._start_logcat()

    def _start_logcat(self):
        if not self.device_serial:
            self._log("No device connected.", color="warn")
            return
        self._logcat_running = True
        self.btn_logcat.configure(text="⏹  Stop Logcat", fg_color="#922b21", hover_color="#a93226")
        self._log("── Logcat started (com.nayax.pos) ──────", color="blue")
        threading.Thread(target=self._logcat_thread, daemon=True).start()

    def _stop_logcat(self):
        self._logcat_running = False
        if self._logcat_proc:
            self._logcat_proc.terminate()
            self._logcat_proc = None
        self.btn_logcat.configure(text="📋  Start Logcat", fg_color="gray30", hover_color="gray40")
        self._log("── Logcat stopped ──────────────────────", color="blue")

    def _logcat_thread(self):
        try:
            self._logcat_proc = subprocess.Popen(
                ["adb", "-s", self.device_serial, "logcat",
                 "--pid", self._get_app_pid(), "-v", "time"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, creationflags=CREATE_NO_WINDOW,
            )
            for line in self._logcat_proc.stdout:
                if not self._logcat_running:
                    break
                line = line.rstrip()
                if line:
                    color = "fail" if " E " in line else ("warn" if " W " in line else None)
                    self._log(f"[logcat] {line}", color=color)
        except Exception as e:
            self._log(f"Logcat error: {e}", color="fail")
        finally:
            self._logcat_running = False

    def _get_app_pid(self):
        try:
            r = subprocess.run(
                ["adb", "-s", self.device_serial, "shell", "pidof", "com.nayax.pos"],
                capture_output=True, text=True, creationflags=CREATE_NO_WINDOW,
            )
            return r.stdout.strip() or "0"
        except Exception:
            return "0"

    # ── Screenshot ─────────────────────────────────────────────────────────────

    def _screenshot(self):
        if not self.device_serial:
            self._log("No device connected.", color="warn")
            return
        def _do():
            device = self._connect_device()
            if not device:
                return
            out = APP_DIR / "results" / "screenshots"
            out.mkdir(parents=True, exist_ok=True)
            path = out / f"manual_{int(time.time())}.png"
            device.screenshot(str(path))
            self._log(f"Screenshot saved: {path.name}", color="pass")
        threading.Thread(target=_do, daemon=True).start()

    def _save_baseline(self):
        self._log("Run ALL Tests first — baseline is saved automatically after the run.", color="warn")

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _log(self, msg, color=None):
        def _write():
            self.log_box.configure(state="normal")
            ts   = time.strftime("%H:%M:%S")
            line = f"[{ts}] {msg}\n"
            pos  = self.log_box.index("end-1c")
            self.log_box.insert("end", line)
            if color:
                self.log_box.tag_add(color, pos, self.log_box.index("end-1c"))
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, _write)

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self.summary.configure(text="Log cleared", text_color="gray")

    def _set_all_buttons(self, state):
        def _do():
            for btn in self._agent_btns + self._test_btns:
                btn.configure(state=state)
        self.after(0, _do)


if __name__ == "__main__":
    (APP_DIR / "results" / "screenshots").mkdir(parents=True, exist_ok=True)
    app = App()
    app.mainloop()
