/**
 * CORE STATE — Official Contract Between Cognitive Core and Visualization
 *
 * This is NOT a reconstruction of thinking.
 * This is the core's EXPLICIT STATE at a moment in time.
 *
 * The core KNOWS all of these fields.
 * The adapter DOES NOT invent any of them.
 * The adapter DOES NOT reconstruct any of them.
 *
 * PRINCIPLE:
 * Core thinks → Core publishes CoreState → Adapter transforms format → Sphere visualizes
 *
 * NOT:
 * Core thinks opaquely → Adapter tries to guess what core was thinking
 */

export interface ReasoningTraceEvent {
  // What happened in the core's thinking
  event:
    | 'differential_primary'
    | 'differential_alternative'
    | 'syndrome_detected'
    | 'question_selected'
    | 'location_identified'
    | 'guardian_blocked_diagnosis'
    | 'guardian_upgraded_priority'
    | 'diagnostic_lock_acquired';

  // Which entity this event involves
  entityId?: string;

  // When this event occurred (relative to reasoning start)
  sequenceIndex?: number;

  // Additional context specific to this event
  data?: {
    target_feature?: string;
    question?: string;
    priority?: string;
    reason?: string;
    confidence?: number;
    [key: string]: any;
  };
}

export interface ActiveEdge {
  // Which entities are connected
  source: string;
  target: string;

  // Type of relationship
  type: 'supports' | 'conflicts' | 'suggests' | 'alternative' | 'excludes';

  // Why this edge exists (core's reasoning)
  reason?: string;
}

export interface CoreState {
  /**
   * ACTIVE ENTITIES
   * All entities the core is currently reasoning about.
   * These are the nodes that should be visible in the sphere.
   */
  activeEntityIds: string[];

  /**
   * FOCAL ENTITIES
   * The entities the core has decided are most relevant RIGHT NOW.
   * Usually the primary diagnosis or most likely pattern.
   * Visualized with high brightness/opacity.
   */
  focalEntityIds: string[];

  /**
   * REJECTED ENTITIES
   * Entities the core explicitly ruled out or downgraded.
   * NOT in activeEntityIds (they're rejected, not active).
   * Optionally visualized as fading nodes to show reasoning.
   */
  rejectedEntityIds: string[];

  /**
   * ACTIVE EDGES
   * Relationships the core identified between active entities.
   * NOT inferred by adapter.
   * NOT reconstructed from supporting_findings.
   * Explicitly computed by the core.
   */
  activeEdges: ActiveEdge[];

  /**
   * REASONING TRACE
   * Complete history of what the core thought.
   * Shows the sequence of decisions.
   * NOT reconstructed by adapter.
   * Published by the core as it reasons.
   */
  reasoningTrace: ReasoningTraceEvent[];

  /**
   * NEXT QUESTION
   * What the core decided to ask next.
   */
  selectedQuestion?: {
    entityId: string; // Usually "q_<feature_name>"
    targetFeature: string; // e.g., "traction_bronchiectasis"
    question: string; // Physician-facing question
    priority: 'critical' | 'high' | 'medium' | 'low';
    reason?: string; // Why this question?
  };

  /**
   * GUARDIAN EVENTS
   * Safety guardrails that fired during reasoning.
   * Not part of normal thinking, but part of complete state.
   */
  guardianEvents: Array<{
    type:
      | 'diagnosis_blocked'
      | 'diagnosis_upgraded'
      | 'unsafe_finding_detected'
      | 'premature_completion_prevented';
    entityId?: string;
    reason: string;
  }>;

  /**
   * METADATA
   * Core's self-assessment of current reasoning state.
   */
  metadata: {
    totalFindingsCount: number;
    activeSyndromeCount: number;
    alternativeDiagnosesCount: number;
    confidenceInPrimary?: number; // 0-1
    confidenceInAlternatives?: number; // 0-1
  };
}

/**
 * ADAPTER OUTPUT
 * Format optimized for sphere visualization.
 * Derived entirely from CoreState.
 * No independent thinking.
 */
export interface VisualState {
  // Nodes to render
  activeNodes: Array<{
    entityId: string;
    isFocal: boolean;
    isRejected: boolean;
  }>;

  // Edges to render
  edges: Array<{
    source: string;
    target: string;
    type: string;
  }>;

  // Question to render
  question?: {
    entityId: string;
    targetFeature: string;
    birthDelayMs: number;
  };

  // Reasoning timeline for debug overlay
  reasoningTimeline: ReasoningTraceEvent[];

  // Safety alerts
  guardianAlerts: Array<{
    type: string;
    message: string;
  }>;
}
