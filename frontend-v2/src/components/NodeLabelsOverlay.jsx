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

const ACTIVATION_THRESHOLD = 0.3;
const MAX_LABELS = 7;

const LIFECYCLE = {
  APPEARING: 10000,
  STABLE: 30000,
  DISAPPEARING: 10000,
  TOTAL: 50000,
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
  const canvasRef = useRef(null);
  const stateRef = useRef({
    camera: null,
    renderer: null,
    nodePositions: {}, // World positions of nodes (with group transform applied)
    currentActivation: {},
    groupMatrix: null,
  });

  // Track debug validation data
  const debugRef = useRef({
    lastValidation: {},
  });

  useEffect(() => {
    const handleStateUpdate = (e) => {
      const { camera, renderer, nodePositions, currentActivation, groupMatrix } = e.detail;

      if (renderer) {
        canvasRef.current = renderer.domElement;
      }

      stateRef.current = {
        camera,
        renderer,
        nodePositions,
        currentActivation,
        groupMatrix,
      };

      processLabelLifecycle(nodePositions, currentActivation);
    };

    window.addEventListener('cognitiveStateUpdate', handleStateUpdate);
    return () => window.removeEventListener('cognitiveStateUpdate', handleStateUpdate);
  }, []);

  const processLabelLifecycle = (nodePositions, currentActivation) => {
    if (!nodePositions || !currentActivation) return;

    const now = Date.now();
    const currentActive = new Set();

    for (const entityId in currentActivation) {
      if (currentActivation[entityId] >= ACTIVATION_THRESHOLD) {
        currentActive.add(entityId);
      }
    }

    setLabelStates((prev) => {
      const updated = { ...prev };

      // Remove expired labels
      for (const entityId in updated) {
        const label = updated[entityId];
        const ageMs = now - label.lifecycleStart;

        if (!currentActive.has(entityId) && ageMs > LIFECYCLE.TOTAL) {
          delete updated[entityId];
        }
      }

      // Add new labels (staggered)
      const sortedNewIds = Array.from(currentActive)
        .filter((id) => !prev[id])
        .sort((a, b) => (currentActivation[b] || 0) - (currentActivation[a] || 0))
        .slice(0, MAX_LABELS - Object.keys(updated).length);

      sortedNewIds.forEach((entityId, index) => {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) return;

        const nodePos = nodePositions[entityId];
        if (!nodePos) return;

        const appearanceDelay = index * STAGGER_DELAY;

        updated[entityId] = {
          entityId,
          entity,
          lifecycleStart: now + appearanceDelay,
          smoothPos: { x: 0, y: 0 },
          isQuestion: entity.type === 'question',
        };
      });

      return updated;
    });
  };

  const getOpacity = (ageMs, isQuestion) => {
    if (isQuestion) return 1;

    if (ageMs < LIFECYCLE.APPEARING) {
      return ageMs / LIFECYCLE.APPEARING;
    } else if (ageMs < LIFECYCLE.APPEARING + LIFECYCLE.STABLE) {
      return 1;
    } else if (ageMs < LIFECYCLE.TOTAL) {
      const fadingMs = ageMs - (LIFECYCLE.APPEARING + LIFECYCLE.STABLE);
      return 1 - fadingMs / LIFECYCLE.DISAPPEARING;
    }

    return 0;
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

        const opacity = getOpacity(ageMs, isQuestion);
        const color = TYPE_COLORS[entity.type] || '#06d4ff';
        const glow = isQuestion ? `0 0 20px ${color}40` : `0 0 8px ${color}20`;

        return (
          <div
            key={entityId}
            style={{
              position: 'fixed',
              left: `${labelPos.x}px`,
              top: `${labelPos.y}px`,
              transform: 'translate(8px, -50%)',
              opacity: Math.max(0, Math.min(1, opacity)),
              transition: 'opacity 0.1s linear',
              pointerEvents: 'none',
              willChange: 'transform, opacity',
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
    </div>
  );
}
