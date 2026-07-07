import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

/**
 * NODE LABELS OVERLAY — Red Node Labeling
 *
 * ABSOLUTE RULE: LABELS ONLY FOR RED ACTIVE NODES
 *
 * ONE LABEL = ONE RED NODE
 *
 * A label is rendered if and only if:
 * 1. entityId is in activeRedNodes (computed by CognitiveCore as activation >= 0.75)
 * 2. Node has a rendered position
 * 3. Camera can project node to screen
 *
 * No other conditions.
 * No threshold variations.
 * No soft inclusion rules.
 *
 * Label count MUST equal red node count at all times.
 */

const RED_NODE_THRESHOLD = 0.75; // MUST match CognitiveCore line 608

// Lifecycle animation: fade in on creation, fade out on deletion
const FADE_IN_MS = 300; // 300ms to appear
const FADE_OUT_MS = 300; // 300ms to disappear

const getLifecycleOpacity = (labelState, isStillRed, _tick) => {
  // _tick param forces re-compute when animationTick changes (for smooth opacity animation)
  const now = Date.now();
  const ageMs = now - labelState.createdAt;

  if (isStillRed) {
    // Card still active: fade in if young, then full opacity
    if (ageMs < FADE_IN_MS) {
      return ageMs / FADE_IN_MS; // 0 → 1 over 300ms
    }
    return 1.0;
  } else {
    // Card being removed: fade out
    return Math.max(0, 1.0 - (ageMs / FADE_OUT_MS));
  }
};

const STAGGER_DELAY = 400;
const IDEAL_OFFSET_DISTANCE = 10; // pixels from node
const MAX_OFFSET_DISTANCE = 15;
const MAX_VALID_DISTANCE = 20; // Validation threshold
const COLLISION_MIN_DISTANCE = 25;
const LERP_SMOOTHING = 0.15;

const TYPE_COLORS = {
  finding: '#06d4ff',
  characteristic: '#9d4edd',
  distribution: '#3b82f6',
  location: '#ec4899',
  syndrome: '#6366f1',
  diagnosis: '#8b5cf6',
  guardian: '#f59e0b',
  discriminator: '#ef4444',
  question: '#06d4ff',
};

