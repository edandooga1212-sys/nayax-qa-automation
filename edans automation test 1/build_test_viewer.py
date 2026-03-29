"""
build_test_viewer.py
Reads all test files in tests/generated/, parses every test case
(both old p1/p2 format and new TC-XXX-000 format),
and writes a self-contained HTML viewer to .claude/test_suite_viewer.html
"""

import os, re

TEST_DIR = os.path.join(os.path.dirname(__file__), "tests", "generated")
OUT_DIR  = os.path.join(os.path.dirname(__file__), ".claude")
OUT_FILE = os.path.join(OUT_DIR, "test_suite_viewer.html")

os.makedirs(OUT_DIR, exist_ok=True)

# ── parser ─────────────────────────────────────────────────────────────────────

def parse_file(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    cases = []

    # ── NEW FORMAT: def tc_xxx_000(): with docstring ───────────────────────────
    # These are nested inside run() but regex doesn't care about indentation
    fn_pat = re.compile(
        r'def (tc_[a-zA-Z0-9_]+)\(\):\s*"""(.*?)"""(.*?)(?=\n\s{4}def |\n\s{4}check\(|\Z)',
        re.DOTALL
    )

    new_cases = list(fn_pat.finditer(text))

    if new_cases:
        for m in new_cases:
            fn_name  = m.group(1)
            docblock = m.group(2).strip()
            body     = m.group(3)

            tc_id = priority = category = what = precond = failure = ""
            steps = []

            lines = docblock.splitlines()
            mode  = None

            for i, raw in enumerate(lines):
                ln = raw.strip()
                # header line: "TC-PUR-001 | P1 CRITICAL | Smoke"
                if re.match(r'TC-[A-Z]+-\d+', ln):
                    parts = [p.strip() for p in ln.split("|")]
                    tc_id    = parts[0] if len(parts) > 0 else ""
                    priority = parts[1] if len(parts) > 1 else ""
                    category = parts[2] if len(parts) > 2 else ""
                    mode = None
                    continue
                # separator lines like "---" or "═══"
                if re.match(r'^[-=─═]{3,}$', ln):
                    continue
                # section headers
                upper = ln.upper()
                if "WHAT THIS TEST VERIFIES" in upper:
                    mode = "what"; continue
                if "PRECONDITION" in upper and upper.endswith(":"):
                    mode = "precond"; continue
                if "STEPS" in upper and "EXPECTED" in upper:
                    mode = "steps"; continue
                if "WHAT A FAILURE" in upper:
                    mode = "failure"; continue

                # content lines
                if ln:
                    if mode == "what":    what    += (" " if what    else "") + ln
                    elif mode == "precond": precond += (" " if precond else "") + ln
                    elif mode == "steps":
                        if re.match(r'Step \d+', ln, re.I):
                            steps.append(ln)
                    elif mode == "failure": failure += (" " if failure else "") + ln

            # Fallback: pull step logs from body
            if not steps:
                for raw_ln in body.splitlines():
                    raw_ln = raw_ln.strip()
                    m2 = re.match(r'log\(["\'](.+?)["\']\)', raw_ln)
                    if m2:
                        t = m2.group(1).strip()
                        if "STEP" in t.upper() and "->" in t and "PASS" not in t.upper():
                            steps.append(t)

            if not tc_id:
                tc_id = fn_name.upper().replace("_", "-")

            cases.append(dict(fn=fn_name, tc_id=tc_id, priority=priority,
                              category=category, what=what, precond=precond,
                              steps=steps, failure=failure))

    # ── OLD FORMAT: def test_xxx / def p1 etc. + check("name", fn) ───────────
    if not new_cases:
        # Map fn_name -> check label
        check_pat = re.compile(r'check\(\s*["\'](.+?)["\']\s*,\s*(\w+)\s*\)')
        check_calls = {m.group(2): m.group(1) for m in check_pat.finditer(text)}

        # Accept both  def test_xxx():  and  def p\d+():
        old_fn_pat = re.compile(
            r'^\s{4}def ((?:test_\w+|p\d+))\(\):\s*\n((?:(?!\n\s{4}def |\n\s{4}check\()[\s\S])*)',
            re.MULTILINE
        )

        base = os.path.basename(path)
        mod  = re.sub(r'^test_|\.py$', '', base).upper()
        # shorten module tag to 3-4 chars
        mod_tag = ''.join(w[0] for w in mod.split('_'))[:4].upper() if '_' in mod else mod[:4].upper()

        idx = 1
        for m in old_fn_pat.finditer(text):
            fn_name = m.group(1)
            body    = m.group(2)
            label   = check_calls.get(fn_name, fn_name.replace("test_","").replace("_"," ").title())

            # Priority: first test = P1, second = P2, rest P3
            if idx == 1:   priority = "P1 CRITICAL"
            elif idx == 2: priority = "P2 HIGH"
            elif idx <= 4: priority = "P3 MEDIUM"
            else:          priority = "P4 LOW"

            category = "Smoke" if idx == 1 else "Functional"

            # Extract assert failure messages as step descriptions
            steps = []
            for aln in body.splitlines():
                aln = aln.strip()
                # assert expr, "message"
                am = re.search(r'assert\b.+?,\s*["\']([^"\']{10,})["\']', aln)
                if am:
                    steps.append(f"Step {len(steps)+1}: Assert: {am.group(1)}")
                # raise AssertionError("message")
                am2 = re.search(r'AssertionError\(["\']([^"\']{10,})["\']', aln)
                if am2:
                    steps.append(f"Step {len(steps)+1}: {am2.group(1)}")

            tc_id = f"TC-{mod_tag}-{idx:03d}"
            idx  += 1

            cases.append(dict(fn=fn_name, tc_id=tc_id, priority=priority,
                              category=category, what=label,
                              precond="App running, device connected via ADB",
                              steps=steps,
                              failure=f"The '{label}' step of the {base} flow is broken — this part of the app is not working."))

    return cases


# ── collect ────────────────────────────────────────────────────────────────────

all_suites = []
for fname in sorted(os.listdir(TEST_DIR)):
    if not fname.endswith(".py") or fname.startswith("_"):
        continue
    path  = os.path.join(TEST_DIR, fname)
    cases = parse_file(path)
    if not cases:
        continue
    all_suites.append({"file": fname, "cases": cases})

total_tests = sum(len(s["cases"]) for s in all_suites)
total_files = len(all_suites)
p1_count    = sum(1 for s in all_suites for c in s["cases"] if "P1" in c["priority"])
smoke_count = sum(1 for s in all_suites for c in s["cases"] if "smoke" in c["category"].lower())

print(f"Parsed {total_files} files, {total_tests} test cases")

# ── colours ───────────────────────────────────────────────────────────────────

def pri_color(p):
    if "P1" in p: return "#e74c3c"
    if "P2" in p: return "#e67e22"
    if "P3" in p: return "#3498db"
    if "P4" in p: return "#27ae60"
    return "#7f8c8d"

def cat_color(c):
    c = c.lower()
    if "smoke"      in c: return "#8e44ad"
    if "functional" in c: return "#2980b9"
    if "regression" in c: return "#16a085"
    if "edge"       in c: return "#d35400"
    return "#7f8c8d"

# ── build HTML cards ──────────────────────────────────────────────────────────

def esc(s):
    return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

cards_html = ""

for suite in all_suites:
    fname  = suite["file"]
    module = fname.replace("test_","").replace(".py","").replace("_"," ").title()
    cases  = suite["cases"]

    case_html = ""
    for c in cases:
        steps_li = "".join(f"<li>{esc(s)}</li>" for s in c["steps"]) if c["steps"] else "<li><em>Defined inline in test body</em></li>"
        pc   = pri_color(c["priority"])
        cc   = cat_color(c["category"])

        case_html += f"""
        <div class="tc-card" data-priority="{esc(c['priority'])}" data-category="{esc(c['category'])}">
          <div class="tc-header" onclick="this.parentElement.classList.toggle('open')">
            <span class="tc-id">{esc(c['tc_id'])}</span>
            <span class="badge" style="background:{pc}">{esc(c['priority'])}</span>
            <span class="badge" style="background:{cc}">{esc(c['category'])}</span>
            <span class="tc-fn">{esc(c['fn'])}</span>
            <span class="arrow">&#9654;</span>
          </div>
          <div class="tc-body">
            <div class="sl">What this test verifies</div>
            <div class="st">{esc(c['what']) or '&mdash;'}</div>
            <div class="sl">Preconditions</div>
            <div class="st">{esc(c['precond']) or '&mdash;'}</div>
            <div class="sl">Steps &amp; Expected Results</div>
            <ol class="steps-list">{steps_li}</ol>
            <div class="sl">What a failure here means</div>
            <div class="st fail">{esc(c['failure']) or '&mdash;'}</div>
          </div>
        </div>"""

    cards_html += f"""
    <div class="suite-block">
      <div class="suite-header" onclick="this.parentElement.classList.toggle('collapsed')">
        <span class="si">&#128193;</span>
        <span class="sn">{esc(module)}</span>
        <span class="sf">{esc(fname)}</span>
        <span class="sc">{len(cases)} tests</span>
        <span class="sa">&#9660;</span>
      </div>
      <div class="suite-cases">{case_html}</div>
    </div>"""

# ── HTML page ──────────────────────────────────────────────────────────────────

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Nayax POS Test Suite Viewer</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1117;color:#e0e0e0}
.topbar{background:linear-gradient(135deg,#1a1d2e,#16213e);padding:24px 32px;border-bottom:2px solid #2a2d3e}
.topbar h1{font-size:1.6rem;color:#fff}
.topbar p{color:#8892a4;font-size:.9rem;margin-top:4px}
.stats-row{display:flex;gap:16px;padding:20px 32px;background:#12151f;border-bottom:1px solid #1e2130;flex-wrap:wrap}
.sc2{background:#1a1d2e;border-radius:10px;padding:14px 22px;min-width:110px;text-align:center;border:1px solid #2a2d3e}
.sc2 .num{font-size:2rem;font-weight:700;color:#4fc3f7}
.sc2 .lbl{font-size:.72rem;color:#8892a4;margin-top:2px;text-transform:uppercase;letter-spacing:1px}
.toolbar{padding:14px 32px;background:#12151f;border-bottom:1px solid #1e2130;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.toolbar input{flex:1;min-width:200px;padding:9px 14px;border-radius:8px;border:1px solid #2a2d3e;background:#1a1d2e;color:#e0e0e0;font-size:.9rem}
.toolbar input:focus{outline:none;border-color:#4fc3f7}
.fb{padding:7px 14px;border-radius:8px;border:1px solid #2a2d3e;background:#1a1d2e;color:#ccc;cursor:pointer;font-size:.82rem;transition:.15s}
.fb:hover,.fb.active{background:#4fc3f7;color:#000;border-color:#4fc3f7}
.content{padding:22px 32px;max-width:1200px;margin:0 auto}
.suite-block{margin-bottom:18px;border-radius:12px;overflow:hidden;border:1px solid #2a2d3e}
.suite-header{display:flex;align-items:center;gap:12px;padding:14px 20px;background:#1a1d2e;cursor:pointer;user-select:none}
.suite-header:hover{background:#1e2235}
.si{font-size:1.1rem}
.sn{font-weight:600;font-size:1rem;color:#e0e0e0;flex:1}
.sf{color:#4fc3f7;font-size:.78rem;font-family:monospace}
.sc{background:#2a2d3e;padding:2px 10px;border-radius:20px;font-size:.78rem;color:#aaa}
.sa{color:#666;transition:transform .2s;font-size:.8rem}
.suite-block.collapsed .sa{transform:rotate(-90deg)}
.suite-block.collapsed .suite-cases{display:none}
.suite-cases{background:#0f1117;padding:10px 14px;display:flex;flex-direction:column;gap:7px}
.tc-card{border-radius:8px;border:1px solid #2a2d3e;overflow:hidden}
.tc-header{display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151823;cursor:pointer;user-select:none;flex-wrap:wrap}
.tc-header:hover{background:#1c2030}
.tc-id{font-family:monospace;font-weight:700;color:#4fc3f7;font-size:.9rem;min-width:110px}
.badge{padding:2px 9px;border-radius:20px;font-size:.72rem;font-weight:600;color:#fff;white-space:nowrap}
.tc-fn{color:#8892a4;font-size:.78rem;font-family:monospace;flex:1}
.arrow{color:#555;font-size:.68rem;transition:transform .2s}
.tc-card.open .arrow{transform:rotate(90deg)}
.tc-body{display:none;padding:14px 18px;background:#0d1018;border-top:1px solid #1e2130}
.tc-card.open .tc-body{display:block}
.sl{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#4fc3f7;margin:11px 0 4px}
.sl:first-child{margin-top:0}
.st{font-size:.88rem;color:#c9d1d9;line-height:1.55}
.fail{color:#e74c3c !important}
.steps-list{padding-left:18px}
.steps-list li{font-size:.86rem;color:#c9d1d9;line-height:1.6;margin-bottom:2px}
.tc-card.hidden,.suite-block.hidden{display:none}
::-webkit-scrollbar{width:6px}
::-webkit-scrollbar-thumb{background:#2a2d3e;border-radius:3px}
</style>
</head>
<body>
<div class="topbar">
  <h1>&#129514; Nayax POS &mdash; Test Suite Viewer</h1>
  <p>Automated QA &mdash; Professional Test Cases</p>
</div>
<div class="stats-row">
  <div class="sc2"><div class="num">""" + str(total_files) + """</div><div class="lbl">Test Files</div></div>
  <div class="sc2"><div class="num">""" + str(total_tests) + """</div><div class="lbl">Total Tests</div></div>
  <div class="sc2"><div class="num" style="color:#e74c3c">""" + str(p1_count) + """</div><div class="lbl">P1 Critical</div></div>
  <div class="sc2"><div class="num" style="color:#8e44ad">""" + str(smoke_count) + """</div><div class="lbl">Smoke Tests</div></div>
  <div class="sc2"><div class="num" style="color:#27ae60">""" + str(total_tests - p1_count) + """</div><div class="lbl">P2&ndash;P4</div></div>
</div>
<div class="toolbar">
  <input type="text" id="searchBox" placeholder="Search by TC ID, name, or keyword..." oninput="applyFilters()">
  <button class="fb active" onclick="setFilter('all',this)">All</button>
  <button class="fb" onclick="setFilter('P1',this)" style="border-color:#e74c3c">P1</button>
  <button class="fb" onclick="setFilter('P2',this)" style="border-color:#e67e22">P2</button>
  <button class="fb" onclick="setFilter('P3',this)" style="border-color:#3498db">P3</button>
  <button class="fb" onclick="setFilter('P4',this)" style="border-color:#27ae60">P4</button>
  <button class="fb" onclick="setFilter('Smoke',this)" style="border-color:#8e44ad">Smoke</button>
  <button class="fb" onclick="expandAll()">Expand All</button>
  <button class="fb" onclick="collapseAll()">Collapse All</button>
</div>
<div class="content">
""" + cards_html + """
</div>
<script>
let activeFilter='all';
function setFilter(f,btn){
  activeFilter=f;
  document.querySelectorAll('.fb').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  applyFilters();
}
function applyFilters(){
  const q=document.getElementById('searchBox').value.toLowerCase();
  document.querySelectorAll('.tc-card').forEach(card=>{
    const pri=card.dataset.priority||'';
    const cat=card.dataset.category||'';
    const txt=card.innerText.toLowerCase();
    const mf=activeFilter==='all'||pri.includes(activeFilter)||cat.toLowerCase().includes(activeFilter.toLowerCase());
    const ms=!q||txt.includes(q);
    card.classList.toggle('hidden',!(mf&&ms));
  });
  document.querySelectorAll('.suite-block').forEach(s=>{
    const vis=[...s.querySelectorAll('.tc-card')].some(c=>!c.classList.contains('hidden'));
    s.classList.toggle('hidden',!vis);
  });
}
function expandAll(){
  document.querySelectorAll('.tc-card').forEach(c=>c.classList.add('open'));
  document.querySelectorAll('.suite-block').forEach(s=>s.classList.remove('collapsed'));
}
function collapseAll(){
  document.querySelectorAll('.tc-card').forEach(c=>c.classList.remove('open'));
  document.querySelectorAll('.suite-block').forEach(s=>s.classList.add('collapsed'));
}
</script>
</body>
</html>"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Written to: {OUT_FILE}")
