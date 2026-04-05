import {
  FileCode2,
  RefreshCw,
  ChevronRight,
  ChevronDown,
  CheckCircle2,
  ClipboardList,
  Clock,
  Search,
  X,
  Cpu,
  Ticket,
  FlaskConical,
  ShoppingCart,
  Waypoints,
  Play,
  Layers,
  MonitorSmartphone,
  Trash2,
} from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';
import { useState, useEffect, useMemo } from 'react';

// ── Types ─────────────────────────────────────────────────────────────────────

interface TestFile {
  name:     string;
  path:     string;
  flowId:   string;
  modified: string;
  machine:  string;
  android:  string;
  ticket:   string | null;
}

interface TestCase {
  name:       string;
  steps:      string[];
  assertions: string[];
}

// ── Static test suite definitions for Nova 55F ────────────────────────────────

interface Suite {
  id:          string;
  label:       string;
  icon:        React.ElementType;
  description: string;
  count:       number;
  accent:      string;
  bg:          string;
  border:      string;
  dot:         string;
}

const STATIC_SUITES: Suite[] = [
  {
    id:          'ui',
    label:       'UI Sanity',
    icon:        FlaskConical,
    description: 'Screen layout, navigation, element visibility & interaction checks.',
    count:       65,
    accent:      'text-violet-400',
    bg:          'bg-violet-400/10',
    border:      'border-violet-400/25',
    dot:         'bg-violet-400',
  },
  {
    id:          'transactions',
    label:       'Transactions',
    icon:        ShoppingCart,
    description: 'End-to-end payment flows — credit, cash, NFC, refunds & receipts.',
    count:       38,
    accent:      'text-emerald-400',
    bg:          'bg-emerald-400/10',
    border:      'border-emerald-400/25',
    dot:         'bg-emerald-400',
  },
  {
    id:          'hardware',
    label:       'Hardware',
    icon:        Cpu,
    description: 'Reader, printer, scanner, display & connectivity health checks.',
    count:       24,
    accent:      'text-orange-400',
    bg:          'bg-orange-400/10',
    border:      'border-orange-400/25',
    dot:         'bg-orange-400',
  },
  {
    id:          'nova',
    label:       'Nova Flows',
    icon:        Waypoints,
    description: 'Complex multi-step AI-driven business flows from open to close-day.',
    count:       12,
    accent:      'text-cyan-400',
    bg:          'bg-cyan-400/10',
    border:      'border-cyan-400/25',
    dot:         'bg-cyan-400',
  },
];

// ── Machine colour (for generated tests) ─────────────────────────────────────

const MACHINE_PALETTE: Record<string, { text: string; bg: string; border: string; dot: string; glow: string }> = {
  'Nova 55F':  { text: 'text-blue-400',   bg: 'bg-blue-400/10',   border: 'border-blue-400/25',   dot: 'bg-blue-400',   glow: 'shadow-blue-400/10'  },
  'Nova Pro':  { text: 'text-amber-400',  bg: 'bg-amber-400/10',  border: 'border-amber-400/25',  dot: 'bg-amber-400',  glow: 'shadow-amber-400/10' },
  'Nova Lite': { text: 'text-teal-400',   bg: 'bg-teal-400/10',   border: 'border-teal-400/25',   dot: 'bg-teal-400',   glow: 'shadow-teal-400/10'  },
  'Cashier':   { text: 'text-purple-400', bg: 'bg-purple-400/10', border: 'border-purple-400/25', dot: 'bg-purple-400', glow: 'shadow-purple-400/10'},
};

function palette(machine: string) {
  return MACHINE_PALETTE[machine] ?? {
    text: 'text-slate-400', bg: 'bg-slate-400/10', border: 'border-slate-400/20',
    dot: 'bg-slate-400', glow: 'shadow-slate-400/10',
  };
}

// ── Parse Python test file ────────────────────────────────────────────────────

