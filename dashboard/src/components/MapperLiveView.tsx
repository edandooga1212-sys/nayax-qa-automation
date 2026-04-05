import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Monitor, RefreshCw, ChevronUp, ChevronDown,
  Edit2, Check, Loader2, Wifi, WifiOff,
  Play, Trash2, Save, MousePointer, PlusCircle, X, FileJson,
  Circle, ListOrdered, BookOpen, ChevronRight, Clock,
} from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface FlowStep {
  id:         string;
  type:       'tap' | 'swipe' | 'press_key' | 'screen_change' | 'assert';
  label:      string;
  resourceId?: string;
  text?:      string;
  x?:         number;
  y?:         number;
  direction?: string;
  key?:       string;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function stepIcon(type: FlowStep['type']): string {
  switch (type) {
    case 'tap':           return '👆';
    case 'swipe':         return '👋';
    case 'press_key':     return '⌨️';
    case 'screen_change': return '📱';
    default:              return '✓';
  }
}

// ── Friendly element name ─────────────────────────────────────────────────────

function friendlyName(raw: string): string {
  // Strip package prefix: "com.nayax.pos:id/itemContent" → "itemContent"
  let s = raw.replace(/^[\w.]+:id\//i, '');
  // Strip trailing dot-segments like ".Selectable", ".Clickable"
  s = s.replace(/\.(Selectable|Clickable|Focusable|Enabled)$/gi, '');
  // camelCase / PascalCase → words
  s = s.replace(/([a-z])([A-Z])/g, '$1 $2');
  // underscores / hyphens → spaces
  s = s.replace(/[_-]+/g, ' ');
  // Trim and capitalise first letter
  s = s.trim();
  return s.charAt(0).toUpperCase() + s.slice(1) || raw;
}

// ── Component ─────────────────────────────────────────────────────────────────

export default function MapperLiveView({ onClose }: { onClose?: () => void }) {
  // Screen
  const [screenshot,     setScreenshot]     = useState<string | null>(null);
  const [deviceDims,     setDeviceDims]     = useState({ w: 1080, h: 1920 });
  const [adbConnected,   setAdbConnected]   = useState(false);
  const [isCapturing,    setIsCapturing]    = useState(false);

  // Elements
  const [elements,       setElements]       = useState<MappedElement[]>([]);
  const [editingId,      setEditingId]      = useState<string | null>(null);
  const [editValue,      setEditValue]      = useState('');
  const [selectedId,     setSelectedId]     = useState<string | null>(null);

  // Mapper state
  const [pausedScreen,   setPausedScreen]   = useState<string | null>(null);
  const [mapperDone,     setMapperDone]     = useState(false);
  const [pageName,       setPageName]       = useState('');

  // Interaction
  const [mode,           setMode]           = useState<'add' | 'navigate'>('navigate');
  const [isTapping,      setIsTapping]      = useState(false);
  const [isIdentifying,  setIsIdentifying]  = useState(false);
  const [clickIndicator, setClickIndicator] = useState<{ x: number; y: number } | null>(null);

  const [scenarioCount,  setScenarioCount]  = useState(0);
  const [isLoading,      setIsLoading]      = useState(false);

  // Flow Recorder
  const [activeTab,      setActiveTab]      = useState<'elements' | 'flow' | 'flows'>('elements');
  const [isRecording,    setIsRecording]    = useState(false);
  const [flowSteps,      setFlowSteps]      = useState<FlowStep[]>([]);
  const [flowName,       setFlowName]       = useState('');
  const [savedFlows,     setSavedFlows]     = useState<{ id: string; name: string; steps: FlowStep[]; savedAt: string }[]>([]);
  const [savingFlow,     setSavingFlow]     = useState(false);

  const imgRef      = useRef<HTMLImageElement>(null);
  const pollRef     = useRef<ReturnType<typeof setInterval> | null>(null);
  const elementsRef = useRef<MappedElement[]>([]);

  // Keep elementsRef in sync so callbacks can read current elements without stale closure
  useEffect(() => { elementsRef.current = elements; }, [elements]);

  // ── Flow helpers ──────────────────────────────────────────────────────────

  const addFlowStep = useCallback((step: Omit<FlowStep, 'id'>) => {
    setFlowSteps(prev => [
      ...prev,
      { ...step, id: `step_${Date.now()}_${Math.random().toString(36).slice(2, 6)}` },
    ]);
  }, []);

  // When recording toggled — start/stop the physical tap listener
  useEffect(() => {
    if (!window.electronAPI) return;
    const api = (window.electronAPI as any).mapper;
    if (isRecording) {
      api.startTapListener?.();
    } else {
      api.stopTapListener?.();
    }
    return () => { if (isRecording) api.stopTapListener?.(); };
  }, [isRecording]);

  const saveFlow = useCallback(async () => {
    if (!window.electronAPI || !flowSteps.length) return;
    setSavingFlow(true);
    const name = flowName.trim() || `Flow ${new Date().toLocaleTimeString()}`;
    try {
      const result = await (window.electronAPI as any).mapper.saveFlow(name, flowSteps);
      if (result) {
        setSavedFlows(prev => [
          ...prev,
          { id: `flow_${Date.now()}`, name, steps: flowSteps, savedAt: new Date().toISOString() },
        ]);
        setFlowSteps([]);
        setFlowName('');
        setIsRecording(false);
      }
    } finally {
      setSavingFlow(false);
    }
  }, [flowName, flowSteps]);

  // ── ADB ───────────────────────────────────────────────────────────────────

  const captureScreen = useCallback(async () => {
    if (!window.electronAPI) return;
    setIsCapturing(true);
    try {
      const data = await window.electronAPI.mapper.screencap();
      if (data) {
        setScreenshot(data);
        setAdbConnected(true);
        const img = new Image();
        img.onload = () => setDeviceDims({ w: img.naturalWidth, h: img.naturalHeight });
        img.src = data;
      } else {
        setAdbConnected(false);
      }
    } finally {
      setIsCapturing(false);
    }
  }, []);

  useEffect(() => {
    captureScreen();
    pollRef.current = setInterval(captureScreen, 2500);
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [captureScreen]);

  // ── IPC: streaming elements + pause events ────────────────────────────────

  useEffect(() => {
    if (!window.electronAPI) return;

    (window.electronAPI as any).mapper.getFlows?.().then((flows: any[]) => {
      if (flows?.length) setSavedFlows(flows);
    });

    window.electronAPI.mapper.getState().then(({ elements: existing, pausedScreen: paused }) => {
      if (existing.length > 0) setElements(existing);
      if (paused) { setPausedScreen(paused); setPageName(paused); captureScreen(); }
    });

    window.electronAPI.mapper.onLog((line) => {
      if (line.includes('Loading indicator detected')) setIsLoading(true);
      if (line.includes('Loading complete') || line.includes('Loading wait timed out')) setIsLoading(false);
    });

    window.electronAPI.mapper.onElement((elem) => {
      setIsLoading(false);
      setElements(prev => prev.some(e => e.id === elem.id) ? prev : [...prev, elem]);
    });

    window.electronAPI.mapper.onPaused((screenName) => {
      setPausedScreen(screenName);
      setPageName(screenName);
      setMapperDone(false);
      captureScreen();
    });

    window.electronAPI.mapper.onDone(() => {
      setPausedScreen(null);
      setMapperDone(true);
    });

    (window.electronAPI as any).mapper.onPhysicalTap?.((pos: { x: number; y: number }) => {
      setIsRecording(recording => {
        if (!recording) return recording;
        // Find the smallest element in the cache whose bounds contain this tap
        const hit = elementsRef.current
          .filter(el => {
            const b = el.bounds;
            return pos.x >= b.x && pos.x <= b.x + b.width &&
                   pos.y >= b.y && pos.y <= b.y + b.height;
          })
          .sort((a, b) => (a.bounds.width * a.bounds.height) - (b.bounds.width * b.bounds.height))[0];
        if (!hit) return recording; // tap outside any known element — skip
        setFlowSteps(prev => [
          ...prev,
          {
            id:         `step_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
            type:       'tap' as const,
            label:      `Tap "${hit.name}"`,
            resourceId: hit.resourceId || undefined,
            text:       hit.text       || undefined,
          },
        ]);
        setTimeout(captureScreen, 800);
        return recording;
      });
    });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── Save ──────────────────────────────────────────────────────────────────

  const saveElements = useCallback(async (name: string) => {
    if (!window.electronAPI || !name.trim()) return;
    await window.electronAPI.mapper.saveElements(name.trim(), elements);
  }, [elements]);

  // ── Continue (mapper) ─────────────────────────────────────────────────────

  const handleContinue = async () => {
    if (!window.electronAPI) return;
    const name = pageName || pausedScreen || 'Unnamed Page';
    await saveElements(name);
    const saved = await window.electronAPI.mapper.saveScenario(name, elements);
    if (saved) setScenarioCount(c => c + 1);
    setPausedScreen(null);
    setElements(prev => prev.filter(e => e.isManual));
    await window.electronAPI.mapper.continue();
  };

  // ── Device scroll ─────────────────────────────────────────────────────────

  const scrollDevice = async (dir: 'up' | 'down') => {
    if (!window.electronAPI) return;
    const midX = deviceDims.w / 2;
    const from = dir === 'down' ? deviceDims.h * 0.72 : deviceDims.h * 0.28;
    const to   = dir === 'down' ? deviceDims.h * 0.28 : deviceDims.h * 0.72;
    await window.electronAPI.mapper.swipe(midX, from, midX, to, 400);
    if (isRecording) addFlowStep({ type: 'swipe', label: `Scroll ${dir}`, direction: dir });
    setTimeout(captureScreen, 700);
  };

  // ── Screen click ─────────────────────────────────────────────────────────

  const handleScreenClick = async (e: React.MouseEvent<HTMLDivElement>) => {
    if (!screenshot || !imgRef.current) return;
    const rect = imgRef.current.getBoundingClientRect();
    const relX = e.clientX - rect.left;
    const relY = e.clientY - rect.top;
    const devX = Math.round((relX / rect.width)  * deviceDims.w);
    const devY = Math.round((relY / rect.height) * deviceDims.h);

    setClickIndicator({ x: relX, y: relY });
    setTimeout(() => setClickIndicator(null), 900);

    if (mode === 'navigate') {
      setIsTapping(true);
      try {
        const tappedElem = elements.find(el => {
          const b = el.bounds;
          return devX >= b.x && devX <= b.x + b.width && devY >= b.y && devY <= b.y + b.height;
        });

        const result = await window.electronAPI!.mapper.navigateTap(devX, devY);

        if (isRecording && tappedElem) {
          addFlowStep({
            type:       'tap',
            label:      `Tap "${tappedElem.name}"`,
            resourceId: tappedElem.resourceId || undefined,
            text:       tappedElem.text       || undefined,
          });
        }

        if (result.changed) {
          if (isRecording) addFlowStep({ type: 'screen_change', label: 'Screen changed — new elements loaded' });
          setElements([]);
          for (let i = 0; i < result.elements.length; i++) {
            const elem = result.elements[i];
            await new Promise(r => setTimeout(r, 60));
            setElements(prev => prev.some(el => el.id === elem.id) ? prev : [...prev, elem]);
          }
          captureScreen();
        } else {
          captureScreen();
        }
      } finally {
        setIsTapping(false);
      }
    } else {
      const newId = `manual_${Date.now()}`;
      const newElem: MappedElement = {
        id:       newId,
        name:     'New Element',
        bounds:   { x: devX - 55, y: devY - 28, width: 110, height: 56 },
        type:     'button',
        isManual: true,
      };
      setElements(prev => [...prev, newElem]);
      setSelectedId(newId);
      setEditingId(newId);
      setEditValue('New Element');
    }
  };

  // ── Inline edit ───────────────────────────────────────────────────────────

  const startEdit = (elem: MappedElement, e?: React.MouseEvent) => {
    e?.stopPropagation();
    setEditingId(elem.id);
    setEditValue(elem.name);
  };

  const saveEdit = (id: string) => {
    if (editValue.trim())
      setElements(prev => prev.map(e => e.id === id ? { ...e, name: editValue.trim() } : e));
    setEditingId(null);
  };

  const removeElement = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setElements(prev => prev.filter(el => el.id !== id));
    if (selectedId === id) setSelectedId(null);
  };

  // ── Overlays ──────────────────────────────────────────────────────────────

  const renderOverlays = () => elements.map(elem => {
    const lp    = (elem.bounds.x / deviceDims.w) * 100;
    const tp    = (elem.bounds.y / deviceDims.h) * 100;
    const wp    = (elem.bounds.width  / deviceDims.w) * 100;
    const hp    = (elem.bounds.height / deviceDims.h) * 100;
    const color = elem.isManual ? '#facc15' : '#ffd700';
    return (
      <div key={elem.id} className="absolute cursor-pointer"
        style={{
          left: `${lp}%`, top: `${tp}%`, width: `${wp}%`, height: `${hp}%`,
          border: `1.5px solid ${color}`, backgroundColor: `${color}11`,
        }}
        onClick={e => { e.stopPropagation(); setSelectedId(elem.id); startEdit(elem, e); }}
      >
        <span
          className="absolute -top-[14px] left-0 text-[7px] font-bold px-1 py-px rounded-sm whitespace-nowrap overflow-hidden max-w-[90px] text-ellipsis"
          style={{ background: color, color: '#131313', lineHeight: '12px' }}
        >
          {elem.name}
        </span>
      </div>
    );
  });

  // ── Derived ───────────────────────────────────────────────────────────────

  const autoMapped = elements.filter(e => !e.isManual).length;
  const manuals    = elements.filter(e =>  e.isManual).length;

  // ── Sub-components ────────────────────────────────────────────────────────

  const ElementsTab = () => {
    // Build display groups: unique friendly names get their own row with a count badge
    type Group = { label: string; ids: string[]; isManual: boolean; rep: MappedElement };
    const groups: Group[] = [];
    const seen = new Map<string, Group>();
    for (const elem of elements) {
      const label = friendlyName(elem.name);
      if (seen.has(label)) {
        seen.get(label)!.ids.push(elem.id);
      } else {
        const g: Group = { label, ids: [elem.id], isManual: !!elem.isManual, rep: elem };
        groups.push(g);
        seen.set(label, g);
      }
    }

    return (
      <div className="flex flex-col flex-1 min-h-0">
        {/* Scrollable list */}
        <div className="flex-1 overflow-y-auto py-2 px-2 space-y-0.5 min-h-0">
          {groups.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full py-12 gap-3 text-center px-4">
              <div className="w-8 h-8 rounded-full flex items-center justify-center" style={{ background: 'rgba(255,215,0,0.08)' }}>
                <PlusCircle size={16} style={{ color: 'rgba(255,215,0,0.3)' }} />
              </div>
              <p className="text-xs leading-relaxed" style={{ color: 'rgba(255,255,255,0.3)' }}>
                No elements yet — run the mapper or click the screen in Add mode
              </p>
            </div>
          ) : groups.map(g => {
            const elem = g.rep;
            const isSelected = g.ids.includes(selectedId ?? '');
            return (
              <div
                key={g.label}
                className="group flex items-center gap-2 px-3 py-2 rounded-xl cursor-pointer transition-all"
                style={{
                  background: isSelected ? 'rgba(255,215,0,0.07)' : 'transparent',
                  border: isSelected ? '1px solid rgba(255,215,0,0.15)' : '1px solid transparent',
                }}
                onMouseEnter={e => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = 'rgba(255,255,255,0.04)'; }}
                onMouseLeave={e => { if (!isSelected) (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
                onClick={() => { setSelectedId(elem.id); startEdit(elem); }}
              >
                {/* Dot */}
                <div className="w-2 h-2 rounded-full shrink-0" style={{ background: g.isManual ? '#facc15' : '#ffd700' }} />

                {/* Name / edit */}
                {editingId === elem.id ? (
                  <div className="flex-1 flex items-center gap-1.5 min-w-0" onClick={e => e.stopPropagation()}>
                    <input
                      autoFocus value={editValue}
                      onChange={e => setEditValue(e.target.value)}
                      onKeyDown={e => { if (e.key === 'Enter') saveEdit(elem.id); if (e.key === 'Escape') setEditingId(null); }}
                      className="flex-1 text-xs text-white px-2 py-1 rounded-lg outline-none min-w-0"
                      style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,215,0,0.35)' }}
                    />
                    <button onClick={() => saveEdit(elem.id)} className="shrink-0" style={{ color: '#ffd700' }}>
                      <Check size={12} />
                    </button>
                  </div>
                ) : (
                  <>
                    <span className="flex-1 text-xs truncate" style={{ color: 'rgba(255,255,255,0.8)' }}>
                      {g.label}
                    </span>
                    {/* Count badge for duplicates */}
                    {g.ids.length > 1 && (
                      <span
                        className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded-full"
                        style={{ background: 'rgba(255,215,0,0.1)', color: 'rgba(255,215,0,0.6)' }}
                      >
                        ×{g.ids.length}
                      </span>
                    )}
                    <button
                      onClick={e => { e.stopPropagation(); startEdit(elem, e); }}
                      className="opacity-0 group-hover:opacity-60 hover:!opacity-100 transition-all p-0.5 shrink-0"
                      style={{ color: 'rgba(255,255,255,0.6)' }} title="Rename"
                    >
                      <Edit2 size={10} />
                    </button>
                    <button
                      onClick={e => { e.stopPropagation(); g.ids.forEach(id => removeElement(id, e)); }}
                      className="opacity-0 group-hover:opacity-40 hover:!opacity-100 transition-all p-0.5 shrink-0 hover:text-red-400"
                      style={{ color: 'rgba(255,255,255,0.4)' }} title="Delete"
                    >
                      <Trash2 size={10} />
                    </button>
                  </>
                )}
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="shrink-0 flex items-center justify-between px-4 py-2.5" style={{ borderTop: '1px solid rgba(255,255,255,0.06)' }}>
          <div className="flex items-center gap-3 text-[10px] font-mono" style={{ color: 'rgba(255,255,255,0.3)' }}>
            <span>{autoMapped} auto</span>
            <span style={{ color: 'rgba(255,255,255,0.12)' }}>·</span>
            <span>{manuals} manual</span>
            <span style={{ color: 'rgba(255,255,255,0.12)' }}>·</span>
            <span>{groups.length} unique</span>
            {elements.length !== groups.length && (
              <><span style={{ color: 'rgba(255,255,255,0.12)' }}>·</span>
              <span>{elements.length} total</span></>
            )}
          </div>
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.96 }}
            onClick={() => saveElements(pageName || 'Unnamed')}
            disabled={elements.length === 0}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-bold transition-all disabled:opacity-30"
            style={{ background: '#ffd700', color: '#0d0d1a' }}
          >
            <Save size={10} />
            Save
          </motion.button>
        </div>
      </div>
    );
  };

  const FlowTab = () => {
    const hasSteps = flowSteps.length > 0;

    return (
      <div className="flex flex-col flex-1 min-h-0">
        {/* Not recording & no steps → big CTA */}
        {!isRecording && !hasSteps && (
          <div className="flex flex-col flex-1 min-h-0">
            {/* Start Recording CTA */}
            <div className="flex flex-col items-center justify-center py-10 px-4 gap-4">
              <motion.button
                whileHover={{ scale: 1.04 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => { setIsRecording(true); setActiveTab('flow'); }}
                className="flex items-center gap-2.5 px-6 py-3 rounded-xl font-bold text-sm transition-all"
                style={{ background: 'linear-gradient(135deg, #a855f7, #7c3aed)', color: 'white' }}
              >
                <Circle size={14} />
                Start Recording
              </motion.button>
              <p className="text-[10px] text-center" style={{ color: 'rgba(255,255,255,0.3)' }}>
                Tap elements on the device screen to capture a flow
              </p>
            </div>

            {/* Saved flows */}
            {savedFlows.length > 0 && (
              <div className="flex-1 overflow-y-auto px-3 pb-3 space-y-1 min-h-0">
                <div
                  className="text-[9px] font-bold uppercase tracking-widest px-1 mb-2"
                  style={{ color: 'rgba(255,255,255,0.25)' }}
                >
                  Saved flows
                </div>
                {savedFlows.map(flow => (
                  <div
                    key={flow.id}
                    className="flex items-center gap-2.5 px-3 py-2 rounded-xl"
                    style={{ background: 'rgba(168,85,247,0.06)', border: '1px solid rgba(168,85,247,0.12)' }}
                  >
                    <FileJson size={11} style={{ color: '#a855f7' }} className="shrink-0" />
                    <span className="flex-1 text-xs truncate" style={{ color: 'rgba(255,255,255,0.7)' }}>
                      {flow.name}
                    </span>
                    <span
                      className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded-full"
                      style={{ background: 'rgba(168,85,247,0.15)', color: '#a855f7' }}
                    >
                      {flow.steps.length}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Recording active OR has steps → recording UI */}
        {(isRecording || hasSteps) && (
          <div className="flex flex-col flex-1 min-h-0">
            {/* Recording header */}
            <div
              className="shrink-0 flex items-center justify-between px-4 py-2.5"
              style={{ background: 'rgba(239,68,68,0.07)', borderBottom: '1px solid rgba(239,68,68,0.15)' }}
            >
              <div className="flex items-center gap-2">
                <Circle
                  size={9}
                  className="fill-red-500 text-red-500 animate-pulse"
                />
                <span className="text-xs font-bold" style={{ color: '#f87171' }}>
                  Recording
                </span>
                <span className="text-[10px]" style={{ color: 'rgba(255,255,255,0.3)' }}>
                  {flowSteps.length} step{flowSteps.length !== 1 ? 's' : ''}
                </span>
              </div>
              <button
                onClick={() => { setIsRecording(false); }}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[10px] font-bold transition-all"
                style={{ background: 'rgba(239,68,68,0.15)', color: '#f87171', border: '1px solid rgba(239,68,68,0.2)' }}
              >
                Stop
              </button>
            </div>

            {/* Steps list */}
            <div className="flex-1 overflow-y-auto px-3 py-2 space-y-1 min-h-0">
              {flowSteps.length === 0 ? (
                <div className="py-6 text-center text-[10px]" style={{ color: 'rgba(255,255,255,0.25)' }}>
                  Tap elements on the device to record steps…
                </div>
              ) : flowSteps.map((step, i) => (
                <motion.div
                  key={step.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.15 }}
                  className="group flex items-center gap-2.5 px-3 py-2 rounded-xl relative"
                  style={{
                    background: 'rgba(255,255,255,0.03)',
                    borderLeft: '2px solid rgba(168,85,247,0.3)',
                  }}
                >
                  <span className="text-[9px] font-mono w-4 shrink-0" style={{ color: 'rgba(255,255,255,0.2)' }}>
                    {i + 1}
                  </span>
                  <span className="text-sm shrink-0">{stepIcon(step.type)}</span>
                  <span className="flex-1 text-xs truncate" style={{ color: 'rgba(255,255,255,0.7)' }}>
                    {step.label}
                  </span>
                  <button
                    onClick={() => setFlowSteps(prev => prev.filter(s => s.id !== step.id))}
                    className="opacity-0 group-hover:opacity-100 transition-all p-0.5 shrink-0 hover:text-red-400"
                    style={{ color: 'rgba(255,255,255,0.3)' }}
                  >
                    <X size={9} />
                  </button>
                </motion.div>
              ))}
            </div>

            {/* Save / Discard form */}
            {hasSteps && (
              <div
                className="shrink-0 px-3 py-3 space-y-2"
                style={{ borderTop: '1px solid rgba(255,255,255,0.06)' }}
              >
                <input
                  value={flowName}
                  onChange={e => setFlowName(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && saveFlow()}
                  placeholder="Name this flow… (e.g. Login to Dashboard)"
                  className="w-full text-xs text-white px-3 py-2 rounded-xl outline-none placeholder:text-white/25 transition-all"
                  style={{ background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.1)' }}
                />
                <div className="flex gap-2">
                  <button
                    onClick={() => { setFlowSteps([]); setFlowName(''); setIsRecording(false); }}
                    className="flex-1 py-2 rounded-lg text-[10px] font-bold transition-all"
                    style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.45)' }}
                  >
                    Discard
                  </button>
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={saveFlow}
                    disabled={savingFlow || !hasSteps}
                    className="flex-[2] flex items-center justify-center gap-1.5 py-2 rounded-lg text-[10px] font-bold transition-all disabled:opacity-40"
                    style={{ background: 'linear-gradient(135deg, #a855f7, #7c3aed)', color: 'white' }}
                  >
                    {savingFlow ? <Loader2 size={10} className="animate-spin" /> : <Save size={10} />}
                    Save Flow ({flowSteps.length} steps)
                  </motion.button>
                </div>
              </div>
            )}

            {/* Saved flows (always shown below) */}
            {savedFlows.length > 0 && (
              <div
                className="shrink-0 px-3 pb-3 space-y-1 overflow-y-auto"
                style={{ maxHeight: 120, borderTop: '1px solid rgba(255,255,255,0.05)' }}
              >
                <div
                  className="text-[9px] font-bold uppercase tracking-widest px-1 pt-2 pb-1"
                  style={{ color: 'rgba(255,255,255,0.25)' }}
                >
                  Saved flows
                </div>
                {savedFlows.map(flow => (
                  <div
                    key={flow.id}
                    className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl"
                    style={{ background: 'rgba(168,85,247,0.06)', border: '1px solid rgba(168,85,247,0.12)' }}
                  >
                    <FileJson size={11} style={{ color: '#a855f7' }} className="shrink-0" />
                    <span className="flex-1 text-[10px] truncate" style={{ color: 'rgba(255,255,255,0.7)' }}>
                      {flow.name}
                    </span>
                    <span
                      className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded-full"
                      style={{ background: 'rgba(168,85,247,0.15)', color: '#a855f7' }}
                    >
                      {flow.steps.length}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  // ── Flows library tab ─────────────────────────────────────────────────────

  const FlowsTab = () => {
    const [expandedFlow, setExpandedFlow] = useState<string | null>(null);

    async function deleteFlow(id: string, name: string) {
      if (!window.confirm(`Delete flow "${name}"?\nThis cannot be undone.`)) return;
      try {
        await (window.electronAPI as any).mapper.deleteFlow?.(id);
        setSavedFlows(prev => prev.filter(f => f.id !== id));
        if (expandedFlow === id) setExpandedFlow(null);
      } catch { /* ignore */ }
    }

    if (savedFlows.length === 0) {
      return (
        <div className="flex flex-col items-center justify-center flex-1 py-16 gap-3 px-4 text-center">
          <div className="w-10 h-10 rounded-full flex items-center justify-center" style={{ background: 'rgba(168,85,247,0.08)' }}>
            <BookOpen size={18} style={{ color: 'rgba(168,85,247,0.4)' }} />
          </div>
          <p className="text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>
            No saved flows yet.<br />Record one on the Flow tab.
          </p>
        </div>
      );
    }

    return (
      <div className="flex flex-col flex-1 min-h-0">
        <div className="flex-1 overflow-y-auto py-2 px-2 space-y-1 min-h-0">
          {savedFlows.map(flow => {
            const isOpen = expandedFlow === flow.id;
            return (
              <div key={flow.id} className="rounded-xl overflow-hidden" style={{ border: '1px solid rgba(168,85,247,0.15)', background: 'rgba(168,85,247,0.04)' }}>

                {/* Flow header row */}
                <div
                  className="group flex items-center gap-2.5 px-3 py-2.5 cursor-pointer"
                  style={{ background: isOpen ? 'rgba(168,85,247,0.1)' : 'transparent' }}
                  onClick={() => setExpandedFlow(isOpen ? null : flow.id)}
                >
                  <ChevronRight
                    size={13}
                    className="shrink-0 transition-transform"
                    style={{ color: '#a855f7', transform: isOpen ? 'rotate(90deg)' : 'rotate(0deg)' }}
                  />
                  <FileJson size={12} className="shrink-0" style={{ color: '#a855f7' }} />
                  <span className="flex-1 text-xs font-semibold truncate" style={{ color: 'rgba(255,255,255,0.85)' }}>
                    {flow.name}
                  </span>
                  <span
                    className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded-full"
                    style={{ background: 'rgba(168,85,247,0.15)', color: '#a855f7' }}
                  >
                    {flow.steps.length} steps
                  </span>
                  <button
                    onClick={e => { e.stopPropagation(); deleteFlow(flow.id, flow.name); }}
                    className="opacity-0 group-hover:opacity-60 hover:!opacity-100 transition-all p-0.5 shrink-0"
                    style={{ color: 'rgba(239,68,68,0.7)' }} title="Delete flow"
                  >
                    <Trash2 size={11} />
                  </button>
                </div>

                {/* Expanded steps */}
                <AnimatePresence>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.15 }}
                      className="overflow-hidden"
                    >
                      <div className="px-3 pb-3 space-y-1" style={{ borderTop: '1px solid rgba(168,85,247,0.1)' }}>
                        {/* Saved time */}
                        {flow.savedAt && (
                          <div className="flex items-center gap-1 pt-2 pb-1">
                            <Clock size={9} style={{ color: 'rgba(255,255,255,0.2)' }} />
                            <span className="text-[9px]" style={{ color: 'rgba(255,255,255,0.2)' }}>
                              Saved {new Date(flow.savedAt).toLocaleString()}
                            </span>
                          </div>
                        )}
                        {flow.steps.map((step, i) => (
                          <div
                            key={step.id}
                            className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg"
                            style={{ background: 'rgba(255,255,255,0.03)' }}
                          >
                            <span className="text-[9px] font-mono w-4 shrink-0 text-right" style={{ color: 'rgba(255,255,255,0.2)' }}>
                              {i + 1}
                            </span>
                            <span className="text-xs shrink-0">{stepIcon(step.type)}</span>
                            <span className="flex-1 text-[11px] truncate" style={{ color: 'rgba(255,255,255,0.65)' }}>
                              {step.label}
                            </span>
                          </div>
                        ))}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>

        {/* Footer count */}
        <div className="shrink-0 px-4 py-2.5 text-[10px] font-mono" style={{ borderTop: '1px solid rgba(255,255,255,0.06)', color: 'rgba(255,255,255,0.25)' }}>
          {savedFlows.length} saved flow{savedFlows.length !== 1 ? 's' : ''} · {savedFlows.reduce((a, f) => a + f.steps.length, 0)} total steps
        </div>
      </div>
    );
  };

  // ── Render ────────────────────────────────────────────────────────────────

  return (
    <div
      className="flex flex-col h-screen select-none overflow-hidden"
      style={{ background: '#0d0d1a', color: 'rgba(255,255,255,0.85)' }}
    >
      {/* ════════════════════════════════════════════════════════
          TOP BAR
      ════════════════════════════════════════════════════════ */}
      <div
        className="shrink-0 flex items-center gap-3 px-4 py-2.5"
        style={{ borderBottom: '1px solid rgba(255,255,255,0.07)', background: 'rgba(255,255,255,0.02)' }}
      >
        {/* Left: brand */}
        <div className="flex items-center gap-2 min-w-0">
          <Monitor size={15} style={{ color: '#ffd700' }} className="shrink-0" />
          <span className="text-sm font-bold text-white whitespace-nowrap">Mapper</span>

          {/* Connection badge */}
          <div
            className="flex items-center gap-1 text-[9px] font-bold px-2 py-0.5 rounded-full shrink-0"
            style={adbConnected
              ? { background: 'rgba(34,197,94,0.12)', color: '#4ade80' }
              : { background: 'rgba(239,68,68,0.12)', color: '#f87171' }
            }
          >
            {adbConnected ? <Wifi size={8} /> : <WifiOff size={8} />}
            <span>{adbConnected ? 'Connected' : 'No Device'}</span>
          </div>

          {isLoading && (
            <div
              className="flex items-center gap-1 text-[9px] font-bold px-2 py-0.5 rounded-full shrink-0"
              style={{ background: 'rgba(59,130,246,0.12)', color: '#60a5fa' }}
            >
              <Loader2 size={8} className="animate-spin" />
              <span>Loading…</span>
            </div>
          )}

          {scenarioCount > 0 && (
            <div
              className="flex items-center gap-1 text-[9px] font-bold px-2 py-0.5 rounded-full shrink-0"
              style={{ background: 'rgba(168,85,247,0.12)', color: '#a855f7' }}
            >
              <span>{scenarioCount} scenario{scenarioCount !== 1 ? 's' : ''}</span>
            </div>
          )}
        </div>

        <div className="flex-1" />

        {/* Navigate | Add mode toggle */}
        <div
          className="flex items-center rounded-lg p-0.5 shrink-0"
          style={{ background: 'rgba(255,255,255,0.05)' }}
        >
          {(['navigate', 'add'] as const).map(m => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold transition-all"
              style={mode === m
                ? { background: '#ffd700', color: '#0d0d1a' }
                : { color: 'rgba(255,255,255,0.35)' }
              }
            >
              {m === 'navigate'
                ? <><MousePointer size={9} /> Navigate</>
                : <><PlusCircle size={9} /> Add</>
              }
            </button>
          ))}
        </div>

        {/* Scroll + Refresh */}
        <div className="flex items-center gap-1 shrink-0">
          <button
            onClick={() => scrollDevice('up')}
            title="Scroll up"
            className="p-1.5 rounded-lg transition-all"
            style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.4)' }}
            onMouseEnter={e => (e.currentTarget.style.color = 'white')}
            onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.4)')}
          >
            <ChevronUp size={13} />
          </button>
          <button
            onClick={() => scrollDevice('down')}
            title="Scroll down"
            className="p-1.5 rounded-lg transition-all"
            style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.4)' }}
            onMouseEnter={e => (e.currentTarget.style.color = 'white')}
            onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.4)')}
          >
            <ChevronDown size={13} />
          </button>
          <button
            onClick={captureScreen}
            disabled={isCapturing}
            title="Refresh"
            className="p-1.5 rounded-lg transition-all disabled:opacity-30"
            style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.4)' }}
            onMouseEnter={e => (e.currentTarget.style.color = 'white')}
            onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.4)')}
          >
            <RefreshCw size={13} className={isCapturing ? 'animate-spin' : ''} />
          </button>
        </div>

        {/* Record / Stop button */}
        <motion.button
          whileHover={{ scale: 1.03 }}
          whileTap={{ scale: 0.97 }}
          onClick={() => {
            if (isRecording) {
              // Stop — keep steps, stay on Flow tab
              setIsRecording(false);
              setActiveTab('flow');
            } else {
              // Start recording — switch to Flow tab
              setIsRecording(true);
              setActiveTab('flow');
            }
          }}
          title={isRecording ? 'Stop recording' : 'Start flow recording'}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-bold transition-all shrink-0"
          style={isRecording
            ? { background: 'rgba(239,68,68,0.15)', color: '#f87171', border: '1px solid rgba(239,68,68,0.25)' }
            : { background: 'rgba(255,255,255,0.07)', color: 'rgba(255,255,255,0.5)', border: '1px solid rgba(255,255,255,0.08)' }
          }
        >
          <Circle
            size={8}
            style={isRecording ? { fill: '#ef4444', color: '#ef4444' } : {}}
            className={isRecording ? 'animate-pulse' : ''}
          />
          {isRecording ? 'Stop' : 'Record'}
        </motion.button>

        {/* Close */}
        {onClose && (
          <button
            onClick={onClose}
            title="Close"
            className="p-1.5 rounded-lg transition-all shrink-0"
            style={{ background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.35)' }}
            onMouseEnter={e => {
              (e.currentTarget as HTMLElement).style.background = 'rgba(239,68,68,0.15)';
              (e.currentTarget as HTMLElement).style.color = '#f87171';
            }}
            onMouseLeave={e => {
              (e.currentTarget as HTMLElement).style.background = 'rgba(255,255,255,0.05)';
              (e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.35)';
            }}
          >
            <X size={13} />
          </button>
        )}
      </div>

      {/* ════════════════════════════════════════════════════════
          MAIN AREA  (screen left + right panel)
      ════════════════════════════════════════════════════════ */}
      <div className="flex flex-1 overflow-hidden">

        {/* ── Left: live device screen ─────────────────────────── */}
        <div
          className="flex-1 flex items-center justify-center p-3 relative overflow-hidden"
          style={{ background: 'rgba(0,0,0,0.35)' }}
        >
          {screenshot ? (
            <div
              className={`relative inline-block ${mode === 'navigate' ? 'cursor-pointer' : 'cursor-crosshair'}`}
              style={{ maxHeight: 'calc(100vh - 130px)' }}
              onClick={handleScreenClick}
            >
              <img
                ref={imgRef}
                src={screenshot}
                alt="Device screen"
                draggable={false}
                className="block object-contain"
                style={{ maxHeight: 'calc(100vh - 130px)', maxWidth: '100%' }}
              />

              {!isRecording && <div className="absolute inset-0">{renderOverlays()}</div>}

              {clickIndicator && (
                <div
                  className="absolute pointer-events-none"
                  style={{ left: clickIndicator.x - 14, top: clickIndicator.y - 14 }}
                >
                  <div
                    className={`w-7 h-7 rounded-full border-2 animate-ping ${
                      mode === 'navigate' ? 'border-blue-400' : 'border-yellow-400'
                    }`}
                  />
                </div>
              )}

              {(isTapping || isIdentifying) && (
                <div className="absolute inset-0 bg-black/40 flex items-center justify-center rounded">
                  <div
                    className="flex items-center gap-2 px-4 py-2 rounded-xl"
                    style={{ background: 'rgba(13,13,26,0.9)', border: '1px solid rgba(255,255,255,0.08)' }}
                  >
                    <Loader2 size={13} className="animate-spin" style={{ color: '#ffd700' }} />
                    <span className="text-xs" style={{ color: 'rgba(255,255,255,0.6)' }}>
                      {isTapping ? 'Detecting screen…' : 'Adding element…'}
                    </span>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center gap-3" style={{ color: 'rgba(255,255,255,0.2)' }}>
              <Monitor size={42} />
              <div className="text-sm">{isCapturing ? 'Connecting…' : 'No device connected'}</div>
              <div className="text-[10px]" style={{ color: 'rgba(255,255,255,0.1)' }}>
                Ensure adb is connected and device is authorised
              </div>
              <button
                onClick={captureScreen}
                className="mt-2 px-4 py-2 rounded-lg text-xs transition-all"
                style={{
                  background: 'rgba(255,255,255,0.05)',
                  color: 'rgba(255,255,255,0.5)',
                  border: '1px solid rgba(255,255,255,0.08)',
                }}
              >
                Retry
              </button>
            </div>
          )}
        </div>

        {/* ── Right panel ──────────────────────────────────────── */}
        <div
          className="flex flex-col overflow-hidden"
          style={{ width: 340, minWidth: 300, background: '#111827', borderLeft: '1px solid rgba(255,255,255,0.06)' }}
        >
          {/* Tab bar */}
          <div
            className="shrink-0 flex items-center"
            style={{ borderBottom: '1px solid rgba(255,255,255,0.07)' }}
          >
            {/* Elements tab */}
            <button
              onClick={() => setActiveTab('elements')}
              className="flex items-center gap-1.5 px-3 py-2.5 text-[11px] font-semibold transition-all"
              style={activeTab === 'elements'
                ? { color: '#ffd700', borderBottom: '2px solid #ffd700' }
                : { color: 'rgba(255,255,255,0.35)', borderBottom: '2px solid transparent' }
              }
            >
              <div className="w-1.5 h-1.5 rounded-full" style={{ background: elements.length > 0 ? '#ffd700' : 'rgba(255,255,255,0.2)' }} />
              Elements
              {elements.length > 0 && (
                <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full" style={{ background: 'rgba(255,215,0,0.12)', color: '#ffd700' }}>
                  {elements.length}
                </span>
              )}
            </button>

            {/* Record tab */}
            <button
              onClick={() => setActiveTab('flow')}
              className="flex items-center gap-1.5 px-3 py-2.5 text-[11px] font-semibold transition-all"
              style={activeTab === 'flow'
                ? { color: '#ffd700', borderBottom: '2px solid #ffd700' }
                : { color: 'rgba(255,255,255,0.35)', borderBottom: '2px solid transparent' }
              }
            >
              <ListOrdered size={11} />
              Record
              {isRecording && <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse inline-block" />}
            </button>

            {/* Flows library tab */}
            <button
              onClick={() => setActiveTab('flows')}
              className="flex items-center gap-1.5 px-3 py-2.5 text-[11px] font-semibold transition-all"
              style={activeTab === 'flows'
                ? { color: '#a855f7', borderBottom: '2px solid #a855f7' }
                : { color: 'rgba(255,255,255,0.35)', borderBottom: '2px solid transparent' }
              }
            >
              <BookOpen size={11} />
              Flows
              {savedFlows.length > 0 && (
                <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full" style={{ background: 'rgba(168,85,247,0.15)', color: '#a855f7' }}>
                  {savedFlows.length}
                </span>
              )}
            </button>
          </div>

          {/* Tab content */}
          <div className="flex-1 overflow-hidden flex flex-col min-h-0">
            {activeTab === 'elements' ? <ElementsTab /> : activeTab === 'flow' ? <FlowTab /> : <FlowsTab />}
          </div>
        </div>
      </div>

      {/* ════════════════════════════════════════════════════════
          PAUSE BANNER  — full width, bottom
      ════════════════════════════════════════════════════════ */}
      <AnimatePresence>
        {(pausedScreen || mapperDone) && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="shrink-0 overflow-hidden"
          >
            {mapperDone ? (
              <div
                className="px-5 py-3 flex items-center gap-3"
                style={{ background: 'rgba(34,197,94,0.15)', borderTop: '1px solid rgba(34,197,94,0.2)' }}
              >
                <Check size={14} style={{ color: '#4ade80' }} />
                <span className="text-sm font-bold" style={{ color: '#4ade80' }}>
                  Mapping complete!
                </span>
              </div>
            ) : (
              <div
                className="px-5 py-3 flex items-center gap-4"
                style={{
                  background: 'rgba(251,191,36,0.07)',
                  borderTop: '1px solid rgba(251,191,36,0.18)',
                }}
              >
                {/* Page name label + input */}
                <div className="flex-1 flex items-center gap-3 min-w-0">
                  <div
                    className="text-[9px] font-bold uppercase tracking-widest whitespace-nowrap shrink-0"
                    style={{ color: 'rgba(251,191,36,0.7)' }}
                  >
                    Page mapped
                  </div>
                  <input
                    value={pageName}
                    onChange={e => setPageName(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && handleContinue()}
                    placeholder="Name this page…"
                    className="flex-1 text-sm font-semibold text-white px-3 py-1.5 rounded-lg outline-none min-w-0 transition-all"
                    style={{
                      background: 'rgba(0,0,0,0.3)',
                      border: '1px solid rgba(251,191,36,0.2)',
                    }}
                    onFocus={e => (e.currentTarget.style.borderColor = 'rgba(251,191,36,0.5)')}
                    onBlur={e => (e.currentTarget.style.borderColor = 'rgba(251,191,36,0.2)')}
                  />
                </div>

                {/* Actions */}
                <div className="flex items-center gap-2 shrink-0">
                  <motion.button
                    whileHover={{ scale: 1.03 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={() => saveElements(pageName || 'Unnamed')}
                    className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold transition-all"
                    style={{
                      background: 'rgba(255,255,255,0.06)',
                      color: 'rgba(255,255,255,0.65)',
                      border: '1px solid rgba(255,255,255,0.08)',
                    }}
                  >
                    <Save size={11} />
                    Save only
                  </motion.button>
                  <motion.button
                    whileHover={{ scale: 1.03 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={handleContinue}
                    className="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-bold transition-all"
                    style={{ background: '#ffd700', color: '#0d0d1a' }}
                  >
                    <Play size={12} fill="currentColor" />
                    Save &amp; Continue
                  </motion.button>
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
