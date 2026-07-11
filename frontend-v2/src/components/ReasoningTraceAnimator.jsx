/**
 * REASONING TRACE ANIMATOR
 *
 * Plays back CoreState.reasoningTrace sequentially, triggering:
 * - Node birth animations (0→1 opacity, 0.8→1.0 scale)
 * - Edge drawing animations (line grows from source to target)
 * - Node lifecycle state transitions
 * - Physics-based node repositioning
 */

import React, { useEffect, useRef, useState } from 'react';

/**
 * Node lifecycle states
 */
const NODE_STATES = {
  HIDDEN: 'hidden',      // Opacity 0, not rendered
  BIRTH: 'birth',        // 0→1 opacity, 0.8→1.0 scale (0-300ms)
  AWARENESS: 'awareness', // Stable opacity 1, breathing
  REFLECTION: 'reflection', // Interactive, accepting clicks
  FADING: 'fading',      // 1→0 opacity when rejected
};

/**
 * Edge type → visual style mapping
 */
const EDGE_STYLES = {
  localizes: {
    color: { r: 0.3, g: 0.7, b: 1.0 },    // Light blue
    width: 0.5,
    opacity: 0.6,
    dashed: false,
  },
  characterizes: {
    color: { r: 1.0, g: 1.0, b: 0.3 },    // Yellow
    width: 1.0,
    opacity: 0.7,
    dashed: false,
  },
  supports: {
    color: { r: 1.0, g: 0.5, b: 0.0 },    // Orange (varies with strength)
    width: 1.0,                            // Scales with strength
    opacity: 0.7,
    dashed: false,
  },
  refutes: {
    color: { r: 1.0, g: 0.2, b: 0.2 },    // Red-gray fading
    width: 0.8,
    opacity: 0.4,
    dashed: true,
  },
  leads_to_question: {
    color: { r: 0.0, g: 1.0, b: 1.0 },    // Cyan
    width: 1.0,
    opacity: 0.8,
    dashed: false,
  },
};

/**
 * Entity type → shell color mapping
 */
const SHELL_COLORS = {
  location: { r: 0.2, g: 0.6, b: 1.0 },    // Blue
  finding: { r: 0.2, g: 0.9, b: 0.4 },     // Green
  syndrome: { r: 1.0, g: 1.0, b: 0.2 },    // Yellow
  diagnosis: { r: 1.0, g: 0.3, b: 0.3 },   // Red
  question: { r: 0.0, g: 1.0, b: 1.0 },    // Cyan
};

