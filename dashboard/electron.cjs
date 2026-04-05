const { app, BrowserWindow, ipcMain } = require('electron');
const path    = require('path');
const fs      = require('fs');
const { execFile, exec, spawn } = require('child_process');
const { promisify } = require('util');

const execAsync = promisify(exec);
const isDev     = process.env.NODE_ENV === 'development';

const MAPPER_DIR = 'C:/Users/Edan/OneDrive/Desktop/Official test/device_mapper';

let mapperProcess  = null;   // the running python main.py process
let bufferedElements = [];   // elements for current page, replayed if window loads late
let bufferedPause    = null; // screen name if currently paused

// ── Physical tap listener ─────────────────────────────────────────────────────

let tapListenerProcess  = null;
let tapListenerBuffer   = '';
let touchState          = { x: null, y: null };
let touchScaleX         = 1;
let touchScaleY         = 1;
let lastProgrammaticTap = 0;   // timestamp — suppresses echo from our own adb taps
const TAP_DEBOUNCE_MS   = 900;

async function initTouchScale() {
  try {
    // Screen pixels
    const { stdout: sizeOut } = await execAsync('adb shell wm size');
    const sm = sizeOut.match(/(\d+)x(\d+)/);
    if (!sm) return;
    const screenW = parseInt(sm[1]);
    const screenH = parseInt(sm[2]);

    // Touchscreen raw max values from getevent device info
    const { stdout: evInfo } = await execAsync('adb shell getevent -il');
    const xm = evInfo.match(/ABS_MT_POSITION_X\s*:[^\n]*max\s+(\d+)/);
    const ym = evInfo.match(/ABS_MT_POSITION_Y\s*:[^\n]*max\s+(\d+)/);
    if (xm && ym) {
      touchScaleX = screenW  / parseInt(xm[1]);
      touchScaleY = screenH  / parseInt(ym[1]);
    }
  } catch { /* keep scale = 1 */ }
}

function parseTouchLine(line) {
  if (line.includes('ABS_MT_POSITION_X')) {
    const hex = line.trim().split(/\s+/).pop();
    touchState.x = parseInt(hex, 16);
  } else if (line.includes('ABS_MT_POSITION_Y')) {
    const hex = line.trim().split(/\s+/).pop();
    touchState.y = parseInt(hex, 16);
  } else if (line.includes('ABS_MT_TRACKING_ID')) {
    // Type B protocol: 0xffffffff means finger lifted
    const hex = line.trim().split(/\s+/).pop();
    if (parseInt(hex, 16) === 0xffffffff) fireTap();
  } else if (line.includes('BTN_TOUCH') && line.includes('UP')) {
    // Type A protocol (e.g. goodix): finger lift signaled by BTN_TOUCH UP
    fireTap();
  }
}

function fireTap() {
  if (touchState.x === null || touchState.y === null) return;
  const x = Math.round(touchState.x * touchScaleX);
  const y = Math.round(touchState.y * touchScaleY);
  touchState.x = null;
  touchState.y = null;
  if (Date.now() - lastProgrammaticTap > TAP_DEBOUNCE_MS) {
    // Send raw coords — renderer resolves element from its cached elements
    broadcast('mapper:physical-tap', { x, y, resolvedElement: null });
  }
}

// ── Window factories ──────────────────────────────────────────────────────────

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 900,
    minHeight: 600,
    backgroundColor: '#131313',
    titleBarStyle: 'hidden',
    titleBarOverlay: { color: '#131313', symbolColor: '#ffd700', height: 32 },
    icon: path.join(__dirname, 'icon.png'),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.cjs'),
    },
  });

  if (isDev) {
    win.loadURL('http://localhost:3001');
  } else {
    win.loadFile(path.join(process.resourcesPath, 'app', 'index.html'));
  }
}

// ── Broadcast to all open windows ─────────────────────────────────────────────

function broadcast(channel, ...args) {
  BrowserWindow.getAllWindows().forEach(w => {
    if (!w.isDestroyed()) w.webContents.send(channel, ...args);
  });
}

