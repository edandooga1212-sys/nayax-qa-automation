"""
agents/ — AI-Powered QA Agent Platform
=======================================
This package contains 4 specialized Claude-powered agents that work together
to form a fully autonomous QA pipeline for the Nayax POS app.

HOW THE PLATFORM WORKS (big picture):
--------------------------------------
Think of these 4 agents like a team of specialists:

  [1] Flow Explorer   → The MAPPER
      Connects to the real device, takes screenshots, reads every
      button and menu it sees, asks Claude "what is this screen?"
      and builds a complete map of the entire app.

  [2] Test Generator  → The WRITER
      Takes the map from the Explorer and the flow documentation,
      asks Claude to write Python test code for each flow,
      and saves it to your tests/ folder automatically.

  [3] QA Decision Agent → The MANAGER
      Runs your test suite, watches what passes and what fails,
      and asks Claude "what should we run next, skip, or retry?"
      Makes intelligent decisions instead of brute-forcing everything.

  [4] Failure Analyst → The DEBUGGER
      When a test fails, it captures the screenshot, the error,
      and the test code, then asks Claude "why did this fail?"
      It gives you a diagnosis and the exact code fix.

PLATFORM FLOW:
--------------
  Explorer maps app → Generator writes tests → Decision Agent runs them
       ↑                                              ↓
       └──────── Failure Analyst fixes failures ──────┘

HOW TO USE:
-----------
  # Run the full pipeline
  python run_agents.py --all

  # Run individual agents
  python run_agents.py --explore       # Map the app
  python run_agents.py --generate      # Generate tests from map
  python run_agents.py --run           # Run tests with AI decisions
  python run_agents.py --analyze       # Analyze latest failures

REQUIREMENTS:
-------------
  pip install anthropic uiautomator2 pillow
  Set your API key: set ANTHROPIC_API_KEY=your-key-here
"""

from .base_agent import BaseAgent
from .flow_explorer import FlowExplorerAgent
from .test_generator import TestGeneratorAgent
from .qa_decision import QADecisionAgent
from .failure_analyst import FailureAnalystAgent
from .platform import NayaxQAPlatform

__all__ = [
    "BaseAgent",
    "FlowExplorerAgent",
    "TestGeneratorAgent",
    "QADecisionAgent",
    "FailureAnalystAgent",
    "NayaxQAPlatform",
]