export function ReasoningTraceAnimator() {
  const animationStateRef = useRef({
    coreState: null,
    isPlaying: false,
    currentTraceIndex: 0,
    currentTime: 0,      // Elapsed time in seconds
    nodeStates: {},      // entityId → NODE_STATES
    nodeOpacity: {},     // entityId → 0.0-1.0
    nodeScale: {},       // entityId → 0.8-1.0
    nodeBirthTime: {},   // entityId → time when node started birth animation
    visibleEdges: new Set(),  // Set of edge IDs currently drawn
    edgeProgress: {},    // edgeId → 0.0-1.0 (animation progress)
  });

  const [sphereOnlyMode, setSphereOnlyMode] = useState(false);
  const [logs, setLogs] = useState([]);
  const startTimeRef = useRef(0);

  const addLog = (msg, type = 'event') => {
    setLogs(prev => [...prev.slice(-20), { msg, type, time: new Date().toLocaleTimeString() }]);
  };

  /**
   * Start animation from CoreState
   */
  const startTraceAnimation = (coreState) => {
    if (!coreState || !coreState.reasoningTrace) return;

    const state = animationStateRef.current;
    state.coreState = coreState;
    state.isPlaying = true;
    state.currentTraceIndex = 0;
    state.currentTime = 0;
    state.nodeStates = {};
    state.nodeOpacity = {};
    state.nodeScale = {};
    state.nodeBirthTime = {};
    state.visibleEdges.clear();
    state.edgeProgress = {};

    // Initialize all node states to HIDDEN
    for (const entityId of coreState.activeEntityIds) {
      state.nodeStates[entityId] = NODE_STATES.HIDDEN;
      state.nodeOpacity[entityId] = 0;
      state.nodeScale[entityId] = 0.8;
      state.nodeBirthTime[entityId] = 0;
    }

    startTimeRef.current = Date.now();
    addLog(`🎬 Start animation: ${coreState.reasoningTrace.length} events`, 'start');
  };

  /**
   * Listen for CoreState from backend
   */
  useEffect(() => {
    const handleCoreStateReceived = (e) => {
      const { coreState } = e.detail;
      startTraceAnimation(coreState);
    };

    window.addEventListener('coreStateReceived', handleCoreStateReceived);
    return () => window.removeEventListener('coreStateReceived', handleCoreStateReceived);
  }, []);

  /**
   * Main animation loop
   * Called via animationTick from CognitiveCore's useFrame
   */
  useEffect(() => {
    const handleAnimationFrame = () => {
      const state = animationStateRef.current;
      if (!state.isPlaying || !state.coreState) return;

      // Update time from frame dispatch
      const elapsedMs = Date.now() - startTimeRef.current;
      state.currentTime = elapsedMs / 1000; // Convert to seconds

      const trace = state.coreState.reasoningTrace;
      if (state.currentTraceIndex >= trace.length) {
        state.isPlaying = false;
        return;
      }

      // Process all events that should have fired by now
      while (state.currentTraceIndex < trace.length) {
        const event = trace[state.currentTraceIndex];
        const eventDelay = (state.currentTraceIndex * 300) / 1000; // Convert to seconds

        if (state.currentTime >= eventDelay) {
          processTraceEvent(event, state);
          state.currentTraceIndex++;
        } else {
          break; // Wait for next frame
        }
      }

      // Update node lifecycle animations
      updateNodeLifecycles(state);

      // Update edge drawing animations
      updateEdgeAnimations(state);

      // Broadcast visual state for CognitiveCore to render
      window.dispatchEvent(new CustomEvent('traceAnimationUpdate', {
        detail: {
          nodeStates: { ...state.nodeStates },
          nodeOpacity: { ...state.nodeOpacity },
          nodeScale: { ...state.nodeScale },
          nodeColors: computeNodeColors(state),
          visibleEdges: Array.from(state.visibleEdges),
          edgeStyles: computeEdgeStyles(state),
        },
      }));
    };

    window.addEventListener('animationTick', handleAnimationFrame);
    return () => window.removeEventListener('animationTick', handleAnimationFrame);
  }, []);

  /**
   * Process a single trace event
   */
  const processTraceEvent = (event, state) => {
    addLog(`[${event.seq}] ${event.event.toUpperCase()} → ${event.entityId}`, 'trace');

    const { entityId } = event;

    // Trigger node birth
    state.nodeStates[entityId] = NODE_STATES.BIRTH;
    state.nodeOpacity[entityId] = 0;
    state.nodeScale[entityId] = 0.8;
    state.nodeBirthTime[entityId] = state.currentTime; // Mark when birth started

    // Find edges related to this entity and queue them for animation
    if (state.coreState.activeEdges) {
      for (const edge of state.coreState.activeEdges) {
        // Only animate edges where the target entity just appeared
        if (edge.target === entityId) {
          state.visibleEdges.add(edge.id);
          state.edgeProgress[edge.id] = 0;
          addLog(`  ├→ Edge: ${edge.source} --[${edge.edgeType}]--> ${edge.target}`, 'edge');
        }
      }
    }
  };

  /**
   * Update node lifecycle animations
   */
  const updateNodeLifecycles = (state) => {
    const birthDuration = 0.3; // 300ms

    for (const [entityId, lifecycle] of Object.entries(state.nodeStates)) {
      if (lifecycle === NODE_STATES.BIRTH) {
        const birthStartTime = state.nodeBirthTime[entityId] || state.currentTime;
        const timeSinceBirth = state.currentTime - birthStartTime;
        const birthProgress = Math.min(timeSinceBirth / birthDuration, 1.0);

        // Animate birth: 0→1 opacity, 0.8→1.0 scale
        state.nodeOpacity[entityId] = birthProgress;
        state.nodeScale[entityId] = 0.8 + birthProgress * 0.2;

        if (birthProgress >= 1.0) {
          state.nodeStates[entityId] = NODE_STATES.AWARENESS;
        }
      } else if (lifecycle === NODE_STATES.AWARENESS) {
        state.nodeOpacity[entityId] = 1.0;
        state.nodeScale[entityId] = 1.0;
      }
    }
  };

  /**
   * Update edge drawing animations
   */
  const updateEdgeAnimations = (state) => {
    for (const edgeId of state.visibleEdges) {
      if (!state.edgeProgress[edgeId]) continue;

      state.edgeProgress[edgeId] = Math.min(state.edgeProgress[edgeId] + 0.03, 1.0);
    }
  };

  /**
   * Compute node colors from entity type
   */
  const computeNodeColors = (state) => {
    const colors = {};

    if (!state.coreState) return colors;

    const { UNIVERSAL_ENTITY_REGISTRY } = window;
    if (!UNIVERSAL_ENTITY_REGISTRY) return colors;

    for (const entityId of state.coreState.activeEntityIds) {
      const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
      if (!entity) continue;

      const shellType = entity.shell;
      const color = SHELL_COLORS[shellType] || { r: 1, g: 1, b: 1 };
      colors[entityId] = color;
    }

    return colors;
  };

  /**
   * Compute edge visual styles
   */
  const computeEdgeStyles = (state) => {
    const styles = {};

    if (!state.coreState || !state.coreState.activeEdges) return styles;

    for (const edge of state.coreState.activeEdges) {
      if (!state.visibleEdges.has(edge.id)) continue;

      const baseStyle = EDGE_STYLES[edge.edgeType] || EDGE_STYLES.supports;
      const progress = state.edgeProgress[edge.id] || 0;

      // Scale width and opacity with strength
      const strengthFactor = edge.strength || 0.75;
      const width = baseStyle.width * (0.5 + 1.5 * strengthFactor);
      const opacity = baseStyle.opacity * progress;

      styles[edge.id] = {
        color: baseStyle.color,
        width,
        opacity,
        dashed: baseStyle.dashed,
        progress, // For line-drawing animation
      };
    }

    return styles;
  };

  /**
   * Toggle sphere-only mode (hide UI panels)
   */
  const toggleSphereOnlyMode = () => {
    setSphereOnlyMode(!sphereOnlyMode);
  };

  return (
    <div>
      {/* Animation Trace Log Panel - Hidden by default */}
      <div
        style={{
          position: 'fixed',
          bottom: 20,
          right: 20,
          zIndex: 999,
          width: '400px',
          maxHeight: '400px',
          background: 'rgba(0, 0, 0, 0.95)',
          border: '2px solid #00ff00',
          borderRadius: '4px',
          padding: '12px',
          fontFamily: 'monospace',
          fontSize: '11px',
          color: '#00ff00',
          overflow: 'hidden',
          display: 'none',
          flexDirection: 'column',
        }}
      >
        <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#0f0' }}>
          🎬 Trace Animation Log
        </div>
        <div
          style={{
            flex: 1,
            overflowY: 'auto',
            lineHeight: '1.4',
            fontSize: '10px',
          }}
        >
          {logs.map((log, i) => (
            <div key={i} style={{ color: log.type === 'trace' ? '#0ff' : log.type === 'edge' ? '#ff0' : log.type === 'start' ? '#0f0' : '#0f0' }}>
              {log.time} {log.msg}
            </div>
          ))}
        </div>
      </div>

      <button
        onClick={toggleSphereOnlyMode}
        style={{
          display: 'none',
          position: 'fixed',
          bottom: 20,
          left: 20,
          zIndex: 1000,
          padding: '10px 20px',
          background: sphereOnlyMode ? '#00ff00' : '#fff',
          color: sphereOnlyMode ? '#000' : '#000',
          border: '2px solid #000',
          cursor: 'pointer',
          fontWeight: 'bold',
        }}
      >
        {sphereOnlyMode ? 'Sphere Only ON' : 'Show Panels'}
      </button>

      {/* Hide panels in sphere-only mode */}
      {sphereOnlyMode && (
        <style>{`
          [data-testid="leftPanel"],
          [data-testid="rightPanel"],
          [data-testid="header"],
          [data-testid="footer"] {
            display: none !important;
          }
        `}</style>
      )}
    </div>
  );
}