// ── Python mapper process ─────────────────────────────────────────────────────

function runPython() {
  if (mapperProcess) return false;   // already running

  mapperProcess = spawn('python', ['-u', 'main.py'], {
    cwd:   MAPPER_DIR,
    stdio: ['pipe', 'pipe', 'pipe'],
    shell: false,
  });

  // Stream stdout line by line
  let buffer = '';
  mapperProcess.stdout.on('data', (chunk) => {
    buffer += chunk.toString('utf8');
    const lines = buffer.split('\n');
    buffer = lines.pop();            // keep incomplete last line

    for (const line of lines) {
      if (!line.trim()) continue;

      // Single element arriving — stream straight to live view
      if (line.startsWith('[ELEMENT]')) {
        try {
          const elem = JSON.parse(line.slice(9));
          bufferedElements.push(elem);
          broadcast('mapper:element', elem);
        } catch { /* ignore */ }
        continue;
      }

      broadcast('mapper:log', line);

      if (line.startsWith('[PAUSE]')) {
        const screenName = line.slice(7).trim();
        bufferedPause = screenName;
        broadcast('mapper:paused', screenName);
      }
    }
  });

  mapperProcess.stderr.on('data', (chunk) => {
    const text = chunk.toString('utf8').trim();
    if (text) broadcast('mapper:log', `[ERR] ${text}`);
  });

  mapperProcess.on('close', (code) => {
    broadcast('mapper:done', code);
    mapperProcess    = null;
    bufferedElements = [];
    bufferedPause    = null;
  });

  return true;
}

// ── ADB helpers ───────────────────────────────────────────────────────────────

function adbScreencap() {
  return new Promise((resolve) => {
    execFile(
      'adb', ['exec-out', 'screencap', '-p'],
      { encoding: 'buffer', maxBuffer: 12 * 1024 * 1024 },
      (err, stdout) => {
        if (err || !stdout || stdout.length < 100) { resolve(null); return; }
        resolve('data:image/png;base64,' + stdout.toString('base64'));
      }
    );
  });
}

async function adbGetElements() {
  try {
    await execAsync('adb shell uiautomator dump /sdcard/ui_dump.xml');
    const { stdout } = await execAsync('adb shell cat /sdcard/ui_dump.xml');
    return parseUIElements(stdout);
  } catch {
    return [];
  }
}

function parseUIElements(xml) {
  const elements   = [];
  const nodeRegex  = /<node\b([^>]*)>/g;
  let match;

  while ((match = nodeRegex.exec(xml)) !== null) {
    const attrs     = match[1];
    const clickable = /clickable="true"/.test(attrs);
    if (!clickable) continue;

    const boundsMatch = attrs.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
    if (!boundsMatch) continue;

    const x1 = parseInt(boundsMatch[1]), y1 = parseInt(boundsMatch[2]);
    const x2 = parseInt(boundsMatch[3]), y2 = parseInt(boundsMatch[4]);
    const w  = x2 - x1, h = y2 - y1;

    if (w < 20 || h < 20 || w > 900 || h > 300) continue;

    const textMatch       = attrs.match(/text="([^"]*)"/);
    const resourceIdMatch = attrs.match(/resource-id="([^"]*)"/);
    const classMatch      = attrs.match(/class="([^"]*)"/);

    const text       = textMatch       ? textMatch[1]                              : '';
    const resourceId = resourceIdMatch ? resourceIdMatch[1].split('/').pop() || '' : '';
    const className  = classMatch      ? classMatch[1].split('.').pop()  || ''     : '';

    elements.push({
      id:         `elem_${elements.length}`,
      name:       text || resourceId || className || `Button ${elements.length + 1}`,
      bounds:     { x: x1, y: y1, width: w, height: h },
      type:       'button',
      resourceId,
      text,
    });
  }
  return elements;
}

