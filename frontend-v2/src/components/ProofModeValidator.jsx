import React, { useState, useEffect } from 'react';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';
import { UNIVERSAL_EDGE_REGISTRY } from '../visual/universalEdgeRegistry';

export default function ProofModeValidator() {
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [nodePositionsRef, setNodePositionsRef] = useState(null);
  const [lastValidation, setLastValidation] = useState(null);

  useEffect(() => {
    const handleSelectNode = (e) => {
      setSelectedNodeId(e.detail.entityId);
      setNodePositionsRef(e.detail.nodePositionsRef);
    };

    window.addEventListener('proofModeSelectNode', handleSelectNode);
    return () => window.removeEventListener('proofModeSelectNode', handleSelectNode);
  }, []);

  const validateVisibleEdges = () => {
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('🔍 VALIDATING EDGE VISIBILITY');
    console.log('════════════════════════════════════════════════════════════\n');

    if (!selectedNodeId) {
      console.log('❌ No node selected\n');
      setLastValidation({ violations: 0, edges: [] });
      return false;
    }

    let violations = 0;
    const validatedEdges = [];

    // Find all edges connected to selected node
    for (const edge of UNIVERSAL_EDGE_REGISTRY) {
      if (edge.source !== selectedNodeId && edge.target !== selectedNodeId) {
        continue;
      }

      const sourceEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.source];
      const targetEntity = UNIVERSAL_ENTITY_REGISTRY.byId[edge.target];

      if (!sourceEntity || !targetEntity) {
        console.error(`❌ EDGE ENDPOINT VIOLATION: ${edge.id}`);
        console.error(`   Source: ${edge.source} - ${sourceEntity ? 'OK' : 'NOT IN REGISTRY'}`);
        console.error(`   Target: ${edge.target} - ${targetEntity ? 'OK' : 'NOT IN REGISTRY'}`);
        violations++;
        continue;
      }

      const sourcePos = nodePositionsRef.current?.[edge.source];
      const targetPos = nodePositionsRef.current?.[edge.target];

      const sourceValid = sourcePos && !isNaN(sourcePos.x) && !isNaN(sourcePos.y) && !isNaN(sourcePos.z);
      const targetValid = targetPos && !isNaN(targetPos.x) && !isNaN(targetPos.y) && !isNaN(targetPos.z);

      if (!sourceValid || !targetValid) {
        console.error(`❌ EDGE COORDINATE VIOLATION: ${edge.id}`);
        console.error(`   Source: ${edge.source} - Pos: [${sourcePos?.x}, ${sourcePos?.y}, ${sourcePos?.z}]`);
        console.error(`   Target: ${edge.target} - Pos: [${targetPos?.x}, ${targetPos?.y}, ${targetPos?.z}]`);
        violations++;
        continue;
      }

      console.log(`✅ ${edge.id}`);
      console.log(`   ${sourceEntity.id} (${sourceEntity.index}) @ [${sourcePos.x.toFixed(1)}, ${sourcePos.y.toFixed(1)}, ${sourcePos.z.toFixed(1)}]`);
      console.log(`   → ${targetEntity.id} (${targetEntity.index}) @ [${targetPos.x.toFixed(1)}, ${targetPos.y.toFixed(1)}, ${targetPos.z.toFixed(1)}]`);

      validatedEdges.push({ edge, sourceEntity, targetEntity, sourcePos, targetPos });
    }

    console.log(`\n${violations === 0 ? '✅' : '❌'} RESULT: ${violations} violations out of ${validatedEdges.length} edges\n`);
    console.log('════════════════════════════════════════════════════════════\n');

    setLastValidation({ violations, edges: validatedEdges });
    return violations === 0;
  };

  return (
    <div style={{
      position: 'fixed',
      bottom: 10,
      left: 10,
      background: 'rgba(10, 20, 40, 0.95)',
      border: '2px solid #06d4ff',
      borderRadius: '8px',
      padding: '12px',
      fontFamily: 'monospace',
      fontSize: '11px',
      color: '#e0e7ff',
      zIndex: 5000,
      maxWidth: '300px',
    }}>
      <div style={{ marginBottom: '10px', fontWeight: 600, color: '#06d4ff' }}>
        🔍 PROOF MODE VALIDATOR
      </div>

      {selectedNodeId && (
        <div style={{ marginBottom: '10px', color: '#a0aec0' }}>
          Selected: <span style={{ color: '#06d4ff' }}>{selectedNodeId}</span>
        </div>
      )}

      <button
        onClick={validateVisibleEdges}
        style={{
          width: '100%',
          padding: '8px',
          background: 'linear-gradient(90deg, #06d4ff, #3b82f6)',
          color: '#000',
          border: 'none',
          borderRadius: '4px',
          cursor: 'pointer',
          fontWeight: 600,
          fontSize: '11px',
          marginBottom: '8px',
        }}
      >
        Validate Visible Edges
      </button>

      {lastValidation && (
        <div style={{
          padding: '8px',
          background: lastValidation.violations === 0 ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
          border: `1px solid ${lastValidation.violations === 0 ? '#22c55e' : '#ef4444'}`,
          borderRadius: '4px',
          marginTop: '8px',
          color: lastValidation.violations === 0 ? '#22c55e' : '#ef4444',
        }}>
          {lastValidation.violations === 0 ? '✅ ALL EDGES VALID' : `❌ ${lastValidation.violations} VIOLATIONS`}
          <div style={{ fontSize: '10px', marginTop: '4px', color: '#a0aec0' }}>
            {lastValidation.edges.length} edges checked
          </div>
        </div>
      )}
    </div>
  );
}
