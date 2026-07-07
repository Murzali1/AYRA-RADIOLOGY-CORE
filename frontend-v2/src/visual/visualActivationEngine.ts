/**
 * VISUAL ACTIVATION ENGINE
 *
 * Deterministic activation of visual nodes and edges based on clinical entities.
 * No randomness. No semantics. No guessing.
 *
 * Input: Array of clinical entity IDs (from parser)
 * Output: VisualActivationState with explicit node and edge activation levels
 */

import { VISUAL_NODES } from './visualNodeMap';
import { VISUAL_EDGES, EDGES_BY_SOURCE } from './visualEdgeMap';

export interface VisualActivationState {
  nodeActivation: Record<string, number>;
  edgeActivation: Record<string, number>;
  activeFindings: string[];
  activeDiagnoses: string[];
  activeQuestions: string[];
}

/**
 * MAIN ACTIVATION FUNCTION
 *
 * Takes a list of clinical entity IDs (from parser)
 * Returns deterministic activation state for the 3D sphere
 */
export function activateClinicalEntities(entityIds: string[]): VisualActivationState {
  const nodeActivation: Record<string, number> = {};
  const edgeActivation: Record<string, number> = {};
  const activeFindings: string[] = [];
  const activeDiagnoses: string[] = [];
  const activeQuestions: string[] = [];

  // Initialize all nodes to 0
  Object.keys(VISUAL_NODES).forEach(nodeId => {
    nodeActivation[nodeId] = 0;
  });

  // Initialize all edges to 0
  VISUAL_EDGES.forEach(edge => {
    edgeActivation[edge.id] = 0;
  });

  // Set primary activation for input entities
  entityIds.forEach(entityId => {
    if (!VISUAL_NODES[entityId]) {
      console.warn(`[ACTIVATION] Unknown entity: ${entityId}`);
      return;
    }

    const node = VISUAL_NODES[entityId];
    nodeActivation[entityId] = 1.0; // Input signal = maximum

    if (node.type === 'finding') {
      activeFindings.push(entityId);
    }
  });

  // CASCADE: Propagate activation through edges
  // Finding → Diagnosis edges
  entityIds.forEach(sourceId => {
    const outgoingEdges = EDGES_BY_SOURCE[sourceId] || [];

    outgoingEdges.forEach(edge => {
      // Activate target node with edge weight
      nodeActivation[edge.target] = Math.max(
        nodeActivation[edge.target],
        edge.weight
      );

      // Activate edge
      edgeActivation[edge.id] = edge.weight;

      // Track diagnosis activation
      const targetNode = VISUAL_NODES[edge.target];
      if (targetNode && targetNode.type === 'diagnosis') {
        activeDiagnoses.push(edge.target);
      }
    });
  });

  // Diagnosis → Question cascade
  activeDiagnoses.forEach(diagnosisId => {
    const outgoingEdges = EDGES_BY_SOURCE[diagnosisId] || [];

    outgoingEdges.forEach(edge => {
      // Activate question node with cascaded weight (80% of diagnosis weight)
      const cascadedWeight = nodeActivation[diagnosisId] * 0.8;
      nodeActivation[edge.target] = Math.max(
        nodeActivation[edge.target],
        cascadedWeight
      );

      // Activate edge with cascaded weight
      edgeActivation[edge.id] = cascadedWeight;

      // Track question activation
      const targetNode = VISUAL_NODES[edge.target];
      if (targetNode && targetNode.type === 'question') {
        activeQuestions.push(edge.target);
      }
    });
  });

  // Remove duplicates
  const uniqueFindings = Array.from(new Set(activeFindings));
  const uniqueDiagnoses = Array.from(new Set(activeDiagnoses));
  const uniqueQuestions = Array.from(new Set(activeQuestions));

  console.log('[ACTIVATION] State computed:', {
    inputEntities: entityIds,
    activeFindings: uniqueFindings,
    activeDiagnoses: uniqueDiagnoses,
    activeQuestions: uniqueQuestions,
    totalActivatedNodes: Object.values(nodeActivation).filter(v => v > 0).length,
  });

  return {
    nodeActivation,
    edgeActivation,
    activeFindings: uniqueFindings,
    activeDiagnoses: uniqueDiagnoses,
    activeQuestions: uniqueQuestions,
  };
}
