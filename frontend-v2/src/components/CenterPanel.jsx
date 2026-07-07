import React, { Suspense } from 'react';
import { Canvas } from '@react-three/fiber';
import CognitiveCore from './CognitiveCore';
import GraphInspector from './GraphInspector';
import ProofModeValidator from './ProofModeValidator';
import NodeLabelsOverlay from './NodeLabelsOverlay';

export default function CenterPanel() {
  return (
    <div className="ayra-center-panel">
      <Suspense fallback={<div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <span style={{ color: '#94a3b8' }}>Инициализация AYRA...</span>
      </div>}>
        <Canvas
          dpr={[1, 2]}
          gl={{ antialias: true, alpha: false }}
          style={{ width: '100%', height: '100%' }}
        >
          <CognitiveCore />
        </Canvas>
        <GraphInspector />
        <ProofModeValidator />
        <NodeLabelsOverlay />
      </Suspense>
      <div style={{
        padding: '12px',
        background: 'rgba(2, 6, 23, 0.8)',
        borderTop: '1px solid rgba(148, 163, 184, 0.1)',
        fontSize: '11px',
        color: '#94a3b8',
        textAlign: 'center',
      }}>
        Состояние: инициализация...
      </div>
    </div>
  );
}