async function adbDumpAndFindElement(x, y) {
  try {
    const timeout = new Promise(resolve => setTimeout(() => resolve(null), 4000));
    const dump = execAsync('adb shell uiautomator dump /sdcard/uidump.xml && adb shell cat /sdcard/uidump.xml')
      .catch(() => execAsync('adb exec-out uiautomator dump /dev/stdout'))
      .then(({ stdout }) => {
        console.log('[tap-resolve] dump length:', stdout.length, 'tap at', x, y);
        // Parse ALL nodes (not just clickable) — Compose/ECR elements lack clickable="true"
        const nodeRegex = /<node\b([^/>]*)\/?>/g;
        let best = null;
        let bestArea = Infinity;
        let match;
        let nodeCount = 0;
        while ((match = nodeRegex.exec(stdout)) !== null) {
          nodeCount++;
          const attrs = match[1];
          const boundsMatch = attrs.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
          if (!boundsMatch) continue;
          const x1 = parseInt(boundsMatch[1]), y1 = parseInt(boundsMatch[2]);
          const x2 = parseInt(boundsMatch[3]), y2 = parseInt(boundsMatch[4]);
          if (x < x1 || x > x2 || y < y1 || y > y2) continue;
          const area = (x2 - x1) * (y2 - y1);
          if (area >= bestArea) continue;
          const textMatch       = attrs.match(/text="([^"]*)"/);
          const resourceIdMatch = attrs.match(/resource-id="([^"]*)"/);
          const classMatch      = attrs.match(/class="([^"]*)"/);
          const text       = textMatch       ? textMatch[1]                              : '';
          const resourceId = resourceIdMatch ? (resourceIdMatch[1].split('/')[1] || resourceIdMatch[1]) : '';
          const className  = classMatch      ? classMatch[1].split('.').pop() || ''      : '';
          if (!text && !resourceId) continue;
          best = { resourceId, text, name: text || resourceId || className };
          bestArea = area;
        }
        console.log('[tap-resolve] nodes scanned:', nodeCount, '→ best:', best);
        return best;
      }).catch(err => { console.log('[tap-resolve] dump failed:', err.message); return null; });
    return await Promise.race([dump, timeout]);
  } catch (err) { console.log('[tap-resolve] error:', err.message); return null; }
}

// ── IPC handlers ──────────────────────────────────────────────────────────────

ipcMain.handle('mapper:open-window',  ()                          => {/* panel handled by renderer */});
ipcMain.handle('mapper:run-python',   ()                          => runPython());
ipcMain.handle('mapper:continue', () => {
  if (mapperProcess?.stdin) {
    bufferedElements = [];   // clear for next page
    bufferedPause    = null;
    mapperProcess.stdin.write('\n');
    return true;
  }
  return false;
});

// Mapper window can call this on mount to get any elements already streamed
ipcMain.handle('mapper:get-state', () => ({
  elements: bufferedElements,
  pausedScreen: bufferedPause,
}));

