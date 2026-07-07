import React, { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';

export default function EntityLabels() {
  const [labels, setLabels] = useState([]);
  const cameraRef = useRef(null);
  const rendererRef = useRef(null);
  const nodePositionsRef = useRef({});
  const activatedNodePositionsRef = useRef({}); // 3D positions of currently activated red nodes

  // Listen for camera/renderer updates from CognitiveCore
  useEffect(() => {
    const handleCameraUpdate = (e) => {
      cameraRef.current = e.detail?.camera;
      rendererRef.current = e.detail?.renderer;
      nodePositionsRef.current = e.detail?.nodePositions || {};
      activatedNodePositionsRef.current = e.detail?.activatedNodePositions || {};
    };

    window.addEventListener('cognitiveStateUpdate', handleCameraUpdate);
    return () => window.removeEventListener('cognitiveStateUpdate', handleCameraUpdate);
  }, []);

  // Listen for entity activation from CognitiveCore - both via event and window state
  useEffect(() => {
    const handleEntitiesActivated = (e) => {
      const entityIds = e.detail?.entities || [];
      console.log('[ENTITY-LABELS] entitiesActivated event received:', entityIds);
      processEntityIds(entityIds);
    };

    const processEntityIds = (entityIds) => {
      if (!entityIds || entityIds.length === 0) {
        console.log('[ENTITY-LABELS] processEntityIds: empty entityIds');
        return;
      }

      console.log('[ENTITY-LABELS] Processing entities:', entityIds);

      const newLabels = entityIds.map((entityId) => {
        const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
        console.log(`[ENTITY-LABELS] Looking up entity ${entityId}:`, entity ? entity.label : 'NOT FOUND');
        if (!entity) return null;

        return {
          id: `${entityId}-${Date.now()}`,
          entityId,
          label: entity.label,
          createdAt: Date.now(),
        };
      }).filter(Boolean);

      console.log('[ENTITY-LABELS] Created labels:', newLabels.length);
      if (newLabels.length === 0) return;
      setLabels(prev => {
        console.log('[ENTITY-LABELS] Adding labels, new total:', prev.length + newLabels.length);
        return [...prev, ...newLabels];
      });
    };

    console.log('[ENTITY-LABELS] Mounting, adding event listener');
    // Listen for event
    window.addEventListener('entitiesActivated', handleEntitiesActivated);

    // Also check window state periodically as fallback
    const checkWindowState = setInterval(() => {
      if (window.__activatedEntityIds && window.__activatedEntityIds.length > 0) {
        const lastTimestamp = window.__lastProcessedActivationTimestamp || 0;
        if ((window.__activationTimestamp || 0) > lastTimestamp) {
          console.log('[ENTITY-LABELS] Window state check: found entities:', window.__activatedEntityIds);
          processEntityIds(window.__activatedEntityIds);
          window.__lastProcessedActivationTimestamp = window.__activationTimestamp;
        }
      }
    }, 100);

    return () => {
      window.removeEventListener('entitiesActivated', handleEntitiesActivated);
      clearInterval(checkWindowState);
    };
  }, []);

  // Cleanup old labels after 20 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      setLabels(prev =>
        prev.filter(label => Date.now() - label.createdAt < 20000)
      );
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const getScreenPosition = (entityId) => {
    if (!cameraRef.current || !rendererRef.current) return null;

    // Use activated node position if available (updated every frame)
    // Otherwise fall back to static node position
    const pos = activatedNodePositionsRef.current[entityId] || nodePositionsRef.current[entityId];
    if (!pos) return null;

    const worldPos = new THREE.Vector3(pos.x, pos.y, pos.z);
    const canvas = rendererRef.current.domElement;

    worldPos.project(cameraRef.current);

    const screenX = (worldPos.x * canvas.clientWidth) / 2 + canvas.clientWidth / 2;
    const screenY = -(worldPos.y * canvas.clientHeight) / 2 + canvas.clientHeight / 2;

    return { x: screenX, y: screenY };
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      width: '100%',
      height: '100%',
      pointerEvents: 'none',
      zIndex: 1000,
    }}>
      {/* Debug: show window state */}
      <div style={{
        position: 'fixed',
        top: '10px',
        right: '10px',
        fontSize: '8px',
        padding: '4px 8px',
        background: labels.length > 0 ? 'rgba(34, 197, 94, 0.6)' : 'rgba(107, 114, 128, 0.3)',
        borderRadius: '4px',
        color: '#fff',
        fontFamily: 'monospace',
        maxWidth: '350px',
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word',
      }}>
        Labels: {labels.length}
        <br />
        Demo: {window.__demoButtonsClickCount || 0}
        <br />
        Text: {window.__textInputAnalyzeCount || 0}
        <br />
        Mouse: {window.__textInputMouseDown ? 'YES' : 'NO'}
        <br />
        Core: {window.__coreHandledUpdate ? 'YES' : 'NO'}
        <br />
        Ent: {window.__activatedEntityIds ? window.__activatedEntityIds.length : 0}
        {window.__lastDemoPhraseText && (
          <>
            <br />
            Button: "{window.__lastDemoPhraseText.substring(0, 30)}"
          </>
        )}
        {window.__activatedEntityIds && window.__activatedEntityIds.length > 0 && (
          <>
            <br />
            Entities: {window.__activatedEntityIds.join(', ')}
          </>
        )}
      </div>

      {labels.map((label) => {
        const age = Date.now() - label.createdAt;
        const screenPos = getScreenPosition(label.entityId);

        if (!screenPos) return null;

        // Fade in (first 500ms), stay, fade out (last 500ms)
        let opacity = 1;
        if (age < 500) {
          opacity = age / 500;
        } else if (age > 19500) {
          opacity = Math.max(0, (20000 - age) / 500);
        }

        return (
          <div
            key={label.id}
            style={{
              position: 'fixed',
              top: `${screenPos.y}px`,
              left: `${screenPos.x}px`,
              transform: 'translate(-50%, -50%)',
              opacity,
              pointerEvents: 'none',
            }}
          >
            {/* iOS Glassmorphism popup card */}
            <div
              style={{
                padding: '8px 14px',
                background: 'rgba(59, 130, 246, 0.3)',
                backdropFilter: 'blur(15px)',
                borderRadius: '10px',
                border: '1px solid rgba(59, 130, 246, 0.5)',
                fontSize: '12px',
                fontWeight: '500',
                color: '#e0e7ff',
                whiteSpace: 'nowrap',
                fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
              }}
            >
              {label.label}
            </div>
          </div>
        );
      })}
    </div>
  );
}
