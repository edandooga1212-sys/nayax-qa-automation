const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  mapper: {
    // Window + ADB
    openWindow:  ()                              => ipcRenderer.invoke('mapper:open-window'),
    screencap:   ()                              => ipcRenderer.invoke('mapper:screencap'),
    getElements: ()                              => ipcRenderer.invoke('mapper:get-elements'),
    tap:         (x, y)                          => ipcRenderer.invoke('mapper:tap', x, y),
    swipe:       (x1, y1, x2, y2, duration)      => ipcRenderer.invoke('mapper:swipe', x1, y1, x2, y2, duration),

    // Python mapper process
    runPython:   ()                              => ipcRenderer.invoke('mapper:run-python'),
    continue:    ()                              => ipcRenderer.invoke('mapper:continue'),
    stop:        ()                              => ipcRenderer.invoke('mapper:stop'),

    // Events pushed from main → renderer
    getState:      ()              => ipcRenderer.invoke('mapper:get-state'),
    getApiKey:     ()              => ipcRenderer.invoke('mapper:get-api-key'),
    navigateTap:   (x, y)         => ipcRenderer.invoke('mapper:navigate-tap', x, y),
    saveElements:  (name, elems)  => ipcRenderer.invoke('mapper:save-elements', name, elems),
    saveScenario:  (name, elems)  => ipcRenderer.invoke('mapper:save-scenario', name, elems),
    saveFlow:      (name, steps)  => ipcRenderer.invoke('mapper:save-flow', name, steps),
    getFlows:      ()             => ipcRenderer.invoke('mapper:get-flows'),
    deleteFlow:    (id)           => ipcRenderer.invoke('mapper:delete-flow', id),
    pressKey:      (key)          => ipcRenderer.invoke('mapper:press-key', key),
    startTapListener: ()      => ipcRenderer.invoke('mapper:start-tap-listener'),
    stopTapListener:  ()      => ipcRenderer.invoke('mapper:stop-tap-listener'),
    onLog:         (cb)  => { ipcRenderer.on('mapper:log',          (_e, line)   => cb(line));   },
    onPaused:      (cb)  => { ipcRenderer.on('mapper:paused',       (_e, screen) => cb(screen)); },
    onDone:        (cb)  => { ipcRenderer.on('mapper:done',         (_e, code)   => cb(code));   },
    onElement:     (cb)  => { ipcRenderer.on('mapper:element',      (_e, elem)   => cb(elem));   },
    onPhysicalTap: (cb)  => { ipcRenderer.on('mapper:physical-tap', (_e, pos)    => cb(pos));    },
    offAll:        ()    => {
      ipcRenderer.removeAllListeners('mapper:log');
      ipcRenderer.removeAllListeners('mapper:paused');
      ipcRenderer.removeAllListeners('mapper:done');
      ipcRenderer.removeAllListeners('mapper:element');
      ipcRenderer.removeAllListeners('mapper:physical-tap');
    },
  },

  generator: {
    listTests:      ()           => ipcRenderer.invoke('generator:list-tests'),
    readPdf:        (filePath)   => ipcRenderer.invoke('generator:read-pdf', filePath),
    listIterations: (flowId)   => ipcRenderer.invoke('generator:list-iterations', flowId),
    readFile:       (filePath) => ipcRenderer.invoke('generator:read-file', filePath),
    deleteFile:     (filePath) => ipcRenderer.invoke('generator:delete-file', filePath),
    openDialog:     ()         => ipcRenderer.invoke('generator:open-dialog'),
    run:            (flowIds)  => ipcRenderer.invoke('generator:run', flowIds),
    stop:           ()         => ipcRenderer.invoke('generator:stop'),
    getApiKey:      ()         => ipcRenderer.invoke('generator:get-api-key'),
    saveApiKey:     (key)      => ipcRenderer.invoke('generator:save-api-key', key),
    readDocx:       (filePath) => ipcRenderer.invoke('generator:read-docx', filePath),
    getJiraConfig:  ()         => ipcRenderer.invoke('generator:get-jira-config'),
    saveJiraConfig: (cfg)      => ipcRenderer.invoke('generator:save-jira-config', cfg),
    onLog:  (cb) => { ipcRenderer.on('generator:log',  (_e, line) => cb(line));  },
    onDone: (cb) => { ipcRenderer.on('generator:done', (_e, code) => cb(code)); },
    offAll: ()   => {
      ipcRenderer.removeAllListeners('generator:log');
      ipcRenderer.removeAllListeners('generator:done');
    },
  },
});
