import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

/**
 * NODE LABELS OVERLAY — Captions Physically Tethered to 3D Nodes
 *
 * CRITICAL RULE: Each label must be positioned relative to its specific node's
 * current screen position. Not relative to window, not grouped, not anchored
 * to a common point.
 *
 * labelScreenPos = nodeScreenPos + offset (8-12px from node)
 *
 * If a label appears more than 20px away from its node, validation fails.
 */

const ACTIVATION_THRESHOLD = 0.75; // Only show labels for truly active nodes (high conviction)
const MAX_LABELS = 3; // Primary + Diagnosis + Question only

const LIFECYCLE = {
  // Regular cards (findings, locations, diagnoses, characteristics)
  APPEARING: 2000,       // 2 sec: soft fade-in with scale 0.92 → 1.0
  STABLE: 15000,         // 15 sec: full opacity, normal display
  DISAPPEARING: 8000,    // 8 sec: slow fade-out (longer than appearing)
  TOTAL: 25000,          // 25 sec total lifecycle
};

const LIFECYCLE_QUESTION = {
  // Question cards: appear later, stay longer
  APPEARING_DELAY: 3000, // Delay: wait for other cards to start fading
  APPEARING: 2000,       // 2 sec: fade-in (same speed)
  STABLE: 25000,         // 25 sec: stay much longer (more important)
  DISAPPEARING: 6000,    // 6 sec: fade-out (slightly faster)
  TOTAL: 36000,          // 36 sec total (3 sec delay + 2 appearing + 25 stable + 6 disappearing)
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

  useEffect(() => {
    const handleStateUpdate = (e) => {
      const { camera, renderer, nodePositions, currentActivation, groupMatrix, activeRedNodes } = e.detail;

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
    return () => window.removeEventListener('cognitiveStateUpdate', handleStateUpdate);
  }, []);

  const processLabelLifecycle = (nodePositions, currentActivation, activeRedNodes) => {
    if (!nodePositions || !currentActivation) return;

    const now = Date.now();
    const errors = [];

    // DEBUG: Log activation state
    const activationCount = Object.keys(currentActivation || {}).length;
    const redNodesCount = activeRedNodes?.size || 0;
    if (activationCount > 0 && redNodesCount > 0) {
      console.log('[LABEL-LIFECYCLE]', {
        activationCount,
        redNodesCount,
        threshold: ACTIVATION_THRESHOLD,
      });
    }

    // STRICT RULE: Only consider nodes that are BOTH active AND red
    const fullyActiveNodes = new Set();
    for (const entityId in currentActivation) {
      if (currentActivation[entityId] >= ACTIVATION_THRESHOLD && activeRedNodes.has(entityId)) {
        fullyActiveNodes.add(entityId);
      }
    }

    if (fullyActiveNodes.size > 0) {
      console.log('[LABEL-LIFECYCLE] fullyActiveNodes:', Array.from(fullyActiveNodes));
    }

    // Validate existing labels (every visible label MUST have a red node)
    setLabelStates((prev) => {
      const updated = { ...prev };

      for (const entityId in updated) {
        const label = updated[entityId];
        const ageMs = now - label.lifecycleStart;
        const isQuestion = label.isQuestion;
        const totalLifetime = isQuestion ? LIFECYCLE_QUESTION.TOTAL : LIFECYCLE.TOTAL;

        // DEBUG: Log label status
        if (Object.keys(updated).length > 0 && Object.keys(updated).length <= 3) {
          console.log('[LABEL-STATE]', {
            entityId,
            ageMs: Math.round(ageMs / 1000),
            totalLifetime: Math.round(totalLifetime / 1000),
            inRedNodes: activeRedNodes.has(entityId),
            inFullyActive: fullyActiveNodes.has(entityId),
            isQuestion,
          });
        }

        // Remove labels if node is no longer red
        if (!activeRedNodes.has(entityId)) {
          errors.push(`LABEL WITHOUT ACTIVE NODE: ${entityId} - node is not red`);
          delete updated[entityId];
          continue;
        }

        // Remove expired labels (only if node is no longer active OR lifecycle complete)
        if (!fullyActiveNodes.has(entityId) && ageMs > totalLifetime) {
          console.log('[LABEL-REMOVAL]', entityId, 'ageMs:', Math.round(ageMs / 1000), 'totalLifetime:', Math.round(totalLifetime / 1000));
          delete updated[entityId];
        }
      }

      // SELECT UP TO 3 LABELS: primary + strongest diagnosis + question
      const selectedIds = Array.from(fullyActiveNodes)
        .filter((id) => !prev[id]) // Only new ones
        .sort((a, b) => {
          const entity_a = UNIVERSAL_ENTITY_REGISTRY.byId[a];
          const entity_b = UNIVERSAL_ENTITY_REGISTRY.byId[b];

          // Priority 1: Primary parsed entity (type: 'finding')
          if (entity_a?.type === 'finding' && entity_b?.type !== 'finding') return -1;
          if (entity_a?.type !== 'finding' && entity_b?.type === 'finding') return 1;

          // Priority 2: Question nodes (type: 'question')
          if (entity_a?.type === 'question' && entity_b?.type !== 'question') return 1; // Lower priority
          if (entity_a?.type !== 'question' && entity_b?.type === 'question') return -1;

          // Priority 3: Diagnosis or characteristic (highest activation)
          return (currentActivation[b] || 0) - (currentActivation[a] || 0);
        })
        .slice(0, MAX_LABELS - Object.keys(updated).length);

      selectedIds.forEach((entityId, index) => {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) {
          errors.push(`INVALID ENTITY: ${entityId}`);
          return;
        }

        const nodePos = nodePositions[entityId];
        if (!nodePos) {
          errors.push(`NO NODE POSITION: ${entityId}`);
          return;
        }

        const isQuestion = entity.type === 'question';

        // Stagger non-question cards normally, but delay question cards to appear after others start fading
        let appearanceDelay = index * STAGGER_DELAY;
        if (isQuestion) {
          // Question card appears after diagnostic cards have been stable for a bit
          // Typically: regular card at 0ms, starts fading at ~17sec (2+15), question shows at ~3sec (with its own 3sec additional delay)
          appearanceDelay = LIFECYCLE.APPEARING + LIFECYCLE.STABLE + LIFECYCLE_QUESTION.APPEARING_DELAY;
        }

        updated[entityId] = {
          entityId,
          entity,
          lifecycleStart: now + appearanceDelay,
          smoothPos: { x: 0, y: 0 },
          isQuestion,
        };
      });

      if (errors.length > 0) {
        console.error('LABEL VALIDATION ERRORS:', errors);
        setValidationErrors(errors);
      }

      return updated;
    });
  };

  const getAnimationState = (ageMs, isQuestion) => {
    const lifecycle = isQuestion ? LIFECYCLE_QUESTION : LIFECYCLE;
    const appearingEnd = lifecycle.APPEARING;
    const stableEnd = appearingEnd + lifecycle.STABLE;
    const totalEnd = lifecycle.TOTAL;

    // Normalize to 0-1 for easier interpolation
    if (ageMs < appearingEnd) {
      // APPEARING PHASE: smooth fade-in with scale
      const progress = ageMs / appearingEnd;
      return {
        opacity: progress,
        scale: 0.92 + progress * 0.08, // 0.92 → 1.0
        glowIntensity: progress * 0.6, // 0 → 0.6
      };
    } else if (ageMs < stableEnd) {
      // STABLE PHASE: full opacity, normal scale
      return {
        opacity: 1,
        scale: 1.0,
        glowIntensity: 0.6,
      };
    } else if (ageMs < totalEnd) {
      // DISAPPEARING PHASE: slow fade-out
      const fadingMs = ageMs - stableEnd;
      const fadeProgress = fadingMs / lifecycle.DISAPPEARING;
      return {
        opacity: 1 - fadeProgress,
        scale: isQuestion ? 1.0 : 0.98 + fadeProgress * 0.02, // Question stays at 1.0, others shrink slightly
        glowIntensity: 0.6 * (1 - fadeProgress),
      };
    }

    return {
      opacity: 0,
      scale: 0.96,
      glowIntensity: 0,
    };
  };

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
    const { camera, renderer, nodePositions, currentActivation, activeRedNodes } = stateRef.current;
    const failures = [];
    const labelCount = Object.keys(labelStates).length;

    if (labelCount > MAX_LABELS) {
      failures.push(`Too many labels: ${labelCount} > ${MAX_LABELS}`);
    }

    for (const entityId in labelStates) {
      const label = labelStates[entityId];
      const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
      const activation = currentActivation[entityId] || 0;

      if (!entity) {
        failures.push(`Label for invalid entity: ${entityId}`);
        continue;
      }

      if (!activeRedNodes.has(entityId)) {
        failures.push(`Label without red node: ${entityId}`);
        continue;
      }

      if (activation < ACTIVATION_THRESHOLD) {
        failures.push(`Label activation too low: ${entityId} = ${activation.toFixed(2)} < ${ACTIVATION_THRESHOLD}`);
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

      {/* Labels */}
      {Object.values(labelStates).map((labelState) => {
        const { entityId, entity, lifecycleStart, isQuestion } = labelState;
        const now = Date.now();
        const ageMs = now - lifecycleStart;

        if (ageMs < 0) return null;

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

        const animState = getAnimationState(ageMs, isQuestion);
        const color = TYPE_COLORS[entity.type] || '#06d4ff';

        // Dynamic glow based on animation state
        const glowIntensity = Math.round(animState.glowIntensity * 100) / 100;
        const glowAlpha = Math.round(glowIntensity * 64).toString(16).padStart(2, '0'); // Convert 0-64 to hex
        const glowRadius = isQuestion ? 20 : 12;
        const glow = `0 0 ${glowRadius}px ${color}${glowAlpha}`;

        return (
          <div
            key={entityId}
            style={{
              position: 'fixed',
              left: `${labelPos.x + canvasRef.current.getBoundingClientRect().x}px`,
              top: `${labelPos.y + canvasRef.current.getBoundingClientRect().y}px`,
              transform: `translate(8px, -50%) scale(${animState.scale})`,
              opacity: Math.max(0, Math.min(1, animState.opacity)),
              transition: 'none', // Smooth via CSS, not transition property
              pointerEvents: 'none',
              willChange: 'transform, opacity',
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
            const result = validateLabels();
            console.log('Validation result:', result);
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
          ✓ Validate Labels ({Object.keys(labelStates).length}/{MAX_LABELS})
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
