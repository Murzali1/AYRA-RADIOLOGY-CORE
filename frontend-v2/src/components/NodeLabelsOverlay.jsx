import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

/**
 * NODE LABELS OVERLAY — Visualization of AYRA's Thinking Process
 *
 * This is NOT a debug UI. This is a representation of clinical thought.
 *
 * Each card is a thought that:
 * - Appears slowly (fading in over 10s)
 * - Exists for ~30s
 * - Fades out slowly (over 8-10s)
 * - Questions stay until the end
 *
 * Cards follow their nodes in 3D space, never detaching or overlapping.
 * Movement is smooth with gentle inertia — they "float" behind their nodes.
 */

const ACTIVATION_THRESHOLD = 0.3;
const MAX_LABELS = 7;

// Lifecycle phases (in milliseconds)
const LIFECYCLE = {
  APPEARING: 10000,      // 0-10s: opacity 0 → 1
  STABLE: 30000,         // 10-40s: full opacity
  DISAPPEARING: 10000,   // 40-50s: opacity 1 → 0
  TOTAL: 50000,          // Total lifetime before removal
};

const STAGGER_DELAY = 400; // 400ms between each card appearance
const OFFSET_FROM_NODE = 16; // pixels from node center
const LERP_SMOOTHING = 0.15; // inertia factor (lower = more inertia)

// Color scheme
const TYPE_COLORS = {
  finding: '#06d4ff',        // Cyan
  characteristic: '#9d4edd', // Purple
  distribution: '#3b82f6',   // Blue
  location: '#ec4899',       // Pink
  syndrome: '#6366f1',       // Indigo
  diagnosis: '#8b5cf6',      // Violet
  guardian: '#f59e0b',       // Amber
  discriminator: '#ef4444',  // Red
  question: '#06d4ff',       // Cyan for questions
};

