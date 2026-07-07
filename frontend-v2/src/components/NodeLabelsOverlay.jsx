import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

/**
 * NODE LABELS OVERLAY — Cognitive Network Visualization
 *
 * ARCHITECTURE:
 * Cards are NOT UI elements. They are visual manifestations of activated nodes.
 *
 * Each activated node (activation >= LABEL_THRESHOLD) gets exactly ONE card.
 * No artificial limits. No fixed maximums.
 *
 * Cards appear/disappear in direct response to node activation state.
 * Opacity is determined by activation level:
 * - High activation (0.9+) → full opacity
 * - Medium activation (0.5-0.75) → medium opacity
 * - Low activation (0.45-0.5) → low opacity
 * - Below threshold → no card
 *
 * POSITIONING:
 * Each label is positioned relative to its specific node's screen position.
 * Distance maintained at 8-12px upward in screen space.
 */

const LABEL_THRESHOLD = 0.45; // Minimum activation to show a card

// Opacity mapping: activation → opacity
// Cards with higher activation appear brighter
// This shows the cognitive hierarchy without removing cards
const getOpacityFromActivation = (activation) => {
  if (activation < LABEL_THRESHOLD) return 0;
  if (activation >= 0.90) return 1.0;      // 0.90-1.0: full opacity
  if (activation >= 0.75) return 0.85;     // 0.75-0.90: bright
  if (activation >= 0.60) return 0.7;      // 0.60-0.75: medium
  if (activation >= 0.50) return 0.55;     // 0.50-0.60: visible
  return 0.4; // 0.45-0.50: dimmed but still visible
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
  const canvasRef = useRef(null);
  const stateRef = useRef({
    camera: null,
    renderer: null,
    nodePositions: {}, // World positions of nodes (with group transform applied)
    currentActivation: {},
    groupMatrix: null,
    activeRedNodes: new Set(), // Nodes that are truly active (red) in visualization
  });

  // Track debug validation data
  const debugRef = useRef({
    lastValidation: {},
  });

  // DEFINE processLabelLifecycle BEFORE useEffect that uses it
  const processLabelLifecycle = (nodePositions, currentActivation, activeRedNodes) => {
    if (!nodePositions) {
      console.warn('[LABELS] ❌ No nodePositions');
      return;
    }
    if (!currentActivation) {
      console.warn('[LABELS] ❌ No currentActivation');
      return;
    }

    const activationCount = Object.keys(currentActivation).length;
    const activationValues = Object.values(currentActivation);
    const aboveThreshold = activationValues.filter(a => a >= LABEL_THRESHOLD).length;
    const maxActivation = activationValues.length > 0 ? Math.max(...activationValues) : 0;

    // Log every call, not just when there's activation
    const topActivations = Object.entries(currentActivation)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 8)
      .map(([k, v]) => `${k}=${v.toFixed(3)}`);

    console.log('[LABELS] Lifecycle:', {
      count: activationCount,
      above045: aboveThreshold,
      max: maxActivation.toFixed(3),
      top8: topActivations,
    });

    window.__lastLabelCycleData = { activationCount, aboveThreshold, maxActivation, topActivations };

    setLabelStates((prev) => {
      const updated = { ...prev };

      // STEP 1: Remove cards for nodes that dropped below threshold
      for (const entityId in updated) {
        const activation = currentActivation[entityId] || 0;
        if (activation < LABEL_THRESHOLD) {
          delete updated[entityId];
        }
      }

      // STEP 2: Create cards for all nodes >= threshold that don't have one
      for (const entityId in currentActivation) {
        const activation = currentActivation[entityId];

        // Skip if below threshold or already has a card
        if (activation < LABEL_THRESHOLD || updated[entityId]) {
          continue;
        }

        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) {
          console.log('[LABELS] No entity found for:', entityId);
          continue;
        }

        const nodePos = nodePositions[entityId];
        if (!nodePos) {
          console.log('[LABELS] No node position for:', entityId);
          continue;
        }

        // Create new card for this activated node
        // No lifecycle timer. Card exists as long as activation is above threshold.
        updated[entityId] = {
          entityId,
          entity,
          smoothPos: { x: 0, y: 0 },
          activationLevel: activation, // Store current activation for opacity calculation
        };

        console.log('[LABELS] Created card for:', entityId, `activation=${activation.toFixed(2)}`);
      }

      const created = Object.keys(updated).length;
      if (created > 0 || Object.keys(prev).length > 0) {
        console.log('[LABELS] Label state updated:', {
          prevCount: Object.keys(prev).length,
          newCount: created,
          activeCards: Object.keys(updated).map(id => `${id}=${(currentActivation[id] || 0).toFixed(2)}`),
        });
      }

      window.__labelStatesSnapshot = { ...updated };
      return updated;
    });
  };

  useEffect(() => {
    let frameCount = 0;
    const handleStateUpdate = (e) => {
      frameCount++;
      const { camera, renderer, nodePositions, currentActivation, groupMatrix, activeRedNodes } = e.detail;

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

      // Step 6: Apply lerp smoothing
      const newSmoothPos = {
        x: labelState.smoothPos.x + (offsetX - labelState.smoothPos.x) * LERP_SMOOTHING,
        y: labelState.smoothPos.y + (offsetY - labelState.smoothPos.y) * LERP_SMOOTHING,
      };

      labelState.smoothPos = newSmoothPos;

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

      return {
        x: finalX,
        y: finalY,
        visible,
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
      {/* DEBUG PANEL: Show current state */}
      <div
        style={{
          position: 'fixed',
          top: '160px',
          left: '12px',
          background: 'rgba(15, 23, 42, 0.95)',
          border: '1px solid #06d4ff',
          borderRadius: '4px',
          padding: '8px',
          fontSize: '9px',
          color: '#06d4ff',
          fontFamily: 'monospace',
          maxWidth: '220px',
          pointerEvents: 'none',
          zIndex: 200,
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-all',
        }}
      >
        LABELS: {Object.keys(labelStates).length}
        {'\n'}
        Src: {stateRef.current.currentActivation ? Object.keys(stateRef.current.currentActivation).length : 0}
        {'\n'}
        Max: {stateRef.current.currentActivation ?
          Math.max(...Object.values(stateRef.current.currentActivation)).toFixed(2) :
          'N/A'}
      </div>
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

      {/* Labels — Visual manifestations of activated nodes */}
      {Object.values(labelStates).map((labelState) => {
        const { entityId, entity, activationLevel } = labelState;
        const currentActivation = stateRef.current.currentActivation[entityId] || activationLevel || 0;

        // Calculate opacity from current activation level
        const opacity = getOpacityFromActivation(currentActivation);

        // If opacity is 0, don't render (below threshold)
        if (opacity <= 0) return null;

        const nodePos = stateRef.current.nodePositions[entityId];
        if (!nodePos) return null;

        const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
        const labelPos = calculateLabelPosition(
          entityId,
          nodeWorldPos,
          labelState,
          labelStates
        );

        if (!labelPos.visible) return null;

        const color = TYPE_COLORS[entity.type] || '#06d4ff';

        // Glow intensity scales with activation: more active = brighter glow
        const glowIntensity = Math.min(1, currentActivation / 0.9); // Normalized to 0.9 as "full"
        const glowAlpha = Math.round(glowIntensity * 60).toString(16).padStart(2, '0');
        const glowRadius = 12;
        const glow = `0 0 ${glowRadius}px ${color}${glowAlpha}`;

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
            }}
          >
            <div
              style={{
                padding: '6px 12px',
                background: 'rgba(15, 23, 42, 0.18)',
                backdropFilter: 'blur(10px)',
                border: `0.8px solid ${color}`,
                borderRadius: '14px',
                fontSize: '11px',
                fontWeight: '500',
                color: color,
                whiteSpace: 'nowrap',
                fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
                boxShadow: glow,
                textShadow: `0 0 3px ${color}30`,
              }}
            >
              {entity.label}
            </div>
          </div>
        );
      })}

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
            console.log('VALIDATION CLICKED');
            console.log('labelStates:', Object.keys(labelStates));
            console.log('stateRef:', stateRef.current);
            console.log('window.__labelStatesSnapshot:', window.__labelStatesSnapshot);
            const result = validateLabels();
            console.log('Validation result:', result);
            // Try to show first label state in console
            const firstLabel = Object.values(labelStates)[0];
            if (firstLabel) {
              console.log('First label:', firstLabel);
            } else {
              console.log('❌ NO LABELS FOUND IN labelStates');
            }
          }}
          style={{
            padding: '8px 12px',
            fontSize: '11px',
            background: Object.keys(labelStates).length > 0 ? 'rgba(34, 197, 94, 0.8)' : 'rgba(107, 114, 128, 0.6)',
            border: `1px solid ${Object.keys(labelStates).length > 0 ? '#22c55e' : '#6b7280'}`,
            borderRadius: '6px',
            color: Object.keys(labelStates).length > 0 ? '#22c55e' : '#9ca3af',
            cursor: 'pointer',
            fontWeight: '500',
            fontFamily: 'monospace',
          }}
        >
          ✓ Cognitive Cards ({Object.keys(labelStates).length})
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
