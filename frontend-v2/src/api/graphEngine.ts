/**
 * Graph Engine API Client
 *
 * Unified API client for all /api/graph/* endpoints.
 * Handles communication with the new graph-based reasoning engine (Alpha).
 *
 * Pure wrapper - no business logic here.
 */

const API_BASE = 'http://localhost:8000';
const GRAPH_PREFIX = `${API_BASE}/api/graph`;

// ===== Types =====

export interface DiagnosisState {
  diagnosis_id: string;
  activation: number;
  rank: number;
  supporting_paths: number;
  opposing_paths: number;
  competing?: Array<{ id: string; activation: number }>;
}

export interface QuestionState {
  question_id: string;
  activation: number;
  rank: number;
}

export interface GraphReasoningState {
  tick_count: number;
  delta: number;
  diagnoses: DiagnosisState[];
  next_questions: QuestionStateResponse[];
  dev_mode?: boolean;
  debug_info?: Record<string, any>;
}

export interface QuestionStateResponse {
  question_id: string;
  activation: number;
  rank: number;
}

export interface GraphEngineError {
  status: 'error';
  detail: string;
}

export type GraphEngineResponse<T> = T | GraphEngineError;

// ===== API Methods =====

/**
 * Initialize graph engine for a new case.
 * Idempotent - safe to call multiple times.
 */
export async function initializeGraph(): Promise<{
  status: string;
  data: { status: string; nodes: number; edges: number };
}> {
  const response = await fetch(`${GRAPH_PREFIX}/initialize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    throw new Error(`Initialize failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Inject a finding into the graph.
 * Finding is activated as evidence, graph converges.
 *
 * @param finding_id - Finding identifier (e.g., 'ground_glass', 'consolidation')
 * @param is_present - Whether finding is present (YES=true, NO=false)
 */
export async function injectFinding(
  finding_id: string,
  is_present: boolean = true
): Promise<{
  status: string;
  converged: boolean;
  ticks: number;
  delta: number;
  state: { state: GraphReasoningState };
}> {
  const response = await fetch(`${GRAPH_PREFIX}/inject-finding`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ finding_id, is_present }),
  });

  if (!response.ok) {
    throw new Error(`Inject finding failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Answer a discriminator question.
 * Updates graph based on answer (YES/NO/UNCERTAIN).
 *
 * @param question_id - Question identifier
 * @param answer - One of: 'YES', 'NO', 'UNCERTAIN'
 */
export async function answerQuestion(
  question_id: string,
  answer: 'YES' | 'NO' | 'UNCERTAIN'
): Promise<{
  status: string;
  converged: boolean;
  ticks: number;
  delta: number;
  state: { state: GraphReasoningState };
}> {
  const response = await fetch(`${GRAPH_PREFIX}/answer-question`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ discriminator_id: question_id, answer }),
  });

  if (!response.ok) {
    throw new Error(`Answer question failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Get current graph state without modification.
 */
export async function getState(devMode: boolean = false): Promise<{
  status: string;
  state: { state: GraphReasoningState };
  dev_mode: boolean;
}> {
  const url = new URL(`${GRAPH_PREFIX}/state`);
  url.searchParams.append('dev_mode', String(devMode));

  const response = await fetch(url.toString());

  if (!response.ok) {
    throw new Error(`Get state failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Get pure graph-based explanation for why a question was selected.
 *
 * Returns only graph data - no medical interpretation.
 */
export async function explainQuestion(questionId: string): Promise<{
  status: string;
  question_id: string;
  top_active_diagnoses: string[];
  explanation: {
    question_node: string;
    activation: number;
    message: string;
  };
}> {
  const response = await fetch(`${GRAPH_PREFIX}/why/${questionId}`);

  if (!response.ok) {
    throw new Error(`Explain question failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Reset graph to initial state.
 * Use this to start a new case.
 */
export async function resetGraph(): Promise<{
  status: string;
  message: string;
}> {
  const response = await fetch(`${GRAPH_PREFIX}/reset`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    throw new Error(`Reset failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Check graph engine health.
 */
export async function healthCheck(): Promise<{
  status: string;
  graph_loaded: boolean;
  nodes: number;
  edges: number;
}> {
  const response = await fetch(`${GRAPH_PREFIX}/health`);

  if (!response.ok) {
    throw new Error(`Health check failed: ${response.status}`);
  }

  return response.json();
}

/**
 * Get full graph state with debug info (dev mode only).
 */
export async function debugState(): Promise<{
  status: string;
  state: GraphReasoningState;
  raw_activations: Record<string, number>;
  graph_info: {
    total_nodes: number;
    total_edges: number;
    adjacency_size: number;
  };
}> {
  const response = await fetch(`${GRAPH_PREFIX}/debug/state`);

  if (!response.ok) {
    throw new Error(`Debug state failed: ${response.status}`);
  }

  return response.json();
}

// ===== Error Handling =====

export function isGraphError(obj: any): obj is GraphEngineError {
  return obj && typeof obj === 'object' && obj.status === 'error';
}

export function getErrorMessage(error: any): string {
  if (isGraphError(error)) {
    return error.detail;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'Unknown error';
}

// ===== Utilities =====

/**
 * Format diagnosis name from snake_case to Title Case.
 */
export function formatDiagnosisName(id: string): string {
  return id
    .split('_')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

/**
 * Get color for activation level (green → yellow → red).
 */
export function getActivationColor(activation: number): string {
  if (activation < 0.2) return '#999999'; // Gray - inactive
  if (activation < 0.4) return '#ff9999'; // Red
  if (activation < 0.6) return '#ffcc99'; // Orange
  if (activation < 0.8) return '#99cc99'; // Yellow-green
  return '#66cc66'; // Green
}

/**
 * Map discriminator IDs to human-readable questions.
 */
export const discriminatorQuestions: Record<string, string> = {
  'air_bronchogram': 'Is air bronchogram present?',
  'reverse_halo': 'Is there a reverse halo sign?',
  'cavitation': 'Is there cavitation?',
  'pleural_effusion': 'Is pleural effusion present?',
  'volume_loss': 'Is there volume loss?',
  'wedge_shaped_distribution': 'Is the distribution wedge-shaped?',
  'crazy_paving': 'Is there crazy paving pattern?',
  'air_trapping': 'Is air trapping present?',
  'mosaic_attenuation': 'Is mosaic attenuation visible?',
  'centrilobular_nodules': 'Are there centrilobular nodules?',
  'subpleural_sparing': 'Is there subpleural sparing?',
  'cardiomegaly': 'Is there cardiomegaly?',
  'peripheral_distribution': 'Is the distribution peripheral?',
};

/**
 * Get question text for a discriminator.
 */
export function getQuestionText(discriminatorId: string): string {
  return (
    discriminatorQuestions[discriminatorId] ||
    `Is ${formatDiagnosisName(discriminatorId)} present?`
  );
}