function parseTestCases(code: string): TestCase[] {
  const lines = code.split('\n');
  const cases: TestCase[] = [];
  let current: TestCase | null = null;

  for (const raw of lines) {
    const t = raw.trim();
    const defMatch = t.match(/^def (test_\w+)\s*\(\s*\)\s*:/);
    if (defMatch) {
      const rawName = defMatch[1].replace(/^test_/, '').replace(/_/g, ' ');
      current = { name: rawName, steps: [], assertions: [] };
      cases.push(current);
      continue;
    }
    const checkMatch = t.match(/^\s*check\s*\(\s*["']([^"']+)["']/);
    if (checkMatch) {
      current = { name: checkMatch[1], steps: [], assertions: [] };
      cases.push(current);
      continue;
    }
    if (!current) continue;
    if (t.startsWith('# ') && !t.match(/^#\s*[-=─]+\s*$/)) {
      const step = t.slice(2).trim();
      if (step.length > 3) current.steps.push(step);
      continue;
    }
    if (t.startsWith('assert ')) {
      const msg = t.match(/,\s*["']([^"']{5,})["']\s*$/)?.[1];
      if (msg) current.assertions.push(msg);
    }
  }
  return cases;
}

function prettyName(flowId: string) {
  return flowId.replace(/[-_]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function relativeTime(iso: string) {
  const ms = Date.now() - new Date(iso).getTime();
  const m  = Math.floor(ms / 60000);
  if (m < 2)  return 'just now';
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
}

// ── Suite detail bullets ──────────────────────────────────────────────────────

function getSuiteDetails(id: string): string[] {
  switch (id) {
    case 'ui': return [
      'Home screen loads with all catalog items visible',
      'Navigation between tabs is smooth and consistent',
      'Buttons, modals, and drawers respond correctly',
      'Error states and empty states display properly',
      'Font sizes, spacing, and contrast pass accessibility checks',
    ];
    case 'transactions': return [
      'Credit card swipe, tap, and insert payment flows',
      'Cash payment with correct change calculation',
      'Refund and void transaction handling',
      'Receipt printing and digital receipt delivery',
      'Split payments and multi-item cart checkout',
    ];
    case 'hardware': return [
      'Card reader connection and response time',
      'Receipt printer paper-out and jam detection',
      'Barcode scanner reads common formats (QR, EAN, UPC)',
      'Display brightness and touch response',
      'Network connectivity and failover behavior',
    ];
    case 'nova': return [
      'Full open-day to close-day business cycle',
      'Shift management and attendant login/logout',
      'Inventory sync and stock level alerts',
      'Multi-operator concurrent session handling',
      'End-of-day reporting and data reconciliation',
    ];
    default: return [];
  }
}

// ── Main component ────────────────────────────────────────────────────────────

export default function Tests() {
  const [files,         setFiles]         = useState<TestFile[]>([]);
  const [selected,      setSelected]      = useState<TestFile | null>(null);
  const [parsed,        setParsed]        = useState<TestCase[]>([]);
  const [loading,       setLoading]       = useState(false);
  const [search,        setSearch]        = useState('');
  const [expanded,      setExpanded]      = useState<Set<number>>(new Set());
  const [contentCache,  setContentCache]  = useState<Record<string, string>>({});
  const [activeSection, setActiveSection] = useState<'suites' | 'generated'>('suites');
  const [expandedSuite, setExpandedSuite] = useState<string | null>(null);

  useEffect(() => { loadFiles(); }, []);

  function loadFiles() {
    setLoading(true);
    window.electronAPI?.generator?.listTests?.()
      .then((f: TestFile[]) => { setFiles(f ?? []); setLoading(false); })
      .catch(() => setLoading(false));
  }

  function selectFile(f: TestFile) {
    setSelected(f);
    setExpanded(new Set());
    const cached = contentCache[f.path];
    if (cached) { setParsed(parseTestCases(cached)); return; }
    window.electronAPI?.generator?.readFile?.(f.path)
      .then((code: string | null) => {
        if (!code) return;
        setContentCache(prev => ({ ...prev, [f.path]: code }));
        setParsed(parseTestCases(code));
      });
  }

  function toggleCase(i: number) {
    setExpanded(prev => {
      const next = new Set(prev);
      next.has(i) ? next.delete(i) : next.add(i);
      return next;
    });
  }

  async function deleteFile(f: TestFile) {
    if (!window.confirm(`Delete "${prettyName(f.flowId)}"?\nThis cannot be undone.`)) return;
    const result = await window.electronAPI?.generator?.deleteFile?.(f.path);
    if (result?.ok !== false) {
      setFiles(prev => prev.filter(x => x.path !== f.path));
      if (selected?.path === f.path) { setSelected(null); setParsed([]); }
    }
  }

  const grouped = useMemo(() => {
    const q = search.toLowerCase();
    const filtered = files.filter(f =>
      !q ||
      f.flowId.toLowerCase().includes(q) ||
      f.name.toLowerCase().includes(q)   ||
      f.machine.toLowerCase().includes(q)||
      (f.ticket ?? '').toLowerCase().includes(q)
    );
    const map: Record<string, TestFile[]> = {};
    for (const f of filtered) {
      const key = f.machine || 'Unknown';
      if (!map[key]) map[key] = [];
      map[key].push(f);
    }
    return map;
  }, [files, search]);

  const totalGenerated = files.length;
  const colors = selected ? palette(selected.machine) : null;
  const totalTests = STATIC_SUITES.reduce((a, s) => a + s.count, 0) + totalGenerated;

  return (
    <main className="ml-64 pt-20 px-8 pb-20 min-h-screen">

      {/* ── Page header ────────────────────────────────────────────────── */}
      <section className="mb-8 flex justify-between items-end">
        <div>
          <span className="text-primary-container text-xs font-bold tracking-[0.2em] uppercase mb-2 block font-label">
            Test Coverage
          </span>
          <h2 className="text-4xl font-extrabold font-headline tracking-tighter text-white">
            Test Browser
          </h2>
          <p className="text-white/40 mt-1.5 font-body text-sm">
            All test suites for the{' '}
            <span className="text-blue-400 font-bold">Nova 55F</span>{' '}
            — {totalTests} total tests
          </p>
        </div>
        <button
          onClick={loadFiles}
          className="flex items-center gap-2 px-4 py-2.5 bg-surface-container-high text-white/50 text-xs font-semibold rounded-xl border border-outline-variant/15 hover:text-white hover:bg-surface-container-highest transition-all"
        >
          <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </section>

      {/* ── Machine card ───────────────────────────────────────────────── */}
      <div className="bg-surface-container-low rounded-2xl border border-blue-400/20 overflow-hidden mb-8">

        {/* Machine header */}
        <div className="bg-blue-400/8 border-b border-blue-400/15 px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-xl bg-blue-400/15 border border-blue-400/25 flex items-center justify-center">
              <MonitorSmartphone size={20} className="text-blue-400" />
            </div>
            <div>
              <div className="text-lg font-black text-blue-400 tracking-tight leading-none">Nova 55F</div>
              <div className="text-[11px] text-white/35 mt-1 font-mono flex items-center gap-2">
                <span>af8e6020</span>
                <span className="text-white/20">·</span>
                <span>Android 10</span>
                <span className="text-white/20">·</span>
                <span className="text-emerald-400 font-bold">● Connected</span>
              </div>
            </div>
          </div>
          <div className="text-right">
            <div className="text-2xl font-black text-white">{totalTests}</div>
            <div className="text-[10px] text-white/30 uppercase tracking-widest">Total Tests</div>
          </div>
        </div>

        {/* Section tabs */}
        <div className="flex border-b border-outline-variant/10 px-6">
          {[
            { id: 'suites'    as const, label: 'Test Suites',     icon: Layers,    count: STATIC_SUITES.reduce((a, s) => a + s.count, 0) },
            { id: 'generated' as const, label: 'Generated Tests', icon: FileCode2, count: totalGenerated },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveSection(tab.id)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-bold transition-all border-b-2 -mb-px ${
                activeSection === tab.id
                  ? 'text-blue-400 border-blue-400'
                  : 'text-white/30 border-transparent hover:text-white/60'
              }`}
            >
              <tab.icon size={13} />
              {tab.label}
              <span className={`text-[10px] px-1.5 py-0.5 rounded-md font-black ${
                activeSection === tab.id
                  ? 'bg-blue-400/15 text-blue-400'
                  : 'bg-white/5 text-white/30'
              }`}>{tab.count}</span>
            </button>
          ))}
        </div>

        {/* ── Suites panel ──────────────────────────────────────────── */}
        <AnimatePresence mode="wait">
          {activeSection === 'suites' && (
            <motion.div
              key="suites"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.15 }}
              className="p-6 grid grid-cols-2 gap-4"
            >
              {STATIC_SUITES.map(suite => (
                <div key={suite.id}>
                  <motion.button
                    whileHover={{ y: -1 }}
                    onClick={() => setExpandedSuite(expandedSuite === suite.id ? null : suite.id)}
                    className={`w-full text-left p-5 rounded-xl border transition-all ${
                      expandedSuite === suite.id
                        ? `${suite.bg} ${suite.border}`
                        : 'bg-surface-container-high border-outline-variant/10 hover:border-outline-variant/25'
                    }`}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${suite.bg} border ${suite.border}`}>
                        <suite.icon size={17} className={suite.accent} />
                      </div>
                      <div className="flex items-center gap-1.5">
                        <span className={`text-2xl font-black ${suite.accent}`}>{suite.count}</span>
                        <span className="text-[10px] text-white/25 font-semibold mt-1">tests</span>
                      </div>
                    </div>
                    <div className={`text-sm font-black tracking-tight mb-1 ${expandedSuite === suite.id ? suite.accent : 'text-white/80'}`}>
                      {suite.label}
                    </div>
                    <div className="text-[11px] text-white/35 leading-relaxed mb-3">
                      {suite.description}
                    </div>
                    <div className="flex items-center gap-2">
                      <motion.div
                        whileHover={{ scale: 1.04 }}
                        whileTap={{ scale: 0.97 }}
                        onClick={e => e.stopPropagation()}
                        className={`flex items-center gap-1.5 text-[11px] font-bold px-3 py-1.5 rounded-lg ${suite.bg} ${suite.accent} border ${suite.border} cursor-pointer`}
                      >
                        <Play size={10} className="fill-current" />
                        Run Suite
                      </motion.div>
                      <span className="text-[10px] text-white/25">
                        {expandedSuite === suite.id ? '▲ hide' : '▼ details'}
                      </span>
                    </div>
                  </motion.button>

                  <AnimatePresence>
                    {expandedSuite === suite.id && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        className="overflow-hidden"
                      >
                        <div className={`mt-2 p-4 rounded-xl border ${suite.bg} ${suite.border} space-y-2`}>
                          <div className={`text-[10px] font-black uppercase tracking-widest ${suite.accent} mb-3`}>
                            What this suite covers
                          </div>
                          {getSuiteDetails(suite.id).map((detail, i) => (
                            <div key={i} className="flex items-start gap-2.5">
                              <CheckCircle2 size={11} className={`${suite.accent} mt-0.5 shrink-0 opacity-70`} />
                              <span className="text-[12px] text-white/55 leading-relaxed">{detail}</span>
                            </div>
                          ))}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              ))}
            </motion.div>
          )}

          {/* ── Generated tests panel ────────────────────────────── */}
          {activeSection === 'generated' && (
            <motion.div
              key="generated"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.15 }}
              className="p-6"
            >
              {/* Search */}
              <div className="mb-5 relative">
                <Search size={13} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-white/20" />
                <input
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  placeholder="Search by name, ticket ID, or device…"
                  className="w-full bg-surface-container-high border border-outline-variant/10 rounded-xl pl-9 pr-10 py-2.5 text-sm text-white/70 placeholder-white/20 focus:outline-none focus:border-blue-400/30 transition-all"
                />
                {search && (
                  <button onClick={() => setSearch('')} className="absolute right-3.5 top-1/2 -translate-y-1/2 text-white/20 hover:text-white/60">
                    <X size={13} />
                  </button>
                )}
              </div>

              {/* Two-column layout */}
              <div className="flex gap-5 items-start">

                {/* Left: file list grouped by machine */}
                <div className="w-60 shrink-0 space-y-5">
                  {files.length === 0 && !loading && (
                    <div className="bg-surface-container-high rounded-xl border border-outline-variant/5 p-8 text-center">
                      <FileCode2 size={28} className="text-white/10 mx-auto mb-3" />
                      <div className="text-sm text-white/30">No tests generated yet.</div>
                      <div className="text-xs text-white/15 mt-1">Run the Test Generator agent.</div>
                    </div>
                  )}

                  {Object.entries(grouped).map(([machineName, machineFiles]) => {
                    const c = palette(machineName);
                    return (
                      <div key={machineName}>
                        <div className="flex items-center gap-2 mb-2 px-1">
                          <div className={`w-2 h-2 rounded-full ${c.dot} shrink-0`} />
                          <span className={`text-[10px] font-black uppercase tracking-widest ${c.text}`}>
                            {machineName}
                          </span>
                          <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded-md ${c.bg} ${c.text} ml-auto`}>
                            {machineFiles.length}
                          </span>
                        </div>
                        <div className="space-y-1.5">
                          {machineFiles.map(f => (
                            <FileCard
                              key={f.path}
                              file={f}
                              isSelected={selected?.path === f.path}
                              onClick={() => selectFile(f)}
                              onDelete={() => deleteFile(f)}
                            />
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Right: test detail */}
                <div className="flex-1 min-w-0">
                  {!selected ? (
                    <div className="bg-surface-container-high rounded-xl border border-outline-variant/5 p-12 text-center">
                      <ClipboardList size={36} className="text-white/10 mx-auto mb-3" />
                      <div className="text-white/30 text-sm">Select a test on the left to view its steps</div>
                    </div>
                  ) : (
                    <motion.div
                      key={selected.path}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="bg-surface-container-high rounded-xl border border-outline-variant/5 overflow-hidden"
                    >
                      {/* Machine banner */}
                      <div className={`px-5 py-4 ${colors!.bg} border-b-2 ${colors!.border}`}>
                        <div className="flex items-center gap-3">
                          <div className={`w-3 h-3 rounded-full ${colors!.dot}`} />
                          <div className="flex-1">
                            <div className={`text-lg font-black ${colors!.text} leading-none`}>{selected.machine}</div>
                            <div className="text-[10px] text-white/35 font-mono mt-1 flex items-center gap-2">
                              <Cpu size={9} className="opacity-60" />
                              Android {selected.android}
                              <span className="text-white/15">·</span>
                              com.nayax.pos
                              {selected.ticket && (
                                <>
                                  <span className="text-white/15">·</span>
                                  <span className={`flex items-center gap-1 font-bold ${colors!.text}`}>
                                    <Ticket size={9} />
                                    {selected.ticket}
                                  </span>
                                </>
                              )}
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* File name + controls */}
                      <div className="px-5 py-3 border-b border-outline-variant/5 bg-surface-container-highest flex justify-between items-center">
                        <div className="flex items-center gap-2.5">
                          <FileCode2 size={13} className={colors!.text} />
                          <div>
                            <div className="font-bold text-white text-sm">{prettyName(selected.flowId)}</div>
                            <div className="text-[10px] text-white/25 font-mono">{selected.name}</div>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => setExpanded(new Set(parsed.map((_, i) => i)))}
                            className="text-[10px] px-2 py-1 text-white/30 hover:text-white/60 bg-surface-container-low rounded-lg transition-all"
                          >
                            Expand all
                          </button>
                          <button
                            onClick={() => setExpanded(new Set())}
                            className="text-[10px] px-2 py-1 text-white/30 hover:text-white/60 bg-surface-container-low rounded-lg transition-all"
                          >
                            Collapse
                          </button>
                          <span className="text-[10px] text-white/20 font-mono">{parsed.length} cases</span>
                        </div>
                      </div>

                      {/* Test cases */}
                      <div className="p-5 space-y-2.5 max-h-[50vh] overflow-y-auto">
                        {parsed.length === 0 && (
                          <div className="text-center py-8 text-white/20 text-sm">No test cases found.</div>
                        )}
                        {parsed.map((tc, i) => (
                          <TestCaseCard
                            key={i}
                            index={i}
                            testCase={tc}
                            accentColor={colors!.text}
                            isExpanded={expanded.has(i)}
                            onToggle={() => toggleCase(i)}
                          />
                        ))}
                      </div>
                    </motion.div>
                  )}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </main>
  );
}

// ── File card ─────────────────────────────────────────────────────────────────

function FileCard({ file, isSelected, onClick, onDelete }: {
  file:       TestFile;
  isSelected: boolean;
  onClick:    () => void;
  onDelete:   () => void;
}) {
  const c = palette(file.machine);
  const [hovered, setHovered] = useState(false);

  return (
    <motion.div
      whileHover={{ x: 2 }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={`relative w-full text-left px-3.5 py-2.5 rounded-xl border transition-all cursor-pointer ${
        isSelected
          ? `${c.bg} ${c.border} ${c.text}`
          : 'bg-surface-container-high border-outline-variant/10 text-white/50 hover:text-white/80 hover:border-outline-variant/25'
      }`}
      onClick={onClick}
    >
      <div className="flex items-center gap-2 mb-1 pr-6">
        <FileCode2 size={10} className={isSelected ? '' : 'text-white/20'} />
        <span className="text-[11px] font-bold truncate">{prettyName(file.flowId)}</span>
      </div>
      <div className="flex items-center gap-2">
        {file.ticket && (
          <span className={`text-[9px] font-black px-1.5 py-0.5 rounded ${c.bg} ${c.text} shrink-0`}>
            {file.ticket}
          </span>
        )}
        <Clock size={8} className="text-white/20 shrink-0 ml-auto" />
        <span className="text-[9px] text-white/25 font-mono">{relativeTime(file.modified)}</span>
      </div>

      {/* Delete button — appears on hover */}
      <AnimatePresence>
        {hovered && (
          <motion.button
            key="del"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ duration: 0.1 }}
            onClick={e => { e.stopPropagation(); onDelete(); }}
            className="absolute top-2 right-2 w-5 h-5 flex items-center justify-center rounded-md bg-red-500/15 hover:bg-red-500/30 text-red-400 transition-colors"
          >
            <Trash2 size={10} />
          </motion.button>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ── Test case card ────────────────────────────────────────────────────────────

function TestCaseCard({ index, testCase, accentColor, isExpanded, onToggle }: {
  index:       number;
  testCase:    TestCase;
  accentColor: string;
  isExpanded:  boolean;
  onToggle:    () => void;
}) {
  const hasContent = testCase.steps.length > 0 || testCase.assertions.length > 0;
  return (
    <div className="bg-surface-container-highest rounded-xl border border-outline-variant/5 overflow-hidden">
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-white/3 transition-all"
      >
        <div className="w-5 h-5 rounded-full flex items-center justify-center shrink-0 bg-surface-container-low border border-outline-variant/20">
          <span className={`text-[9px] font-black ${accentColor}`}>{index + 1}</span>
        </div>
        <span className="flex-1 text-[12px] font-semibold text-white/80 capitalize">{testCase.name}</span>
        <div className="flex items-center gap-2 shrink-0">
          {testCase.steps.length > 0 && (
            <span className="text-[10px] text-white/25">{testCase.steps.length} steps</span>
          )}
          {testCase.assertions.length > 0 && (
            <span className="text-[10px] text-emerald-400/60">{testCase.assertions.length} checks</span>
          )}
          {hasContent
            ? isExpanded
              ? <ChevronDown  size={13} className="text-white/25" />
              : <ChevronRight size={13} className="text-white/25" />
            : <span className="text-[10px] text-white/15">empty</span>}
        </div>
      </button>

      <AnimatePresence>
        {isExpanded && hasContent && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.16 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 pt-2 space-y-1.5 border-t border-outline-variant/5">
              {testCase.steps.map((step, si) => (
                <div key={si} className="flex items-start gap-2.5">
                  <div className="w-4 h-4 rounded bg-surface-container-low flex items-center justify-center shrink-0 mt-0.5">
                    <span className="text-[8px] text-white/25 font-mono">{si + 1}</span>
                  </div>
                  <span className="text-[11px] text-white/60 leading-relaxed">{step}</span>
                </div>
              ))}
              {testCase.assertions.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-outline-variant/5 space-y-1.5">
                  <div className="text-[9px] font-black uppercase tracking-widest text-emerald-400/50 mb-2">Verifications</div>
                  {testCase.assertions.map((a, ai) => (
                    <div key={ai} className="flex items-start gap-2">
                      <CheckCircle2 size={11} className="text-emerald-400/50 mt-0.5 shrink-0" />
                      <span className="text-[11px] text-white/40 leading-relaxed">{a}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