// Return API key from env or .env file
ipcMain.handle('mapper:get-api-key', () => {
  if (process.env.GEMINI_API_KEY) return process.env.GEMINI_API_KEY;
  // Try loading from .env file next to electron.cjs
  try {
    const envPath = path.join(__dirname, '.env');
    if (fs.existsSync(envPath)) {
      const lines = fs.readFileSync(envPath, 'utf8').split('\n');
      for (const line of lines) {
        const m = line.match(/^GEMINI_API_KEY\s*=\s*(.+)$/);
        if (m) return m[1].trim().replace(/^['"]|['"]$/g, '');
      }
    }
  } catch {}
  return null;
});
ipcMain.handle('mapper:stop', () => {
  if (mapperProcess) { mapperProcess.kill(); mapperProcess = null; }
});

// Navigate tap: tap device, detect if screen changed, auto-map new screen
ipcMain.handle('mapper:navigate-tap', async (_e, x, y) => {
  try {
    // Capture before-state
    const { stdout: xmlBefore } = await execAsync('adb shell uiautomator dump /dev/stdout 2>/dev/null || adb exec-out uiautomator dump /dev/stdout');
    const hashBefore = xmlBefore.slice(0, 500); // cheap fingerprint

    lastProgrammaticTap = Date.now();
    await execAsync(`adb shell input tap ${Math.round(x)} ${Math.round(y)}`);
    await new Promise(r => setTimeout(r, 1200)); // wait for screen transition

    const { stdout: xmlAfter } = await execAsync('adb shell uiautomator dump /dev/stdout 2>/dev/null || adb exec-out uiautomator dump /dev/stdout');
    const hashAfter = xmlAfter.slice(0, 500);

    if (hashBefore === hashAfter) return { changed: false, elements: [] };

    // New screen detected — parse and return elements
    const elements = parseUIElements(xmlAfter);
    return { changed: true, elements };
  } catch {
    return { changed: false, elements: [] };
  }
});

// ── Flow persistence ──────────────────────────────────────────────────────────

const FLOWS_FILE = path.join(MAPPER_DIR, 'output', 'flows.json');

function loadFlows() {
  try {
    if (fs.existsSync(FLOWS_FILE)) return JSON.parse(fs.readFileSync(FLOWS_FILE, 'utf8'));
  } catch {}
  return [];
}

ipcMain.handle('mapper:get-flows', () => loadFlows());

ipcMain.handle('mapper:delete-flow', (_e, id) => {
  try {
    const flows = loadFlows().filter(f => f.id !== id);
    fs.writeFileSync(FLOWS_FILE, JSON.stringify(flows, null, 2), 'utf8');
    return { ok: true };
  } catch (err) {
    return { ok: false, error: String(err) };
  }
});

ipcMain.handle('mapper:save-flow', (_e, name, steps) => {
  try {
    fs.mkdirSync(path.dirname(FLOWS_FILE), { recursive: true });
    const flows = loadFlows();
    const flow = { id: `flow_${Date.now()}`, name, steps, savedAt: new Date().toISOString() };
    flows.push(flow);
    fs.writeFileSync(FLOWS_FILE, JSON.stringify(flows, null, 2), 'utf8');
    // Also save as mobile-automator scenario
    const scenariosDir = path.join(MAPPER_DIR, 'output', 'scenarios');
    fs.mkdirSync(scenariosDir, { recursive: true });
    const scenario = {
      schema_version: '2.0',
      name,
      tags: ['recorded'],
      platform: 'android',
      saved_at: flow.savedAt,
      steps: steps.map(s => {
        if (s.type === 'tap') {
          const target = {};
          if (s.resourceId) target.resource_id = s.resourceId;
          if (s.text)       target.text        = s.text;
          return { type: 'tap', target };
        }
        if (s.type === 'swipe') return { type: 'swipe', direction: s.direction };
        if (s.type === 'press_key') return { type: 'press_button', button: s.key };
        if (s.type === 'screen_change') return { type: 'wait_for_loading_complete' };
        return { type: s.type };
      }),
    };
    const safe = name.replace(/[^a-zA-Z0-9_\- ]/g, '').replace(/\s+/g, '_') || 'flow';
    fs.writeFileSync(path.join(scenariosDir, `${safe}.json`), JSON.stringify(scenario, null, 2), 'utf8');
    return true;
  } catch { return false; }
});

// Save a mobile-automator v2.0 scenario JSON for this page
ipcMain.handle('mapper:save-scenario', (_e, pageName, elements) => {
  try {
    const scenariosDir = path.join(MAPPER_DIR, 'output', 'scenarios');
    fs.mkdirSync(scenariosDir, { recursive: true });

    const steps = [{ type: 'launch_app', app_id: 'com.nayax.pos' }];
    for (const elem of elements) {
      const target = {};
      if (elem.resourceId) target.resource_id = elem.resourceId;
      if (elem.text)       target.text         = elem.text;
      if (!target.resource_id && !target.text) continue;
      steps.push({ type: 'assert', assertion: { type: 'element_exists', target } });
      if (elem.type === 'button') {
        steps.push({ type: 'tap', target });
      }
    }

    const nameLower = pageName.toLowerCase();
    let tags = ['regression'];
    if (['payment','pay','transaction','cash','close','trading','checkout'].some(k => nameLower.includes(k))) tags = ['critical','regression'];
    else if (['dashboard','main','home','catalog','login','launch'].some(k => nameLower.includes(k))) tags = ['smoke','regression'];

    const scenario = {
      schema_version: '2.0',
      name:    pageName,
      tags,
      platform: 'android',
      saved_at: new Date().toISOString(),
      steps,
    };

    const safe = pageName.replace(/[^a-zA-Z0-9_\- ]/g, '').replace(/\s+/g, '_');
    fs.writeFileSync(path.join(scenariosDir, `${safe}.json`), JSON.stringify(scenario, null, 2), 'utf8');
    return true;
  } catch { return false; }
});

// Save elements to live_map.json in the mapper output folder
ipcMain.handle('mapper:save-elements', (_e, pageName, elements) => {
  try {
    const outPath = path.join(MAPPER_DIR, 'output', 'live_map.json');
    let data = { pages: [] };
    if (fs.existsSync(outPath)) {
      try { data = JSON.parse(fs.readFileSync(outPath, 'utf8')); } catch {}
    }
    const idx = data.pages.findIndex(p => p.name === pageName);
    const entry = { name: pageName, savedAt: new Date().toISOString(), elements };
    if (idx >= 0) data.pages[idx] = entry;
    else data.pages.push(entry);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, JSON.stringify(data, null, 2), 'utf8');
    return true;
  } catch (e) {
    return false;
  }
});

// Press a key on the device
ipcMain.handle('mapper:press-key', async (_e, key) => {
  try { await execAsync(`adb shell input keyevent ${key}`); return true; }
  catch { return false; }
});

ipcMain.handle('mapper:start-tap-listener', async () => {
  if (tapListenerProcess) return true;
  await initTouchScale();

  // Auto-scan current screen elements so recording works without a manual mapper run
  execAsync(`python -u "${path.join(MAPPER_DIR, 'scan_elements.py')}"`, { cwd: MAPPER_DIR })
    .then(({ stdout }) => {
      try {
        const elems = JSON.parse(stdout.trim());
        if (Array.isArray(elems)) {
          elems.forEach(el => broadcast('mapper:element', el));
        }
      } catch { /* ignore parse errors */ }
    })
    .catch(() => { /* ignore — elements may already be cached */ });

  tapListenerProcess = spawn('adb', ['shell', 'getevent', '-l'], {
    stdio: ['ignore', 'pipe', 'ignore'],
    shell: false,
  });
  tapListenerProcess.stdout.on('data', (chunk) => {
    tapListenerBuffer += chunk.toString('utf8');
    const lines = tapListenerBuffer.split('\n');
    tapListenerBuffer = lines.pop();
    for (const line of lines) parseTouchLine(line);
  });
  tapListenerProcess.on('close', () => { tapListenerProcess = null; });
  return true;
});

ipcMain.handle('mapper:stop-tap-listener', () => {
  if (tapListenerProcess) { tapListenerProcess.kill(); tapListenerProcess = null; }
  return true;
});

ipcMain.handle('mapper:screencap',    async ()                    => await adbScreencap());
ipcMain.handle('mapper:get-elements', async ()                    => await adbGetElements());
ipcMain.handle('mapper:tap',          async (_e, x, y)            => {
  try {
    lastProgrammaticTap = Date.now();
    await execAsync(`adb shell input tap ${Math.round(x)} ${Math.round(y)}`);
    return true;
  } catch { return false; }
});
ipcMain.handle('mapper:swipe', async (_e, x1, y1, x2, y2, dur = 350) => {
  try {
    await execAsync(`adb shell input swipe ${Math.round(x1)} ${Math.round(y1)} ${Math.round(x2)} ${Math.round(y2)} ${dur}`);
    return true;
  } catch { return false; }
});

// ── Test Generator IPC ────────────────────────────────────────────────────────

const GENERATOR_DIR  = 'C:/Users/Edan/Desktop/edans automation test 1/tests/generated';
const ITERATIONS_DIR = 'C:/Users/Edan/Desktop/edans automation test 1/tests/generated/_iterations';
const PYTHON_SCRIPT  = 'C:/Users/Edan/Desktop/edans automation test 1/run_agents.py';

let generatorProcess = null;

// List all test_*.py files in tests/generated/ (skip the _iterations subfolder).
// Reads the first 500 bytes of each file to extract Machine / Ticket from the
// module docstring — so the UI can group and label tests by device.
ipcMain.handle('generator:list-tests', () => {
  try {
    if (!fs.existsSync(GENERATOR_DIR)) return [];
    return fs.readdirSync(GENERATOR_DIR)
      .filter(f => f.startsWith('test_') && f.endsWith('.py') && !f.includes('__'))
      .map(f => {
        const fullPath = path.join(GENERATOR_DIR, f);
        const stat     = fs.statSync(fullPath);
        const flowId   = f.replace('test_', '').replace('.py', '');

        // Peek at the docstring header to grab Machine + Ticket metadata
        let machine = 'Nova 55F';
        let android = '10';
        let ticket  = null;
        try {
          const buf    = Buffer.alloc(500);
          const fd     = fs.openSync(fullPath, 'r');
          const nBytes = fs.readSync(fd, buf, 0, 500, 0);
          fs.closeSync(fd);
          const top    = buf.toString('utf8', 0, nBytes);

          const mMatch = top.match(/Machine\s*[:]\s*([^|\n\r]+)/i);
          if (mMatch) machine = mMatch[1].trim().replace(/\|.*/, '').trim();

          const aMatch = top.match(/Android\s+(\d+)/i);
          if (aMatch) android = aMatch[1];

          const tMatch = top.match(/Ticket\s*[:]\s*([A-Z]+-\d+)/i);
          if (tMatch) ticket = tMatch[1];
        } catch {}

        return { name: f, path: fullPath.replace(/\\/g, '/'), modified: stat.mtime.toISOString(), flowId, machine, android, ticket };
      })
      .sort((a, b) => a.machine.localeCompare(b.machine) || a.name.localeCompare(b.name));
  } catch { return []; }
});

// List all timestamped iteration files for a given flow ID
ipcMain.handle('generator:list-iterations', (_e, flowId) => {
  try {
    if (!fs.existsSync(ITERATIONS_DIR)) return [];
    return fs.readdirSync(ITERATIONS_DIR)
      .filter(f => f.startsWith(`test_${flowId}__`) && f.endsWith('.py'))
      .map(f => {
        const fullPath = path.join(ITERATIONS_DIR, f);
        return { name: f, path: fullPath.replace(/\\/g, '/'), modified: fs.statSync(fullPath).mtime.toISOString() };
      })
      .sort((a, b) => a.modified.localeCompare(b.modified));
  } catch { return []; }
});

// Read a file from disk and return its text content
ipcMain.handle('generator:read-file', (_e, filePath) => {
  try { return fs.readFileSync(filePath, 'utf8'); }
  catch { return null; }
});

// Helper: extract Jira ticket IDs and URLs from plain text
function extractJiraRefs(text) {
  const jiraLinks = [...new Set(
    [...text.matchAll(/https?:\/\/[^\s"'<>]*\/browse\/[A-Z]+-\d+/g)].map(m => m[0])
  )];
  const ticketIds = [...new Set(
    [...text.matchAll(/\b[A-Z]{2,8}-\d+\b/g)].map(m => m[0])
  )];
  return { jiraLinks, ticketIds };
}

// Read a PDF and extract its text + any Jira ticket links
ipcMain.handle('generator:read-pdf', async (_e, filePath) => {
  try {
    let pdfParse;
    try { pdfParse = require('pdf-parse'); } catch { pdfParse = null; }

    if (!pdfParse) {
      const raw = fs.readFileSync(filePath, 'binary');
      const extracted = raw
        .replace(/[^\x20-\x7E\n\r]/g, ' ')
        .replace(/\s{3,}/g, '\n')
        .slice(0, 8000);
      const refs = extractJiraRefs(extracted);
      return { text: extracted, ...refs, pageCount: null, method: 'fallback' };
    }

    const buffer = fs.readFileSync(filePath);
    const data   = await pdfParse(buffer);
    const text   = data.text ?? '';
    const refs   = extractJiraRefs(text);

    return {
      text: text.slice(0, 12000),
      ...refs,
      pageCount: data.numpages,
      method: 'pdf-parse',
    };
  } catch (e) {
    return { text: null, jiraLinks: [], ticketIds: [], pageCount: null, error: String(e) };
  }
});

// Read a .docx file and extract its text + Jira ticket IDs
// Uses a small embedded Python script — no extra npm packages needed.
ipcMain.handle('generator:read-docx', (_e, filePath) => {
  return new Promise((resolve) => {
    const pyScript = `
import sys, zipfile, xml.etree.ElementTree as ET, re, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
path = sys.argv[1]
try:
    with zipfile.ZipFile(path) as z:
        xml_bytes = z.read('word/document.xml')
    tree = ET.fromstring(xml_bytes)
    lines = []
    for p in tree.iter(f'{{{W}}}p'):
        text = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        if text.strip():
            lines.append(text.strip())
    full_text = '\\n'.join(lines)
    jira_links = list(set(re.findall(r'https?://[^\\s\\"\\'>]*?/browse/[A-Z]+-\\d+', full_text)))
    ticket_ids = list(set(re.findall(r'\\b[A-Z]{2,8}-\\d+\\b', full_text)))
    print(json.dumps({'text': full_text[:12000], 'jiraLinks': jira_links, 'ticketIds': ticket_ids, 'method': 'docx'}))
except Exception as e:
    print(json.dumps({'text': None, 'jiraLinks': [], 'ticketIds': [], 'error': str(e)}))
`.trim();

    const { execFile } = require('child_process');
    const tmpScript = path.join(require('os').tmpdir(), 'read_docx_tmp.py');
    fs.writeFileSync(tmpScript, pyScript, 'utf8');

    execFile('python', [tmpScript, filePath], { encoding: 'utf8', timeout: 15000 }, (err, stdout) => {
      try {
        resolve(JSON.parse(stdout.trim()));
      } catch {
        resolve({ text: null, jiraLinks: [], ticketIds: [], error: err ? String(err) : 'parse error' });
      }
    });
  });
});

// Open an OS file picker and return the chosen paths
ipcMain.handle('generator:open-dialog', async () => {
  const { dialog } = require('electron');
  const result = await dialog.showOpenDialog({
    title: 'Add Attachment',
    properties: ['openFile', 'multiSelections'],
    filters: [
      { name: 'All supported', extensions: ['txt', 'md', 'pdf', 'png', 'jpg', 'jpeg', 'json', 'py', 'docx'] },
      { name: 'All files', extensions: ['*'] },
    ],
  });
  return result.canceled ? [] : result.filePaths;
});

// Read a key from the .env file next to electron.cjs
function readEnvKey(keyName) {
  if (process.env[keyName]) return process.env[keyName];
  try {
    const envPath = path.join(__dirname, '.env');
    if (fs.existsSync(envPath)) {
      const lines = fs.readFileSync(envPath, 'utf8').split('\n');
      for (const line of lines) {
        const m = line.match(new RegExp(`^${keyName}\\s*=\\s*(.+)$`));
        if (m) return m[1].trim().replace(/^['"]|['"]$/g, '');
      }
    }
  } catch {}
  return null;
}

// Write / update a single key in the .env file
function writeEnvKey(keyName, value) {
  const envPath = path.join(__dirname, '.env');
  let content = '';
  try { content = fs.existsSync(envPath) ? fs.readFileSync(envPath, 'utf8') : ''; } catch {}
  const lines = content.split('\n');
  const idx = lines.findIndex(l => l.match(new RegExp(`^${keyName}\\s*=`)));
  if (idx >= 0) {
    lines[idx] = `${keyName}=${value}`;
  } else {
    lines.push(`${keyName}=${value}`);
  }
  fs.writeFileSync(envPath, lines.join('\n'), 'utf8');
}

// Let the UI read / save the Anthropic API key
ipcMain.handle('generator:get-api-key', () => {
  const k = readEnvKey('ANTHROPIC_API_KEY');
  if (!k || k === 'YOUR_KEY_HERE') return '';
  // Mask middle of key so it's safe to show in UI
  return k.length > 12 ? k.slice(0, 7) + '•'.repeat(k.length - 11) + k.slice(-4) : '••••';
});
ipcMain.handle('generator:save-api-key', (_e, key) => {
  if (!key || !key.trim()) return false;
  writeEnvKey('ANTHROPIC_API_KEY', key.trim());
  return true;
});

// Jira config — read (masked) and save
ipcMain.handle('generator:get-jira-config', () => {
  const url   = readEnvKey('JIRA_BASE_URL') || '';
  const email = readEnvKey('JIRA_EMAIL') || '';
  const token = readEnvKey('JIRA_TOKEN') || '';
  // Mask the token for display
  const maskedToken = token && token.length > 8
    ? token.slice(0, 4) + '•'.repeat(token.length - 8) + token.slice(-4)
    : (token ? '••••' : '');
  return { url, email, maskedToken, hasToken: !!token };
});
ipcMain.handle('generator:save-jira-config', (_e, { url, email, token }) => {
  if (url)   writeEnvKey('JIRA_BASE_URL', url.trim());
  if (email) writeEnvKey('JIRA_EMAIL', email.trim());
  if (token) writeEnvKey('JIRA_TOKEN', token.trim());
  return true;
});

// Run the Python test generator and stream its output back as events
// options: { flowIds?: string[], tickets?: string[], jql?: string }
ipcMain.handle('generator:run', (_e, options) => {
  if (generatorProcess) return false;

  const flowIds = (options && options.flowIds) ? options.flowIds : (Array.isArray(options) ? options : []);
  const tickets = (options && options.tickets) ? options.tickets : [];
  const jql     = (options && options.jql) ? options.jql : null;

  const args = ['-u', PYTHON_SCRIPT, '--generate'];
  if (Array.isArray(flowIds) && flowIds.length > 0) {
    args.push('--flows', flowIds.join(','));
  }
  if (Array.isArray(tickets) && tickets.length > 0) {
    args.push('--tickets', tickets.join(','));
  }
  if (jql) {
    args.push('--jql', jql);
  }

  // Build env: inherit everything from the Electron process, then layer on
  // the Anthropic key (from .env) and force UTF-8 so Python logs don't crash.
  const anthropicKey = readEnvKey('ANTHROPIC_API_KEY');
  const spawnEnv = { ...process.env, PYTHONIOENCODING: 'utf-8' };
  if (anthropicKey) spawnEnv.ANTHROPIC_API_KEY = anthropicKey;

  generatorProcess = spawn('python', args, {
    cwd: path.dirname(PYTHON_SCRIPT),
    stdio: ['pipe', 'pipe', 'pipe'],
    shell: false,
    env: spawnEnv,
  });

  let buf = '';
  generatorProcess.stdout.on('data', chunk => {
    buf += chunk.toString('utf8');
    const lines = buf.split('\n');
    buf = lines.pop();
    for (const line of lines) {
      if (line.trim()) broadcast('generator:log', line);
    }
  });
  generatorProcess.stderr.on('data', chunk => {
    const t = chunk.toString('utf8').trim();
    if (t) broadcast('generator:log', `[ERR] ${t}`);
  });
  generatorProcess.on('close', code => {
    broadcast('generator:done', code);
    generatorProcess = null;
  });

  return true;
});

ipcMain.handle('generator:stop', () => {
  if (generatorProcess) { generatorProcess.kill(); generatorProcess = null; }
  return true;
});

ipcMain.handle('generator:delete-file', (_e, filePath) => {
  try {
    fs.unlinkSync(filePath);
    return { ok: true };
  } catch (err) {
    return { ok: false, error: String(err) };
  }
});

// ── App lifecycle ─────────────────────────────────────────────────────────────

app.whenReady().then(createWindow);
app.on('window-all-closed', () => {
  if (mapperProcess) mapperProcess.kill();
  app.quit();
});
