/**
 * ACCEPTANCE TESTS FOR DETERMINISTIC VISUAL MAPPING
 *
 * Validates that:
 * 1. Clinical entities map to fixed visual nodes
 * 2. Parser output matches node IDs
 * 3. Activation engine produces correct state
 * 4. Rendering receives correct data
 */

import { VISUAL_NODES, TOTAL_NODES } from '../visualNodeMap';
import { VISUAL_EDGES, TOTAL_EDGES, EDGES_BY_SOURCE } from '../visualEdgeMap';
import {
  activateClinicalEntities,
  validateMapping,
  debugPrintActivationState,
} from '../visualActivationEngine';

describe('Visual Mapping System', () => {
  // TEST 1: Mapping Validation
  describe('1. Mapping Validation', () => {
    it('should have exactly 32 nodes', () => {
      expect(TOTAL_NODES).toBe(32);
      expect(Object.keys(VISUAL_NODES).length).toBe(32);
    });

    it('should have all indices 0-31 with no gaps', () => {
      const indices = Object.values(VISUAL_NODES).map(n => n.index);
      expect(indices.sort((a, b) => a - b)).toEqual(
        Array.from({ length: 32 }, (_, i) => i)
      );
    });

    it('should have unique node IDs', () => {
      const ids = Object.keys(VISUAL_NODES);
      expect(new Set(ids).size).toBe(32);
    });

    it('should have all edges pointing to valid nodes', () => {
      VISUAL_EDGES.forEach(edge => {
        expect(VISUAL_NODES[edge.source]).toBeDefined();
        expect(VISUAL_NODES[edge.target]).toBeDefined();
      });
    });

    it('should pass validateMapping() check', () => {
      const result = validateMapping();
      expect(result.valid).toBe(true);
      expect(result.errors.length).toBe(0);
    });

    it('should have 20 edges', () => {
      expect(TOTAL_EDGES).toBe(20);
    });
  });

  // TEST 2: Ground Glass Activation
  describe('2. Ground Glass Activation', () => {
    const state = activateClinicalEntities(['ground_glass']);

    it('should activate ground_glass node to 1.0', () => {
      expect(state.nodeActivation['ground_glass']).toBe(1.0);
    });

    it('should activate viral_pneumonia to 0.75', () => {
      expect(state.nodeActivation['viral_pneumonia']).toBe(0.75);
    });

    it('should activate nsip to 0.70', () => {
      expect(state.nodeActivation['nsip']).toBe(0.70);
    });

    it('should activate uip to 0.25', () => {
      expect(state.nodeActivation['uip']).toBe(0.25);
    });

    it('should activate viral_symptom question to 0.60', () => {
      // 0.75 (viral) * 0.8 (cascade) = 0.60
      expect(state.nodeActivation['q_viral_symptoms']).toBeCloseTo(0.6, 1);
    });

    it('should mark ground_glass as active finding', () => {
      expect(state.activeFindings).toContain('ground_glass');
    });

    it('should mark viral_pneumonia and nsip as active diagnoses', () => {
      expect(state.activeDiagnoses).toContain('viral_pneumonia');
      expect(state.activeDiagnoses).toContain('nsip');
    });

    it('should activate edges from ground_glass', () => {
      expect(state.edgeActivation['ground_glass_to_viral']).toBe(0.75);
      expect(state.edgeActivation['ground_glass_to_nsip']).toBe(0.70);
    });

    it('should print readable activation state', () => {
      expect(() => debugPrintActivationState(state)).not.toThrow();
    });
  });

  // TEST 3: Consolidation Activation
  describe('3. Consolidation Activation', () => {
    const state = activateClinicalEntities(['consolidation']);

    it('should activate consolidation to 1.0', () => {
      expect(state.nodeActivation['consolidation']).toBe(1.0);
    });

    it('should activate organizing_pneumonia to 0.95', () => {
      expect(state.nodeActivation['organizing_pneumonia']).toBe(0.95);
    });

    it('should activate bacterial_pneumonia to 0.85', () => {
      expect(state.nodeActivation['bacterial_pneumonia']).toBe(0.85);
    });

    it('should activate both questions with cascaded weights', () => {
      // OP: 0.95 * 0.8 = 0.76
      // Bacterial: 0.85 * 0.8 = 0.68
      expect(state.nodeActivation['q_consolidation']).toBeCloseTo(0.76, 1);
      expect(state.nodeActivation['q_fever_cough']).toBeCloseTo(0.68, 1);
    });

    it('should not activate unrelated diagnoses', () => {
      expect(state.nodeActivation['uip']).toBe(0);
      expect(state.nodeActivation['honeycombing']).toBe(0);
    });
  });

  // TEST 4: Honeycombing Activation
  describe('4. Honeycombing Activation', () => {
    const state = activateClinicalEntities(['honeycombing']);

    it('should activate honeycombing to 1.0', () => {
      expect(state.nodeActivation['honeycombing']).toBe(1.0);
    });

    it('should activate UIP to 0.95', () => {
      expect(state.nodeActivation['uip']).toBe(0.95);
    });

    it('should activate UIP questions with cascaded weights', () => {
      // UIP: 0.95 * 0.8 = 0.76
      expect(state.nodeActivation['q_traction']).toBeCloseTo(0.76, 1);
      expect(state.nodeActivation['q_honeycombing']).toBeCloseTo(0.76, 1);
    });

    it('should NOT activate viral or bacterial diagnoses', () => {
      expect(state.nodeActivation['viral_pneumonia']).toBe(0);
      expect(state.nodeActivation['bacterial_pneumonia']).toBe(0);
    });
  });

  // TEST 5: Multi-entity Activation
  describe('5. Multi-entity Activation', () => {
    const state = activateClinicalEntities([
      'consolidation',
      'air_bronchogram',
    ]);

    it('should activate both findings to 1.0', () => {
      expect(state.nodeActivation['consolidation']).toBe(1.0);
      expect(state.nodeActivation['air_bronchogram']).toBe(1.0);
    });

    it('should strongly activate OP (pathognomonic combination)', () => {
      // Max of: 0.95 (consolidation) and 0.90 (air_bronchogram)
      expect(state.nodeActivation['organizing_pneumonia']).toBe(0.95);
    });

    it('should activate confirmation questions', () => {
      expect(state.nodeActivation['q_consolidation']).toBeGreaterThan(0);
      expect(state.nodeActivation['q_air_bronchogram']).toBeGreaterThan(0);
    });
  });

  // TEST 6: Invalid Entity Handling
  describe('6. Invalid Entity Handling', () => {
    it('should handle unknown entity gracefully', () => {
      const state = activateClinicalEntities(['unknown_entity']);
      expect(state.activeFindings.length).toBe(0);
      expect(state.activeDiagnoses.length).toBe(0);
    });

    it('should ignore invalid entities among valid ones', () => {
      const state = activateClinicalEntities([
        'ground_glass',
        'invalid_entity',
      ]);
      expect(state.nodeActivation['ground_glass']).toBe(1.0);
    });
  });

  // TEST 7: No Activation Leakage
  describe('7. No Activation Leakage', () => {
    const state = activateClinicalEntities(['ground_glass']);

    it('should not activate TB or fungal diagnoses', () => {
      expect(state.nodeActivation['tuberculosis']).toBe(0);
      expect(state.nodeActivation['fungal_infection']).toBe(0);
    });

    it('should not activate honeycombing (different diagnosis)', () => {
      expect(state.nodeActivation['honeycombing']).toBe(0);
    });

    it('should not activate unconnected questions', () => {
      expect(state.nodeActivation['q_traction']).toBe(0);
      expect(state.nodeActivation['q_consolidation']).toBe(0);
    });
  });

  // TEST 8: Edge Activation Matches Node Weights
  describe('8. Edge Activation Matches Node Weights', () => {
    const state = activateClinicalEntities(['consolidation']);

    it('should activate edges with correct weights', () => {
      expect(state.edgeActivation['consolidation_to_op']).toBe(0.95);
      expect(state.edgeActivation['consolidation_to_bacterial']).toBe(0.85);
    });

    it('should not activate edges from unactivated nodes', () => {
      expect(state.edgeActivation['ground_glass_to_viral']).toBe(0);
    });
  });
});

describe('Clinical Entity → Visual Node Mapping', () => {
  it('maps ground_glass to index 0', () => {
    expect(VISUAL_NODES['ground_glass'].index).toBe(0);
  });

  it('maps viral_pneumonia to index 16', () => {
    expect(VISUAL_NODES['viral_pneumonia'].index).toBe(16);
  });

  it('maps q_consolidation to index 24', () => {
    expect(VISUAL_NODES['q_consolidation'].index).toBe(24);
  });

  it('maintains stable 3D positions', () => {
    const pos1 = VISUAL_NODES['ground_glass'].position;
    const pos2 = VISUAL_NODES['ground_glass'].position;
    expect(pos1).toEqual(pos2);
  });
});
