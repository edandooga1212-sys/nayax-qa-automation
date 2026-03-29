# Project Index — Active Files

> Old screenshots, build artifacts, and snapshots have been moved to `_archive/`.
> Everything below is the current, active project.

---

## Launch Scripts (Root)
- `Launch QA App.bat`
- `Launch QA App (no console).vbs`
- `Official QA Run.bat`
- `Nayax QA dept.bat`
- `Open QA Dashboard.vbs`
- `nayax_qa_dashboard.html`
- `run-agents.md`

---

## Main Automation — `edans automation test 1/`

### Core Files
- `edans automation test 1/app.py`
- `edans automation test 1/runner.py`
- `edans automation test 1/run_full_suite.py`
- `edans automation test 1/run_tests_cli.py`
- `edans automation test 1/run_agents.py`
- `edans automation test 1/run_tx_only.py`
- `edans automation test 1/config.py`
- `edans automation test 1/device.py`
- `edans automation test 1/FAILED_TESTS.py`

### Agents
- `edans automation test 1/agents/base_agent.py`
- `edans automation test 1/agents/test_generator.py`
- `edans automation test 1/agents/flow_explorer.py`
- `edans automation test 1/agents/failure_analyst.py`
- `edans automation test 1/agents/qa_decision.py`
- `edans automation test 1/agents/platform.py`

### Tests
- `edans automation test 1/tests/` ← all test files live here

### Agent Output / Reports
- `edans automation test 1/agent_output/pipeline_report.json`
- `edans automation test 1/agent_output/pipeline_report.txt`
- `edans automation test 1/agent_output/nova_55f_knowledge.txt`

---

## Device Mapper — `device_mapper/`
- `device_mapper/main.py`
- `device_mapper/mapper.py`
- `device_mapper/navigator.py`
- `device_mapper/analyzer.py`
- `device_mapper/connector.py`
- `device_mapper/config.py`
- `device_mapper/generate_tests.py`
- `device_mapper/gesture_recorder.py`
- `device_mapper/output/map.json`
- `device_mapper/output/nav_graph.json`
- `device_mapper/output/tests/test_nayax_pos.py`
- `device_mapper/output/tests/conftest.py`

---

## QA Agent — `qa_agent/`
- `qa_agent/requirements.txt`

---

## Packaged App — `EdansQATests_Package/`
- `EdansQATests_Package/EdansQATests.exe`
- `EdansQATests_Package/Launch EdansQATests.bat`
- `EdansQATests_Package/recordings/close_day.txt`
- `EdansQATests_Package/recordings/open_day.txt`

---

## Knowledge / Config
- `Knowledge files/nova_55f_knowledge.txt`
- `.mcp.json`
- `.gitignore`

---

## Archived (moved to `_archive/`)
| What | Why |
|------|-----|
| `_archive/screenshots/` | 1,965 device mapper PNGs — ~399 MB |
| `_archive/snapshots/` | 10 `.original` backup test files |
| `_archive/build_artifacts/` | PyInstaller build output |
| `_archive/QA_Deploy_v2/` | Empty unused folder |
| `_archive/video_frames/` | 69 screen recording frames |

---

*Last updated: 2026-03-29 — Organized by Claude Code + claude-flow agents*