export default function NodeLabelsOverlay() {
  const [labelStates, setLabelStates] = useState({});
  const [validationErrors, setValidationErrors] = useState([]);
  const [animationTick, setAnimationTick] = useState(0); // Force re-render for animations
  const canvasRef = useRef(null);
  const stateRef = useRef({
    camera: null,
    renderer: null,
    nodePositions: {}, // World positions of nodes (with group transform applied)
    currentActivation: {},
    groupMatrix: null,
    activeRedNodes: new Set(), // Nodes that are truly active (red) in visualization
  });

  // Track debug validation data and smooth positions
  const debugRef = useRef({
    lastValidation: {},
    smoothPositions: {}, // Store smoothPos here, NOT in labelState
  });

  // Memoize red nodes to prevent flicker
  const prevRedNodesRef = useRef(new Set());

  // GOLDEN RULE: Create labels ONLY for red nodes in activeRedNodes
  const processLabelLifecycle = (nodePositions, currentActivation, activeRedNodes) => {
    if (!nodePositions || !activeRedNodes) return;

    const redNodesList = activeRedNodes instanceof Set ?
      Array.from(activeRedNodes) :
      (Array.isArray(activeRedNodes) ? activeRedNodes : []);

    console.log('[LABELS] processLabelLifecycle:', {
      redNodesCount: redNodesList.length,
      prevSize: prevRedNodesRef.current.size,
      redNodeIds: redNodesList.slice(0, 3),
    });

    // PREVENT FLICKER: Only update if red nodes actually changed
    const redNodesSet = new Set(redNodesList);
    const nodesChanged =
      prevRedNodesRef.current.size !== redNodesSet.size ||
      [...redNodesSet].some(id => !prevRedNodesRef.current.has(id));

    console.log('[LABELS] nodesChanged?', nodesChanged);
    if (!nodesChanged) return; // Don't update if red nodes are the same

    prevRedNodesRef.current = redNodesSet;

    setLabelStates((prev) => {
      const updated = { ...prev };

      // STEP 1: Remove labels for nodes that are NO LONGER red
      for (const entityId in updated) {
        if (!redNodesList.includes(entityId)) {
          delete updated[entityId];
        }
      }

      // STEP 2: Create labels ONLY for red nodes that don't have one yet
      for (const entityId of redNodesList) {
        // Skip if already has a card
        if (updated[entityId]) continue;

        // Verify entity exists in registry
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) continue;

        // Verify node has a position
        const nodePos = nodePositions[entityId];
        if (!nodePos) continue;

        // Create label for this red node with lifecycle tracking
        updated[entityId] = {
          entityId,
          entity,
          createdAt: Date.now(), // Track when card appeared for fade-in animation
          // smoothPos moved to debugRef to prevent mutation-triggered re-renders
        };
      }

      const redCount = redNodesList.length;
      const labelCount = Object.keys(updated).length;

      if (redCount !== labelCount) {
        console.warn('[LABELS] MISMATCH:', {
          redNodes: redCount,
          labels: labelCount,
          missing: redNodesList.filter(id => !updated[id]),
        });
      }

      window.__labelStatesSnapshot = { ...updated, redCount, labelCount };
      return updated;
    });
  };

  // Animation loop: trigger re-render for lifecycle opacity updates
  useEffect(() => {
    let frameId;
    const animate = () => {
      setAnimationTick(t => t + 1);
      frameId = requestAnimationFrame(animate);
    };
    frameId = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frameId);
  }, []);

  // TEST: Listen for ANY diagnosticsUpdate event to verify dispatch
  useEffect(() => {
    const testListener = (e) => {
      console.log('[TEST-LISTENER] diagnosticsUpdate fired with entities:', e.detail.entities);
      window.__testListenerCaught = (window.__testListenerCaught || 0) + 1;
      window.__lastDiagnosticsUpdateDetail = e.detail;
    };

    // Add listener FIRST before anything else
    window.addEventListener('diagnosticsUpdate', testListener, { once: false });

    // Also log that listener is attached
    window.__testListenerAttached = true;
    console.log('[TEST-LISTENER] Listener attached');

    return () => window.removeEventListener('diagnosticsUpdate', testListener);
  }, []);

  useEffect(() => {
    let frameCount = 0;
    const handleStateUpdate = (e) => {
      frameCount++;
      const { camera, renderer, nodePositions, currentActivation, groupMatrix, activeRedNodes } = e.detail;

      // DEBUG: Always log activeRedNodes count if it changes
      window.__lastActiveRedNodesCount = window.__lastActiveRedNodesCount || 0;
      const currentCount = activeRedNodes ? (Array.isArray(activeRedNodes) ? activeRedNodes.length : activeRedNodes.size) : 0;
      if (currentCount !== window.__lastActiveRedNodesCount) {
        console.log('[LABELS] RED NODES CHANGED:', { from: window.__lastActiveRedNodesCount, to: currentCount });
        window.__lastActiveRedNodesCount = currentCount;
      }

      // Log every 30 frames to reduce spam but still see updates
      if (frameCount % 30 === 0) {
        const activationCount = currentActivation ? Object.keys(currentActivation).length : 0;
        const aboveThreshold = currentActivation ? Object.values(currentActivation).filter(a => a >= LABEL_THRESHOLD).length : 0;
        console.log('[LABELS] cognitiveStateUpdate:', {
          frame: frameCount,
          nodePositions: nodePositions ? Object.keys(nodePositions).length : 0,
          activation: activationCount,
          aboveThreshold,
          sample: currentActivation ? Object.entries(currentActivation).slice(0, 2).map(([k, v]) => `${k}=${v.toFixed(3)}`) : [],
        });
      }

      if (renderer) {
        canvasRef.current = renderer.domElement;
      }

      // DEBUG: Log raw activeRedNodes from event
      if (frameCount === 1 || (frameCount % 30 === 0)) {
        console.log('[LABELS] RAW activeRedNodes from event:', {
          type: typeof activeRedNodes,
          isArray: Array.isArray(activeRedNodes),
          isSet: activeRedNodes instanceof Set,
          value: activeRedNodes,
          length: activeRedNodes ? (Array.isArray(activeRedNodes) ? activeRedNodes.length : activeRedNodes.size) : 'null',
        });
      }

      stateRef.current = {
        camera,
        renderer,
        nodePositions,
        currentActivation,
        groupMatrix,
        activeRedNodes: new Set(activeRedNodes || []),
      };

      processLabelLifecycle(nodePositions, currentActivation, new Set(activeRedNodes || []));
    };

    window.addEventListener('cognitiveStateUpdate', handleStateUpdate);
    window.__labelOverlayListenerAdded = true;
    return () => {
      window.removeEventListener('cognitiveStateUpdate', handleStateUpdate);
      window.__labelOverlayListenerAdded = false;
    };
  }, []);


  /**
   * CRITICAL: Calculate label position tethered to specific node
   *
   * Steps:
   * 1. Get node's current world position
   * 2. Project to screen via camera.project()
   * 3. Offset by 10px upward in screen space
   * 4. Apply collision avoidance if needed
   * 5. Validate distance (must be < 20px)
   * 6. Return screen coordinates for absolute positioning
   */
  const calculateLabelPosition = (entityId, nodeWorldPos, labelState, allLabelStates) => {
    const { camera, renderer, groupMatrix } = stateRef.current;

    if (!camera || !renderer || !canvasRef.current) {
      return { x: 0, y: 0, visible: false, nodeScreenX: 0, nodeScreenY: 0 };
    }

    try {
      const canvas = canvasRef.current;
      const rect = canvas.getBoundingClientRect();

      // Step 1: Apply group transformation to get world position
      const worldPos = new THREE.Vector3(nodeWorldPos.x, nodeWorldPos.y, nodeWorldPos.z);
      if (groupMatrix) {
        worldPos.applyMatrix4(groupMatrix);
      }

      // Step 2: Project to camera space
      const projected = worldPos.clone().project(camera);

      // Step 3: Convert to screen pixels within canvas
      const nodeScreenX = (projected.x * 0.5 + 0.5) * rect.width;
      const nodeScreenY = (-projected.y * 0.5 + 0.5) * rect.height;

      // Step 4: Calculate offset direction (upward in screen space = -Y)
      let offsetX = 0;
      let offsetY = -IDEAL_OFFSET_DISTANCE;

      // Step 5: Collision avoidance - adjust offset if too close to other labels
      const allLabels = Object.values(allLabelStates);
      for (const otherLabel of allLabels) {
        if (otherLabel.entityId === entityId) continue;

        const otherWorldPos = stateRef.current.nodePositions[otherLabel.entityId];
        if (!otherWorldPos) continue;

        const otherPos = new THREE.Vector3(otherWorldPos.x, otherWorldPos.y, otherWorldPos.z);
        if (groupMatrix) {
          otherPos.applyMatrix4(groupMatrix);
        }

        const otherProjected = otherPos.clone().project(camera);
        const otherScreenX = (otherProjected.x * 0.5 + 0.5) * rect.width;
        const otherScreenY = (-otherProjected.y * 0.5 + 0.5) * rect.height;

        // Calculate if labels would collide
        const thisLabelX = nodeScreenX + offsetX;
        const thisLabelY = nodeScreenY + offsetY;
        const otherLabelX = otherScreenX + (otherLabel.smoothPos?.x || 0);
        const otherLabelY = otherScreenY + (otherLabel.smoothPos?.y || 0);

        const dx = thisLabelX - otherLabelX;
        const dy = thisLabelY - otherLabelY;
        const dist = Math.sqrt(dx * dx + dy * dy);

        if (dist < COLLISION_MIN_DISTANCE && dist > 0.1) {
          // Apply circular offset around node
          const angle = Math.atan2(dy, dx);
          const avoidanceAngle = angle + Math.PI / 4;

          offsetX = Math.cos(avoidanceAngle) * IDEAL_OFFSET_DISTANCE;
          offsetY = Math.sin(avoidanceAngle) * IDEAL_OFFSET_DISTANCE;

          // Clamp to max distance
          const offsetLen = Math.sqrt(offsetX * offsetX + offsetY * offsetY);
          if (offsetLen > MAX_OFFSET_DISTANCE) {
            offsetX = (offsetX / offsetLen) * MAX_OFFSET_DISTANCE;
            offsetY = (offsetY / offsetLen) * MAX_OFFSET_DISTANCE;
          }
        }
      }

      // Step 6: Apply lerp smoothing (store in ref, don't mutate labelState)
      const currentSmoothPos = debugRef.current.smoothPositions[entityId] || { x: 0, y: 0 };
      const newSmoothPos = {
        x: currentSmoothPos.x + (offsetX - currentSmoothPos.x) * LERP_SMOOTHING,
        y: currentSmoothPos.y + (offsetY - currentSmoothPos.y) * LERP_SMOOTHING,
      };

      // Store in ref, NOT in labelState (prevents mutation triggers)
      debugRef.current.smoothPositions[entityId] = newSmoothPos;

      const finalX = nodeScreenX + newSmoothPos.x;
      const finalY = nodeScreenY + newSmoothPos.y;

      // Step 7: Validation - check distance
      const distFromNode = Math.sqrt(newSmoothPos.x ** 2 + newSmoothPos.y ** 2);

      if (distFromNode > MAX_VALID_DISTANCE) {
        console.error('LABEL DETACHED FROM NODE', {
          entityId,
          nodeScreenX,
          nodeScreenY,
          labelX: finalX,
          labelY: finalY,
          distance: distFromNode,
        });
      }

      // Store for debug visualization
      debugRef.current.lastValidation[entityId] = {
        nodeScreenX,
        nodeScreenY,
        labelScreenX: finalX,
        labelScreenY: finalY,
        distance: distFromNode,
      };

      const visible =
        projected.z < 1 &&
        finalX > -200 &&
        finalX < rect.width + 200 &&
        finalY > -200 &&
        finalY < rect.height + 200;

      // DEBUG: Track why labels might be hidden
      if (!visible) {
        window.__labelVisibilityDebug = {
          entityId,
          projectedZ: projected.z.toFixed(3),
          zCheck: projected.z < 1,
          finalX: Math.round(finalX),
          xCheck: finalX > -200 && finalX < rect.width + 200,
          finalY: Math.round(finalY),
          yCheck: finalY > -200 && finalY < rect.height + 200,
          rectWidth: Math.round(rect.width),
          rectHeight: Math.round(rect.height),
        };
      }

      return {
        x: finalX,
        y: finalY,
        visible,
        debug: visible ? null : window.__labelVisibilityDebug,
        nodeScreenX,
        nodeScreenY,
        distance: distFromNode,
      };
    } catch (e) {
      console.error('Label position calculation failed:', e);
      return { x: 0, y: 0, visible: false, nodeScreenX: 0, nodeScreenY: 0 };
    }
  };

  const validateLabels = () => {
    const { camera, renderer, nodePositions, currentActivation } = stateRef.current;
    const failures = [];

    // Validate each active cognitive card
    for (const entityId in labelStates) {
      const label = labelStates[entityId];
      const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
      const activation = currentActivation[entityId] || 0;

      if (!entity) {
        failures.push(`Label for invalid entity: ${entityId}`);
        continue;
      }

      // Cards should exist only for nodes >= LABEL_THRESHOLD
      if (activation < LABEL_THRESHOLD) {
        failures.push(`Label below threshold: ${entityId} = ${activation.toFixed(2)} < ${LABEL_THRESHOLD}`);
        continue;
      }

      const nodePos = nodePositions[entityId];
      if (nodePos && camera && renderer) {
        const canvas = renderer.domElement;
        const rect = canvas.getBoundingClientRect();
        const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
        const projected = nodeWorldPos.clone().project(camera);
        const nodeScreenX = (projected.x * 0.5 + 0.5) * rect.width;
        const nodeScreenY = (-projected.y * 0.5 + 0.5) * rect.height;

        const labelPos = debugRef.current.lastValidation[entityId];
        if (labelPos) {
          const distance = Math.sqrt(
            Math.pow(labelPos.labelScreenX - nodeScreenX, 2) +
            Math.pow(labelPos.labelScreenY - nodeScreenY, 2)
          );
          if (distance > 15) {
            failures.push(`Label too far from node: ${entityId} distance=${distance.toFixed(1)}px > 15px`);
          }
        }
      }
    }

    if (failures.length === 0) {
      console.log('✅ PROOF MODE: All labels valid');
      return { status: 'PASS', errors: [] };
    } else {
      console.error('❌ PROOF MODE FAILURES:', failures);
      return { status: 'FAIL', errors: failures };
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 100,
      }}
    >
      {/* DEBUG PANEL 1: Red nodes vs labels */}
      <div
        style={{
          position: 'fixed',
          top: '160px',
          left: '12px',
          background: 'rgba(15, 23, 42, 0.95)',
          border: (stateRef.current.activeRedNodes.size === Object.keys(labelStates).length) ?
            '1px solid #22c55e' :
            '1px solid #ef4444',
          borderRadius: '4px',
          padding: '8px',
          fontSize: '9px',
          color: (stateRef.current.activeRedNodes.size === Object.keys(labelStates).length) ?
            '#22c55e' :
            '#ef4444',
          fontFamily: 'monospace',
          maxWidth: '220px',
          pointerEvents: 'none',
          zIndex: 200,
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-all',
        }}
      >
        🔴 RED NODES: {stateRef.current.activeRedNodes.size}
        {'\n'}
        🏷️  LABELS: {Object.keys(labelStates).length}
        {'\n'}
        {stateRef.current.activeRedNodes.size === Object.keys(labelStates).length ?
          '✅ MATCH' :
          '❌ MISMATCH'}
      </div>

      {/* DEBUG PANEL 1.5: Event listener test */}
      <div
        style={{
          position: 'fixed',
          top: '200px',
          left: '12px',
          background: 'rgba(15, 23, 42, 0.95)',
          border: '1px solid #9d4edd',
          borderRadius: '4px',
          padding: '8px',
          fontSize: '8px',
          color: '#9d4edd',
          fontFamily: 'monospace',
          pointerEvents: 'none',
          zIndex: 200,
          whiteSpace: 'pre-wrap',
        }}
      >
        BUTTON CLICKS: {window.__testButtonClicks || 0}
        {'\n'}
        EVENTS CAUGHT: {window.__testListenerCaught || 0}
        {'\n'}
        Match: {(window.__testButtonClicks || 0) === (window.__testListenerCaught || 0) ? '✅' : '❌'}
      </div>

      {/* DEBUG PANEL 2: Cascade visualization */}
      {window.__cascadeDebug && (
        <div
          style={{
            position: 'fixed',
            top: '220px',
            left: '12px',
            background: 'rgba(15, 23, 42, 0.95)',
            border: '1px solid #06d4ff',
            borderRadius: '4px',
            padding: '8px',
            fontSize: '8px',
            color: '#06d4ff',
            fontFamily: 'monospace',
            maxWidth: '280px',
            pointerEvents: 'none',
            zIndex: 200,
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-all',
          }}
        >
          PARSED:
          {'\n'}
          {window.__cascadeDebug.inputEntities.slice(0, 2).join(', ')}
          {'\n\n'}
          CASCADE:
          {'\n'}
          Total: {window.__cascadeDebug.cascadedTotal}
          {'\n'}
          Questions: {window.__cascadeDebug.questionCandidates}
          {'\n'}
          Steps: {window.__cascadeDebug.cascadeSteps}
          {'\n\n'}
          Q-NODES:
          {'\n'}
          {Object.entries(window.__cascadeDebug.questionActivations)
            .slice(0, 3)
            .map(([qId, val]) => `${qId}: ${val}`)
            .join('\n')}
        </div>
      )}
      {/* SVG canvas for debug lines (node to label connections) */}
      <svg
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          pointerEvents: 'none',
          zIndex: 99,
        }}
      >
        {Object.values(labelStates).map((labelState) => {
          const nodePos = stateRef.current.nodePositions[labelState.entityId];
          if (!nodePos) return null;

          const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
          const labelPos = calculateLabelPosition(
            labelState.entityId,
            nodeWorldPos,
            labelState,
            labelStates
          );

          if (!labelPos.visible) return null;

          const color = TYPE_COLORS[labelState.entity.type] || '#06d4ff';

          return (
            <line
              key={`debug-line-${labelState.entityId}`}
              x1={labelPos.nodeScreenX}
              y1={labelPos.nodeScreenY}
              x2={labelPos.x}
              y2={labelPos.y}
              stroke={color}
              strokeWidth="0.5"
              opacity="0.3"
            />
          );
        })}
      </svg>

      {/* DEBUG MARKERS: Show where labels should appear - TEMPORARILY DISABLED */}
      {false && Object.values(labelStates).map((labelState) => {
        const { entityId, entity } = labelState;
        const isRedNode = stateRef.current.activeRedNodes.has(entityId);
        const nodePos = stateRef.current.nodePositions[entityId];
        if (!isRedNode || !nodePos) return null;

        const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
        const labelPos = calculateLabelPosition(
          entityId,
          nodeWorldPos,
          labelState,
          labelStates
        );

        if (!labelPos.visible) return null;

        // Calculate opacity for debug display
        const opacity = getLifecycleOpacity(labelState, isRedNode, animationTick);

        return (
          <div
            key={`marker-${entityId}`}
            style={{
              position: 'fixed',
              left: `${labelPos.x + canvasRef.current.getBoundingClientRect().x}px`,
              top: `${labelPos.y + canvasRef.current.getBoundingClientRect().y}px`,
              width: '60px',
              height: '28px',
              background: 'yellow',
              border: '2px solid red',
              borderRadius: '4px',
              pointerEvents: 'none',
              zIndex: 1000,
              opacity: 0.8,
              fontSize: '8px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'black',
              fontWeight: 'bold',
              flexDirection: 'column',
            }}
          >
            <div>{entityId.slice(0, 6)}</div>
            <div style={{ fontSize: '6px' }}>{opacity.toFixed(2)}</div>
          </div>
        );
      })}

      {/* Labels — ONE PER RED NODE */}
      {Object.values(labelStates).map((labelState) => {
        const { entityId, entity } = labelState;

        // VALIDATION: This label must be for a red node
        const isRedNode = stateRef.current.activeRedNodes.has(entityId);
        if (!isRedNode) {
          console.error('🔴 LABEL WITHOUT RED NODE:', entityId);
          return null;
        }

        const nodePos = stateRef.current.nodePositions[entityId];
        if (!nodePos) return null;

        const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
        const labelPos = calculateLabelPosition(
          entityId,
          nodeWorldPos,
          labelState,
          labelStates
        );

        // DEBUG: Count why labels are hidden
        if (!labelPos.visible) {
          window.__hiddenLabelCount = (window.__hiddenLabelCount || 0) + 1;
          window.__lastHiddenReason = labelPos.debug || 'unknown';
          return null;
        }

        const color = TYPE_COLORS[entity.type] || '#06d4ff';
        window.__renderedLabelCount = (window.__renderedLabelCount || 0) + 1;
        // Lifecycle-based opacity: fade in when created, fade out when removed
        // Use animationTick to force re-render for smooth opacity transitions
        const opacity = getLifecycleOpacity(labelState, isRedNode, animationTick);
        const glow = `0 0 12px ${color}80`;

        return (
          <div
            key={entityId}
            style={{
              position: 'fixed',
              left: `${labelPos.x + canvasRef.current.getBoundingClientRect().x}px`,
              top: `${labelPos.y + canvasRef.current.getBoundingClientRect().y}px`,
              transform: 'translate(8px, -50%) scale(1.0)',
              opacity: opacity,
              transition: 'opacity 0.2s ease-out', // Smooth activation transitions
              pointerEvents: 'none',
              willChange: 'opacity',
              transformOrigin: 'center center',
              zIndex: 1001,
            }}
          >
            <div
              style={{
                padding: '8px 14px',
                background: 'rgba(20, 30, 60, 1)', // Full opaque dark background
                backdropFilter: 'blur(12px)',
                border: `2px solid ${color}`, // Even thicker border
                borderRadius: '16px',
                fontSize: '12px',
                fontWeight: '700',
                color: color,
                whiteSpace: 'nowrap',
                fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
                boxShadow: glow + ', 0 4px 12px rgba(0,0,0,0.8), 0 0 20px ' + color + '40',
                textShadow: `0 0 6px ${color}80`,
              }}
            >
              {entity.label}
            </div>
          </div>
        );
      })}

      {/* DEBUG: Show cognitive state */}
      <div
        style={{
          position: 'fixed',
          top: '100px',
          right: '12px',
          fontSize: '8px',
          padding: '6px',
          background: 'rgba(0, 0, 0, 0.95)',
          color: (window.__renderedLabelCount || 0) > 0 ? '#0f0' : '#f00',
          fontFamily: 'monospace',
          borderRadius: '4px',
          maxWidth: '280px',
          zIndex: 1002,
          pointerEvents: 'none',
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
          lineHeight: '1.3',
        }}
      >
        RED: {window.__labelStatesSnapshot?.redCount || 0}
        <br />
        LABELS: {window.__labelStatesSnapshot?.labelCount || 0}
        <br />
        RENDERED: {window.__renderedLabelCount || 0}
        <br />
        HIDDEN: {window.__hiddenLabelCount || 0}
        {window.__labelVisibilityDebug && (
          <>
            <br />
            Z: {window.__labelVisibilityDebug.projectedZ}
            ({window.__labelVisibilityDebug.zCheck ? '✓' : '✗'})
            <br />
            X: {window.__labelVisibilityDebug.finalX}
            ({window.__labelVisibilityDebug.xCheck ? '✓' : '✗'})
            <br />
            Y: {window.__labelVisibilityDebug.finalY}
            ({window.__labelVisibilityDebug.yCheck ? '✓' : '✗'})
          </>
        )}
      </div>

      {/* TEST: Show a test label card in fixed position */}
      {Object.values(labelStates).length > 0 && (
        <div
          style={{
            position: 'fixed',
            top: '300px',
            left: '50px',
            padding: '8px 14px',
            background: 'rgba(20, 30, 60, 1)',
            backdropFilter: 'blur(12px)',
            border: '2px solid #06d4ff',
            borderRadius: '16px',
            fontSize: '12px',
            fontWeight: '700',
            color: '#06d4ff',
            whiteSpace: 'nowrap',
            fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
            boxShadow: '0 0 12px #06d4ff80, 0 4px 12px rgba(0,0,0,0.8)',
            textShadow: '0 0 6px #06d4ff80',
            zIndex: 1001,
            pointerEvents: 'none',
          }}
        >
          TEST LABEL VISIBLE
        </div>
      )}

      {/* Proof Mode Validation Button & Display */}
      <div
        style={{
          position: 'fixed',
          bottom: '12px',
          left: '12px',
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
          pointerEvents: 'all',
          zIndex: 101,
        }}
      >
        <button
          onClick={() => {
            const redNodeCount = stateRef.current.activeRedNodes.size;
            const labelCount = Object.keys(labelStates).length;
            const match = redNodeCount === labelCount;

            console.log('VALIDATION:', {
              redNodes: redNodeCount,
              labels: labelCount,
              match,
              result: match ? '✅ PASS' : '❌ FAIL',
            });

            if (!match) {
              console.warn(`Mismatch: ${redNodeCount} red nodes but ${labelCount} labels`);
            }
          }}
          style={{
            padding: '8px 12px',
            fontSize: '11px',
            background: (stateRef.current.activeRedNodes.size === Object.keys(labelStates).length) ?
              'rgba(34, 197, 94, 0.8)' :
              'rgba(239, 68, 68, 0.6)',
            border: `1px solid ${(stateRef.current.activeRedNodes.size === Object.keys(labelStates).length) ? '#22c55e' : '#ef4444'}`,
            borderRadius: '6px',
            color: (stateRef.current.activeRedNodes.size === Object.keys(labelStates).length) ? '#22c55e' : '#fca5a5',
            cursor: 'pointer',
            fontWeight: '500',
            fontFamily: 'monospace',
          }}
        >
          🔴 Red: {stateRef.current.activeRedNodes.size} | 🏷️ Labels: {Object.keys(labelStates).length}
        </button>

        {validationErrors.length > 0 && (
          <div
            style={{
              padding: '8px 12px',
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.5)',
              borderRadius: '6px',
              fontSize: '9px',
              color: '#fca5a5',
              fontFamily: 'monospace',
              maxWidth: '300px',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
            }}
          >
            {validationErrors.slice(0, 3).map((err, i) => <div key={i}>{err}</div>)}
            {validationErrors.length > 3 && <div>... +{validationErrors.length - 3} more</div>}
          </div>
        )}
      </div>
    </div>
  );
}