export default function NodeLabelsOverlay() {
  const [labelStates, setLabelStates] = useState({}); // entityId → {lifecycleStart, smoothPos, ...}
  const stateRef = useRef({
    camera: null,
    renderer: null,
    nodePositions: {},
    currentActivation: {},
    groupMatrix: null,
    lastActiveEntities: new Set(),
  });

  // Listen for cognitive state updates (every frame)
  useEffect(() => {
    const handleStateUpdate = (e) => {
      const { camera, renderer, nodePositions, currentActivation, groupMatrix } = e.detail;

      stateRef.current = {
        camera,
        renderer,
        nodePositions,
        currentActivation,
        groupMatrix,
        lastActiveEntities: stateRef.current.lastActiveEntities,
      };

      // Process active entities and manage label lifecycle
      processLabelLifecycle(nodePositions, currentActivation);
    };

    window.addEventListener('cognitiveStateUpdate', handleStateUpdate);
    return () => window.removeEventListener('cognitiveStateUpdate', handleStateUpdate);
  }, []);

  const processLabelLifecycle = (nodePositions, currentActivation) => {
    if (!nodePositions || !currentActivation) return;

    const now = Date.now();
    const currentActive = new Set();

    // Collect currently active entities
    for (const entityId in currentActivation) {
      if (currentActivation[entityId] >= ACTIVATION_THRESHOLD) {
        currentActive.add(entityId);
      }
    }

    // Update label states
    setLabelStates((prev) => {
      const updated = { ...prev };

      // Remove labels that are no longer active and past their lifetime
      for (const entityId in updated) {
        const label = updated[entityId];
        const ageMs = now - label.lifecycleStart;

        if (!currentActive.has(entityId) && ageMs > LIFECYCLE.TOTAL) {
          delete updated[entityId];
        }
      }

      // Add new labels with staggered appearance
      const sortedNewIds = Array.from(currentActive)
        .filter((id) => !prev[id])
        .sort((a, b) => {
          // Sort by activation to show strongest first
          const aAct = currentActivation[a] || 0;
          const bAct = currentActivation[b] || 0;
          return bAct - aAct;
        })
        .slice(0, MAX_LABELS - Object.keys(updated).length);

      sortedNewIds.forEach((entityId, index) => {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        if (!entity) return;

        const pos = nodePositions[entityId];
        if (!pos) return;

        // Stagger appearance: each new card starts appearing 400ms after the previous
        const appearanceDelay = index * STAGGER_DELAY;

        updated[entityId] = {
          entityId,
          entity,
          lifecycleStart: now + appearanceDelay,
          smoothPos: { x: 0, y: 0 },
          lastScreenPos: { x: 0, y: 0 },
          isQuestion: entity.type === 'question',
        };
      });

      return updated;
    });
  };

  const getOpacity = (ageMs, isQuestion) => {
    if (isQuestion) {
      // Questions stay at full opacity until the very end
      return 1;
    }

    if (ageMs < LIFECYCLE.APPEARING) {
      // Fade in slowly over 10 seconds
      return ageMs / LIFECYCLE.APPEARING;
    } else if (ageMs < LIFECYCLE.APPEARING + LIFECYCLE.STABLE) {
      // Full opacity for ~30 seconds
      return 1;
    } else if (ageMs < LIFECYCLE.TOTAL) {
      // Fade out over last 10 seconds
      const fadingMs = ageMs - (LIFECYCLE.APPEARING + LIFECYCLE.STABLE);
      return 1 - fadingMs / LIFECYCLE.DISAPPEARING;
    }

    return 0;
  };

  const worldToScreen = (worldPos) => {
    const { camera, renderer, groupMatrix } = stateRef.current;

    if (!camera || !renderer) {
      return { x: 0, y: 0, visible: false };
    }

    try {
      const worldVector = new THREE.Vector3(worldPos.x, worldPos.y, worldPos.z);

      if (groupMatrix) {
        worldVector.applyMatrix4(groupMatrix);
      }

      const screenVector = worldVector.project(camera);

      const canvas = renderer.domElement;
      const rect = canvas.getBoundingClientRect();

      const x = (screenVector.x * 0.5 + 0.5) * rect.width;
      const y = (-screenVector.y * 0.5 + 0.5) * rect.height;

      const visible = screenVector.z < 1 && x > -200 && x < rect.width + 200 && y > -200 && y < rect.height + 200;

      return { x, y, visible, z: screenVector.z };
    } catch (e) {
      return { x: 0, y: 0, visible: false, z: 2 };
    }
  };

  const getOffsetPosition = (screenPos, activation) => {
    // Offset from node in direction away from screen center
    // This prevents label from overlapping the node

    const centerX = window.innerWidth / 2;
    const centerY = window.innerHeight / 2;

    const dx = screenPos.x - centerX;
    const dy = screenPos.y - centerY;
    const dist = Math.sqrt(dx * dx + dy * dy) || 1;

    // Normalize and apply offset
    const offsetX = (dx / dist) * OFFSET_FROM_NODE;
    const offsetY = (dy / dist) * OFFSET_FROM_NODE;

    return {
      x: screenPos.x + offsetX,
      y: screenPos.y + offsetY,
    };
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
        const { entityId, entity, lifecycleStart, smoothPos, isQuestion } = labelState;
        const now = Date.now();
        const ageMs = now - lifecycleStart;

        // Skip if not yet started appearing
        if (ageMs < 0) return null;

        const nodePos = stateRef.current.nodePositions[entityId];
        if (!nodePos) return null;

        const screenPos = worldToScreen(nodePos);
        if (!screenPos.visible) {
          // Hide if behind camera, but keep state for when it comes back
          return null;
        }

        const offsetPos = getOffsetPosition(screenPos, stateRef.current.currentActivation[entityId] || 0);

        // Smooth position with lerp (inertia)
        const newSmoothPos = {
          x: smoothPos.x + (offsetPos.x - smoothPos.x) * LERP_SMOOTHING,
          y: smoothPos.y + (offsetPos.y - smoothPos.y) * LERP_SMOOTHING,
        };

        // Update smooth position in state
        labelState.smoothPos = newSmoothPos;

        const opacity = getOpacity(ageMs, isQuestion);
        const color = TYPE_COLORS[entity.type] || '#06d4ff';

        // Questions get brighter glow
        const glow = isQuestion ? `0 0 20px ${color}40` : `0 0 8px ${color}20`;

        return (
          <div
            key={entityId}
            style={{
              position: 'fixed',
              left: `${newSmoothPos.x}px`,
              top: `${newSmoothPos.y}px`,
              transform: 'translate(-50%, -50%)',
              opacity: Math.max(0, Math.min(1, opacity)),
              transition: 'opacity 0.1s linear',
              pointerEvents: 'none',
              willChange: 'transform, opacity',
            }}
          >
            <div
              style={{
                padding: '8px 14px',
                background: 'rgba(15, 23, 42, 0.18)',
                backdropFilter: 'blur(10px)',
                border: `0.8px solid ${color}`,
                borderRadius: '16px',
                fontSize: '12px',
                fontWeight: '500',
                color: color,
                whiteSpace: 'nowrap',
                fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
                boxShadow: glow,
                textShadow: `0 0 3px ${color}30`,
                backdropFilter: 'blur(8px) saturate(180%)',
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
