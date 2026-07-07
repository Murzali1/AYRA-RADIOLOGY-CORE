import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

/**
 * NODE LABELS OVERLAY — Visual Manifestation of Clinical Thought
 *
 * Each card is not a UI element floating over the canvas.
 * Each card is a label that BELONGS to its node.
 *
 * The card is positioned relative to the node, maintains strict distance (8-12px),
 * and moves in perfect sync with the node as the sphere rotates.
 *
 * The label should feel like a caption growing out of the node itself.
 */

const ACTIVATION_THRESHOLD = 0.3;
const MAX_LABELS = 7;

// Lifecycle (ms)
const LIFECYCLE = {
  APPEARING: 10000,
  STABLE: 30000,
  DISAPPEARING: 10000,
  TOTAL: 50000,
};

const STAGGER_DELAY = 400;
const IDEAL_OFFSET_DISTANCE = 10; // 8-12px as a default target
const MAX_OFFSET_DISTANCE = 15; // Never more than 15px from node
const COLLISION_MIN_DISTANCE = 25; // If cards closer than this, apply avoidance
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
  const stateRef = useRef({
    camera: null,
    renderer: null,
    nodePositions: {},
    currentActivation: {},
    groupMatrix: null,
  });

  useEffect(() => {
    const handleStateUpdate = (e) => {
      const { camera, renderer, nodePositions, currentActivation, groupMatrix } = e.detail;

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

        const pos = nodePositions[entityId];
        if (!pos) return;

        const appearanceDelay = index * STAGGER_DELAY;

        updated[entityId] = {
          entityId,
          entity,
          lifecycleStart: now + appearanceDelay,
          smoothPos: { x: 0, y: 0 },
          targetOffsetAngle: 0, // Angle for collision avoidance (0-360 degrees)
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
   * Calculate label position relative to node
   *
   * Key principles:
   * 1. Project node to screen
   * 2. Calculate offset direction using camera.up (world space)
   * 3. Project offset point to screen to get direction in 2D
   * 4. Apply ideal distance (8-12px) in screen space
   * 5. Apply collision avoidance if needed
   * 6. Lerp smooth the position
   */
  const calculateLabelPosition = (nodeWorldPos, labelState, allLabelStates, now) => {
    const { camera, renderer, groupMatrix } = stateRef.current;

    if (!camera || !renderer) {
      return { x: 0, y: 0, visible: false };
    }

    try {
      const canvas = renderer.domElement;
      const rect = canvas.getBoundingClientRect();

      // Apply group transformation
      const worldPos = new THREE.Vector3(nodeWorldPos.x, nodeWorldPos.y, nodeWorldPos.z);
      if (groupMatrix) {
        worldPos.applyMatrix4(groupMatrix);
      }

      // Project node to screen
      const screenVec = worldPos.clone().project(camera);
      const nodeScreenX = (screenVec.x * 0.5 + 0.5) * rect.width;
      const nodeScreenY = (-screenVec.y * 0.5 + 0.5) * rect.height;

      // Calculate offset direction using camera.up in screen space
      // Project two reference points: node, and node + small world offset
      const smallOffset = 0.1; // Small world-space offset for direction calculation

      const upTestPoint = worldPos.clone().add(camera.up.clone().multiplyScalar(smallOffset));
      const upTestScreenVec = upTestPoint.project(camera);
      const upTestScreenX = (upTestScreenVec.x * 0.5 + 0.5) * rect.width;
      const upTestScreenY = (-upTestScreenVec.y * 0.5 + 0.5) * rect.height;

      // Calculate screen-space direction vector
      let dirX = upTestScreenX - nodeScreenX;
      let dirY = upTestScreenY - nodeScreenY;
      const dirLen = Math.sqrt(dirX * dirX + dirY * dirY);

      if (dirLen < 0.1) {
        // Fallback: position directly above in screen space
        dirX = 0;
        dirY = -IDEAL_OFFSET_DISTANCE;
      } else {
        // Normalize and apply ideal distance in SCREEN PIXELS
        dirX = (dirX / dirLen) * IDEAL_OFFSET_DISTANCE;
        dirY = (dirY / dirLen) * IDEAL_OFFSET_DISTANCE;
      }

      // Collision avoidance: check distance to other labels
      let finalOffsetX = dirX;
      let finalOffsetY = dirY;

      const allLabels = Object.values(allLabelStates);
      for (const otherLabel of allLabels) {
        if (otherLabel.entityId === labelState.entityId) continue;

        const otherWorldPos = stateRef.current.nodePositions[otherLabel.entityId];
        if (!otherWorldPos) continue;

        const otherPos = new THREE.Vector3(otherWorldPos.x, otherWorldPos.y, otherWorldPos.z);
        if (groupMatrix) {
          otherPos.applyMatrix4(groupMatrix);
        }

        const otherScreenVec = otherPos.project(camera);
        const otherScreenX = (otherScreenVec.x * 0.5 + 0.5) * rect.width;
        const otherScreenY = (-otherScreenVec.y * 0.5 + 0.5) * rect.height;

        // Calculate positions with current offsets
        const thisLabelX = nodeScreenX + finalOffsetX;
        const thisLabelY = nodeScreenY + finalOffsetY;
        const otherLabelX = otherScreenX + (otherLabel.smoothPos?.x || 0);
        const otherLabelY = otherScreenY + (otherLabel.smoothPos?.y || 0);

        const dx = thisLabelX - otherLabelX;
        const dy = thisLabelY - otherLabelY;
        const dist = Math.sqrt(dx * dx + dy * dy);

        // If too close, apply collision avoidance
        if (dist < COLLISION_MIN_DISTANCE && dist > 0.1) {
          // Calculate angle around node for avoidance
          const angle = Math.atan2(dy, dx);
          const avoidanceAngle = angle + Math.PI / 4; // Offset by 45 degrees

          finalOffsetX = Math.cos(avoidanceAngle) * IDEAL_OFFSET_DISTANCE;
          finalOffsetY = Math.sin(avoidanceAngle) * IDEAL_OFFSET_DISTANCE;

          // Ensure we don't exceed max distance
          const offsetLen = Math.sqrt(finalOffsetX * finalOffsetX + finalOffsetY * finalOffsetY);
          if (offsetLen > MAX_OFFSET_DISTANCE) {
            finalOffsetX = (finalOffsetX / offsetLen) * MAX_OFFSET_DISTANCE;
            finalOffsetY = (finalOffsetY / offsetLen) * MAX_OFFSET_DISTANCE;
          }
        }
      }

      // Apply lerp smoothing
      const newSmoothPos = {
        x: labelState.smoothPos.x + (finalOffsetX - labelState.smoothPos.x) * LERP_SMOOTHING,
        y: labelState.smoothPos.y + (finalOffsetY - labelState.smoothPos.y) * LERP_SMOOTHING,
      };

      labelState.smoothPos = newSmoothPos;

      const finalX = nodeScreenX + newSmoothPos.x;
      const finalY = nodeScreenY + newSmoothPos.y;

      // Check visibility
      const visible =
        screenVec.z < 1 &&
        finalX > -200 &&
        finalX < rect.width + 200 &&
        finalY > -200 &&
        finalY < rect.height + 200;

      return { x: finalX, y: finalY, visible };
    } catch (e) {
      return { x: 0, y: 0, visible: false };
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
      {Object.values(labelStates).map((labelState) => {
        const { entityId, entity, lifecycleStart, isQuestion } = labelState;
        const now = Date.now();
        const ageMs = now - lifecycleStart;

        if (ageMs < 0) return null;

        const nodePos = stateRef.current.nodePositions[entityId];
        if (!nodePos) return null;

        const nodeWorldPos = new THREE.Vector3(nodePos.x, nodePos.y, nodePos.z);
        const labelPos = calculateLabelPosition(nodeWorldPos, labelState, labelStates, now);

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
              transform: 'translate(-50%, -50%)',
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
