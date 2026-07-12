"""
Cognitive Session

Manages the lifecycle of cognitive reasoning for a single case.

Architecture:
    CognitiveSession (lifecycle management, temporal state)
        ├─ ActivationHistory (event recording)
        ├─ NodeActivationState[] (temporary activation per node)
        └─ UniversalGraphEngine (existing mathematical engine)
            └─ GraphState (existing permanent graph)
"""

from typing import Dict, List, Optional, Any
import uuid
from datetime import datetime

from .types import (
    NodeActivationState,
    NodeType,
    KnowledgeNode,
    CognitiveSessionConfig,
    CognitiveSessionMetadata,
    SessionState,
    ActivationEvidence,
    ActivationEventType,
    ReasoningStep,
    ContextFact,
    ContextRule,
    ContextEngineConfig,
    ContradictionRule,
    ContradictionDetectorConfig,
    ContradictionReport,
    ContradictionStatus,
    CheckGeneratorConfig,
    CheckEffectPreview,
    DetectedContradiction,
    CognitiveCheck,
    CheckStatus,
    ConceptResolutionEvaluation,
    PatternDefinition,
    PatternEngineConfig,
    PatternEvaluation,
    ConceptDefinition,
    ConceptEngineConfig,
    ConceptEvaluation,
    SessionEvidenceState,
    EvidencePolarity,
    ConceptReevaluationResult,
    ConceptContradictionRefreshResult,
    ConceptCheckRefreshResult,
    EffectiveEvidenceState,
    EffectiveEvidenceSource,
    PatternReevaluationResult,
    ReactiveReasoningStepResult,
    ReasoningDecisionType,
    ReasoningDecisionConfig,
    ReasoningDecision,
    HypothesisStatus,
    HypothesisEngineConfig,
    HypothesisEvaluation,
    DifferentialRankingConfig,
    DifferentialCandidate,
    DifferentialEvaluation,
    DiagnosticSummaryStatus,
    DiagnosticRecommendedAction,
    DiagnosticSummaryConfig,
    DiagnosticReasoningSummary,
    OrchestratorNextAction,
    DiagnosticOrchestratorResult,
)
from .activation_history import ActivationHistory
from .context_engine import ContextEngine
from .contradiction_detector import ContradictionDetector
from .check_generator import CheckGenerator
from .pattern_engine import PatternEngine
from .concept_engine import ConceptEngine
from .concept_contradiction_detector import (
    ConceptContradictionDetector,
    ConceptContradictionDetectorConfig,
)
from .concept_check_generator import (
    ConceptCheckGenerator,
    ConceptCheckGeneratorConfig,
)
from .concept_effect_preview import ConceptEffectPreviewer
from .working_memory import WorkingMemory, CurrentFocus, FocusType
from .effective_evidence_resolver import EffectiveEvidenceResolverConfig


class CognitiveSession:
    """
    Manages temporary activation state for one diagnostic case.

    Does NOT modify existing GraphState or UniversalGraphEngine.
    Works in "observe-only" mode: watches existing engine, records history,
    explains reasoning, but does not change calculations.

    Lifecycle:
    1. __init__ — create session
    2. initialize_nodes() — set up tracking
    3. step() — record iteration state
    4. finalize() — complete and return results
    """

    def __init__(
        self,
        case_id: str,
        knowledge_nodes: Optional[Dict[str, KnowledgeNode]] = None,
        config: Optional[CognitiveSessionConfig] = None,
        graph_metadata: Optional[Dict] = None,
    ):
        """
        Create new cognitive session.

        Args:
            case_id: Unique case identifier
            knowledge_nodes: Map of node_id → KnowledgeNode (for future use)
            config: Session configuration
            graph_metadata: Metadata about the knowledge graph
        """
        self.session_id = str(uuid.uuid4())
        self.case_id = case_id
        self.knowledge_nodes = knowledge_nodes or {}
        self.graph_metadata = graph_metadata or {}

        # Configuration
        self.config = config or CognitiveSessionConfig()

        # Phase 3D: Concept resolution configuration
        self.concept_resolution_apply_threshold: float = 0.7

        # Temporary activation state
        self.activations: Dict[str, NodeActivationState] = {}

        # History tracking
        self.history = ActivationHistory(
            case_id,
            max_events=self.config.max_history_events,
        )

        # Context engine (Phase 2A)
        context_config = ContextEngineConfig()
        self.context_engine = ContextEngine(context_config)

        # Contradiction detector (Phase 2B)
        contradiction_config = ContradictionDetectorConfig()
        self.contradiction_detector = ContradictionDetector(contradiction_config)

        # Check generator (Phase 2C)
        check_config = CheckGeneratorConfig()
        self.check_generator = CheckGenerator(check_config)

        # Pattern engine (Phase B: PATTERN Layer)
        pattern_config = PatternEngineConfig()
        self.pattern_engine = PatternEngine(pattern_config)
        self.pattern_evaluations: Dict[str, PatternEvaluation] = {}

        # Concept engine (Phase 3: CONCEPT Layer)
        concept_config = ConceptEngineConfig()
        self.concept_engine = ConceptEngine(concept_config)
        self.concept_evaluations: Dict[str, ConceptEvaluation] = {}

        # Hypothesis engine (Phase 5A: HYPOTHESIS Layer)
        self.hypothesis_engine_config = HypothesisEngineConfig()
        self.differential_ranking_config = DifferentialRankingConfig()

        # Concept contradiction detector (Phase 3B: session-local)
        detector_config = ConceptContradictionDetectorConfig()
        self.concept_contradiction_detector = ConceptContradictionDetector(detector_config)

        # Concept check generator (Phase 3B: session-local)
        check_gen_config = ConceptCheckGeneratorConfig()
        self.concept_check_generator = ConceptCheckGenerator(check_gen_config)

        # Concept effect previewer (Phase 3B: session-local)
        self.concept_effect_previewer = ConceptEffectPreviewer()

        # Concept reasoning storage (Phase 3B: session-local, not shared)
        self.concept_contradictions: Dict[str, DetectedContradiction] = {}
        self.concept_checks: Dict[str, CognitiveCheck] = {}
        self.concept_effect_previews: Dict[str, CheckEffectPreview] = {}
        # Concept resolution evaluations (Phase 3C Part 6)
        self.concept_resolution_evaluations: Dict[str, ConceptResolutionEvaluation] = {}

        # Session-local evidence from answered checks (Phase 4A: Reactive Mode)
        self.session_evidence: Dict[str, SessionEvidenceState] = {}

        # Concept re-evaluation results from session evidence (Phase 4A Part 2)
        self.concept_reevaluation_results: Dict[str, ConceptReevaluationResult] = {}

        # Contradiction refresh results (Phase 4A Part 3)
        self.concept_contradiction_refresh_results: Optional[ConceptContradictionRefreshResult] = None

        # Check refresh results (Phase 4A Part 4)
        self.concept_check_refresh_result: Optional[ConceptCheckRefreshResult] = None

        # Effective evidence layer (Phase 4B Part 1: unified evidence from multiple sources)
        self.effective_evidence: Dict[str, EffectiveEvidenceState] = {}
        self._recorded_effective_evidence_keys: set = set()

        # Pattern re-evaluation results (Phase 4B Part 2)
        self.pattern_reevaluation_results: Dict[str, PatternReevaluationResult] = {}
        self._recorded_pattern_reevaluation_keys: set = set()

        # Reactive reasoning step results (Phase 4C Part 1)
        self.reactive_reasoning_step_results: Dict[str, ReactiveReasoningStepResult] = {}

        # Reasoning decision (Phase 4C Part 2)
        self.reasoning_decision: Optional['ReasoningDecision'] = None

        # Hypothesis evaluations (Phase 5A Part 1)
        self.hypothesis_evaluations: Dict[str, HypothesisEvaluation] = {}

        # Differential evaluation (Phase 5A Part 2)
        self.differential_evaluation: Optional[DifferentialEvaluation] = None

        # Diagnostic reasoning summary (Phase 5A Part 3)
        self.diagnostic_summary_config = DiagnosticSummaryConfig()
        self.diagnostic_reasoning_summary: Optional[DiagnosticReasoningSummary] = None

        # Track recorded events to avoid duplicates
        self._recorded_contradiction_ids: set = set()
        self._recorded_check_ids: set = set()
        self._recorded_preview_keys: set = set()
        self._recorded_resolution_keys: set = set()
        self._recorded_evidence_updates: set = set()
        self._recorded_reevaluation_keys: set = set()
        self._recorded_contradiction_refresh_keys: set = set()
        self._recorded_check_refresh_keys: set = set()

        # Working Memory (Phase 3C: aggregates current reasoning state)
        self.working_memory = WorkingMemory()

        # Lifecycle state
        self.state = SessionState.CREATED
        self.iteration = 0
        self.converged = False
        self.stop_reason = ""

        # Metadata
        self.start_time = datetime.now()
        self.metadata = CognitiveSessionMetadata(
            session_id=self.session_id,
            case_id=case_id,
            timestamp_iso=self.start_time.isoformat(),
            graph_version=self.graph_metadata.get("version", "unknown"),
            graph_hash=self.graph_metadata.get("hash", ""),
            config=self.config,
        )

    def start(self) -> bool:
        """
        Start session lifecycle.

        Returns:
            True if started, False if invalid state
        """
        if self.state != SessionState.CREATED:
            return False

        self.state = SessionState.RUNNING
        return True

    def initialize_node(self, node_id: str) -> bool:
        """
        Initialize tracking for a single node.

        Args:
            node_id: Node identifier

        Returns:
            True if initialized, False if already exists
        """
        if node_id in self.activations:
            return False

        self.activations[node_id] = NodeActivationState(node_id=node_id)
        return True

    def initialize_nodes(self, node_ids: List[str]) -> int:
        """
        Initialize tracking for multiple nodes.

        Args:
            node_ids: List of node identifiers

        Returns:
            Number of successfully initialized nodes
        """
        count = 0
        for node_id in node_ids:
            if self.initialize_node(node_id):
                count += 1
        return count

    def update_activation(
        self,
        node_id: str,
        new_activation: float,
        reason: str = "",
        contribution: float = 0.0,
        event_type: ActivationEventType = ActivationEventType.PROPAGATION,
        source_node_id: Optional[str] = None,
    ) -> bool:
        """
        Record activation update for a node.

        Args:
            node_id: Node to update
            new_activation: New activation value
            reason: Explanation of why this changed
            contribution: Amount of change from this source
            event_type: Type of activation event
            source_node_id: Node that caused this change

        Returns:
            True if recorded, False if at history limit
        """
        if node_id not in self.activations:
            self.initialize_node(node_id)

        state = self.activations[node_id]
        state.previous_activation = state.activation

        # Clamp value
        new_activation = max(0.0, min(1.0, new_activation))
        state.activation = new_activation
        state.delta = new_activation - state.previous_activation
        state.iteration = self.iteration
        state.last_updated = self.iteration

        # Record evidence
        evidence = ActivationEvidence(
            source_node_id=source_node_id,
            target_node_id=node_id,
            contribution=contribution,
            reason=reason,
            iteration=self.iteration,
            event_type=event_type,
        )

        if contribution > 0:
            state.add_excitatory_evidence(evidence)
        elif contribution < 0:
            state.add_inhibitory_evidence(evidence)

        # Record in history
        if not self.history.record_activation_event(node_id, evidence):
            self.stop_reason = "HISTORY_LIMIT_REACHED"
            return False

        return True

    def set_threshold_crossed(self, node_id: str):
        """Record that a node crossed its threshold"""
        if node_id not in self.activations:
            self.initialize_node(node_id)

        state = self.activations[node_id]
        knowledge = self.knowledge_nodes.get(node_id)
        if knowledge:
            state.is_above_threshold = state.activation >= knowledge.threshold
        else:
            state.is_above_threshold = state.activation >= 0.25

    def step(self):
        """
        Execute one iteration of the session.

        Typically called once per graph propagation step.
        """
        if self.state != SessionState.RUNNING:
            return

        self.iteration += 1

        # Update threshold crossings
        for node_id, state in self.activations.items():
            self.set_threshold_crossed(node_id)

        # Record snapshot if configured
        if (
            self.config.trace_enabled
            and self.iteration % self.config.snapshot_interval == 0
        ):
            snapshot = {
                node_id: state.activation
                for node_id, state in self.activations.items()
            }
            self.history.record_snapshot(self.iteration, snapshot)

        # Check iteration limit
        if self.iteration >= self.config.max_iterations:
            self.converged = True
            self.state = SessionState.CONVERGED
            self.stop_reason = "MAX_ITERATIONS_REACHED"

    def mark_converged(self, reason: str = ""):
        """Mark session as converged"""
        self.converged = True
        self.state = SessionState.CONVERGED
        self.stop_reason = reason or "CONVERGENCE_REACHED"

    def get_activation(self, node_id: str) -> float:
        """Get current activation of a node"""
        if node_id not in self.activations:
            return 0.0
        return self.activations[node_id].activation

    def get_state_snapshot(self, node_id: str) -> Dict:
        """Get snapshot of node's state"""
        if node_id not in self.activations:
            return {}

        state = self.activations[node_id]
        return state.to_dict()

    def get_active_nodes(self, threshold: Optional[float] = None) -> List[str]:
        """
        Get list of active nodes.

        Args:
            threshold: Activation threshold (None = use is_above_threshold flag)

        Returns:
            Sorted list of active node IDs
        """
        if threshold is None:
            nodes = [
                node_id
                for node_id, state in self.activations.items()
                if state.is_above_threshold
            ]
        else:
            nodes = [
                node_id
                for node_id, state in self.activations.items()
                if state.activation >= threshold
            ]

        return sorted(nodes)

    def get_activation_path(self, node_id: str) -> List[str]:
        """Get activation chain for a node"""
        return self.history.get_activation_path(node_id)

    def get_top_contributors(self, node_id: str, limit: int = 5) -> List[Dict]:
        """Get most impactful sources for a node"""
        evidence_list = self.history.get_top_contributors(node_id, limit)
        return [e.to_dict() for e in evidence_list]

    # ===== Context Management (Phase 2A) =====

    def add_context(self, fact: ContextFact) -> bool:
        """
        Add contextual fact to session.

        Args:
            fact: ContextFact to add

        Returns:
            True if added, False if already exists
        """
        success = self.context_engine.add_context(fact)

        if success:
            # Record in history
            evidence = ActivationEvidence(
                edge_id=fact.id,
                reason=f"Context: {fact.value}",
                iteration=self.iteration,
                event_type=ActivationEventType.CONTEXT_ADDED,
                contribution=fact.confidence,
            )
            self.history.record_activation_event(f"_context_{fact.id}", evidence)

        return success

    def remove_context(self, context_id: str) -> bool:
        """Remove contextual fact"""
        success = self.context_engine.remove_context(context_id)

        if success:
            evidence = ActivationEvidence(
                edge_id=context_id,
                reason="Context removed",
                iteration=self.iteration,
                event_type=ActivationEventType.CONTEXT_REMOVED,
            )
            self.history.record_activation_event(f"_context_{context_id}", evidence)

        return success

    def get_context(self) -> List[Dict]:
        """Get all active contextual facts"""
        facts = self.context_engine.get_active_context()
        return [f.to_dict() for f in facts]

    def add_context_rule(self, rule: ContextRule) -> bool:
        """Add context modulation rule"""
        return self.context_engine.add_rule(rule)

    def explain_context_effect(self, edge_id: str) -> Dict:
        """
        Explain how context affects an edge weight.

        Returns:
            Dictionary with base weight, effective weight, and modifications
        """
        # This would require access to the actual KnowledgeEdge from GraphState
        # For now, return context modifications if any
        mods = self.context_engine.modifications_history
        edge_mods = [m for m in mods if m.edge_id == edge_id]

        return {
            "edge_id": edge_id,
            "modifications": [m.to_dict() for m in edge_mods],
            "total_modifications": len(edge_mods),
        }

    # ===== Contradiction Detection (Phase 2B) =====

    def add_contradiction_rule(self, rule: ContradictionRule) -> bool:
        """Add a contradiction detection rule"""
        return self.contradiction_detector.add_rule(rule)

    def remove_contradiction_rule(self, rule_id: str) -> bool:
        """Remove a contradiction rule"""
        return self.contradiction_detector.remove_rule(rule_id)

    def detect_contradictions(self) -> ContradictionReport:
        """
        Detect all contradictions in current state.

        Returns:
            ContradictionReport with all detected contradictions
        """
        if not self.knowledge_nodes:
            return ContradictionReport()

        return self.contradiction_detector.detect_all(
            node_states=self.activations,
            nodes=self.knowledge_nodes,
            context_facts=self.context_engine.get_active_context(),
            iteration=self.iteration,
        )

    def get_active_contradictions(self) -> List[Dict]:
        """Get all active contradictions"""
        return [
            c.to_dict() for c in self.contradiction_detector.get_active_contradictions()
        ]

    def get_contradiction_report(self) -> Dict:
        """Get latest contradiction report"""
        report = self.detect_contradictions()
        return report.to_dict()

    def resolve_contradiction(self, contradiction_id: str) -> bool:
        """Resolve a contradiction"""
        success = self.contradiction_detector.resolve_contradiction(contradiction_id)

        if success:
            evidence = ActivationEvidence(
                edge_id=contradiction_id,
                reason="Contradiction resolved",
                iteration=self.iteration,
                event_type=ActivationEventType.CONTRADICTION_RESOLVED,
            )
            self.history.record_activation_event(f"_contradiction_{contradiction_id}", evidence)

        return success

    # ===== Check Generation (Phase 2C) =====

    def generate_checks(self) -> "CheckGenerationReport":
        """
        Generate checks from current contradictions.

        Returns:
            CheckGenerationReport with all generated checks
        """
        report = self.detect_contradictions()

        if not self.knowledge_nodes:
            from .types import CheckGenerationReport
            return CheckGenerationReport()

        return self.check_generator.generate_all(
            contradiction_report=report,
            nodes=self.knowledge_nodes,
            node_states=self.activations,
            context_facts=self.context_engine.get_active_context(),
            iteration=self.iteration,
        )

    def get_checks(self) -> List[Dict]:
        """Get all checks"""
        return [c.to_dict() for c in self.check_generator.get_checks()]

    def get_pending_checks(self) -> List[Dict]:
        """Get checks awaiting answer"""
        return [c.to_dict() for c in self.check_generator.get_pending_checks()]

    def answer_check(self, check_id: str, answer: str, confidence: float) -> bool:
        """Answer a check"""
        check = self.check_generator.answer_check(
            check_id, answer, confidence, self.iteration
        )

        if check:
            event_type = ActivationEventType.CHECK_ANSWERED
            if answer == "UNCERTAIN":
                event_type = ActivationEventType.CHECK_UNRESOLVED

            evidence = ActivationEvidence(
                edge_id=check_id,
                reason=f"Check answered: {answer}",
                iteration=self.iteration,
                event_type=event_type,
                contribution=confidence,
            )
            self.history.record_activation_event(f"_check_{check_id}", evidence)

        return check is not None

    def preview_answer(
        self, check_id: str, answer: str, confidence: float
    ) -> Optional[Dict]:
        """Preview effect of answering a check (observe-only)"""
        preview = self.check_generator.preview_answer(check_id, answer, confidence)

        if preview:
            evidence = ActivationEvidence(
                edge_id=check_id,
                reason=f"Check effect preview: {answer}",
                iteration=self.iteration,
                event_type=ActivationEventType.CHECK_EFFECT_PREVIEWED,
                contribution=confidence,
            )
            self.history.record_activation_event(f"_preview_{check_id}", evidence)

            return preview.to_dict()

        return None

    def skip_check(self, check_id: str) -> bool:
        """Skip a check"""
        check = self.check_generator.skip_check(check_id, self.iteration)

        if check:
            evidence = ActivationEvidence(
                edge_id=check_id,
                reason="Check skipped",
                iteration=self.iteration,
                event_type=ActivationEventType.CHECK_SKIPPED,
            )
            self.history.record_activation_event(f"_check_{check_id}", evidence)

        return check is not None

    # ===== Pattern Engine (Phase B: PATTERN Layer) =====

    def register_pattern(self, pattern: PatternDefinition) -> bool:
        """Register a pattern definition"""
        return self.pattern_engine.add_pattern(pattern)

    def remove_pattern(self, pattern_id: str) -> bool:
        """Unregister a pattern"""
        return self.pattern_engine.remove_pattern(pattern_id)

    def evaluate_patterns(self) -> List[PatternEvaluation]:
        """Evaluate all patterns against current state"""
        evaluations = self.pattern_engine.evaluate_all(
            node_states=self.activations,
            context_facts=self.context_engine.get_active_context(),
        )

        # Store evaluations session-local
        self.pattern_evaluations.clear()
        for eval in evaluations:
            self.pattern_evaluations[eval.pattern_id] = eval

            # Record events in ActivationHistory
            event_type = self._pattern_status_to_event(eval.status)
            evidence = ActivationEvidence(
                edge_id=eval.pattern_id,
                reason=f"Pattern evaluation: {eval.status.value}",
                iteration=self.iteration,
                event_type=event_type,
                contribution=eval.activation,
            )
            self.history.record_activation_event(f"_pattern_{eval.pattern_id}", evidence)

        return evaluations

    def get_pattern_evaluation(self, pattern_id: str) -> Optional[Dict]:
        """Get latest evaluation for a pattern"""
        eval = self.pattern_evaluations.get(pattern_id)
        return eval.to_dict() if eval else None

    def get_active_patterns(self) -> List[Dict]:
        """Get ACTIVE/PROBABLE patterns"""
        return [
            e.to_dict()
            for e in self.pattern_evaluations.values()
            if e.status.value in ("active", "probable")
        ]

    def explain_pattern(self, pattern_id: str) -> Optional[Dict]:
        """Get explanation for pattern evaluation"""
        eval = self.pattern_evaluations.get(pattern_id)
        if not eval:
            return None

        return {
            "pattern_id": eval.pattern_id,
            "status": eval.status.value,
            "activation": eval.activation,
            "confidence": eval.confidence,
            "required_ratio": eval.required_ratio,
            "explanation": eval.explanation,
            "matched_required": eval.matched_required_features,
            "missing_required": eval.missing_required_features,
            "matched_supporting": eval.matched_supporting_features,
            "matched_conflicting": eval.matched_conflicting_features,
        }

    def _pattern_status_to_event(self, status) -> ActivationEventType:
        """Convert PatternStatus to ActivationEventType"""
        status_map = {
            "active": ActivationEventType.PATTERN_ACTIVATED,
            "probable": ActivationEventType.PATTERN_PROBABLE,
            "partial": ActivationEventType.PATTERN_PARTIAL,
            "conflicted": ActivationEventType.PATTERN_CONFLICTED,
            "insufficient_data": ActivationEventType.PATTERN_INSUFFICIENT_DATA,
            "inactive": ActivationEventType.PATTERN_DEACTIVATED,
        }
        return status_map.get(status.value, ActivationEventType.PATTERN_EVALUATED)

    # ===== Concept Management (Phase 3) =====

    def register_concept(self, concept: ConceptDefinition) -> bool:
        """Register a concept definition"""
        return self.concept_engine.add_concept(concept)

    def remove_concept(self, concept_id: str) -> bool:
        """Unregister a concept"""
        return self.concept_engine.remove_concept(concept_id)

    def evaluate_concepts(self) -> List[ConceptEvaluation]:
        """Evaluate all concepts against current state"""
        evaluations = self.concept_engine.evaluate_all(
            pattern_evaluations=self.pattern_evaluations,
            node_states=self.activations,
            context_facts=self.context_engine.get_active_context(),
        )

        # Store evaluations session-local
        self.concept_evaluations.clear()
        for eval in evaluations:
            self.concept_evaluations[eval.concept_id] = eval

            # Record events in ActivationHistory
            event_type = self._concept_status_to_event(eval.status)
            evidence = ActivationEvidence(
                edge_id=eval.concept_id,
                reason=f"Concept evaluation: {eval.status.value}",
                iteration=self.iteration,
                event_type=event_type,
                contribution=eval.activation,
            )
            self.history.record_activation_event(f"_concept_{eval.concept_id}", evidence)

        return evaluations

    def get_concept_evaluation(self, concept_id: str) -> Optional[Dict]:
        """Get latest evaluation for a concept"""
        eval = self.concept_evaluations.get(concept_id)
        return eval.to_dict() if eval else None

    def get_active_concepts(self) -> List[Dict]:
        """Get ACTIVE/PROBABLE concepts"""
        return [
            e.to_dict()
            for e in self.concept_evaluations.values()
            if e.status.value in ("active", "probable")
        ]

    def explain_concept(self, concept_id: str) -> Optional[Dict]:
        """Get explanation for concept evaluation"""
        eval = self.concept_evaluations.get(concept_id)
        if not eval:
            return None

        return {
            "concept_id": eval.concept_id,
            "status": eval.status.value,
            "activation": eval.activation,
            "confidence": eval.confidence,
            "required_ratio": eval.required_ratio,
            "explanation": eval.explanation,
            "matched_required": eval.matched_required_evidence,
            "missing_required": eval.missing_required_evidence,
            "matched_supporting": eval.matched_supporting_evidence,
            "matched_conflicting": eval.matched_conflicting_evidence,
            "source_patterns": eval.source_pattern_ids,
            "source_features": eval.source_feature_ids,
        }

    def _concept_status_to_event(self, status) -> ActivationEventType:
        """Convert ConceptStatus to ActivationEventType"""
        status_map = {
            "active": ActivationEventType.CONCEPT_ACTIVATED,
            "probable": ActivationEventType.CONCEPT_PROBABLE,
            "partial": ActivationEventType.CONCEPT_PARTIAL,
            "conflicted": ActivationEventType.CONCEPT_CONFLICTED,
            "insufficient_data": ActivationEventType.CONCEPT_INSUFFICIENT_DATA,
            "inactive": ActivationEventType.CONCEPT_DEACTIVATED,
        }
        return status_map.get(status.value, ActivationEventType.CONCEPT_EVALUATED)

    def get_reasoning_trace(self) -> List[ReasoningStep]:
        """Get complete reasoning trace"""
        return self.history.steps

    def get_session_stats(self) -> Dict:
        """Get overall session statistics"""
        return {
            "session_id": self.session_id,
            "case_id": self.case_id,
            "state": self.state.value,
            "iterations": self.iteration,
            "converged": self.converged,
            "active_nodes": len(self.get_active_nodes()),
            "total_nodes": len(self.activations),
            "history": self.history.get_stats(),
            "context": self.context_engine.get_stats(),
            "contradictions": self.contradiction_detector.get_stats(),
            "checks": self.check_generator.get_stats(),
        }

    def finalize(self) -> Dict:
        """
        Complete session and return results.

        After finalization, session state is cleared.

        Returns:
            Dictionary with session results
        """
        if self.state not in (SessionState.RUNNING, SessionState.CONVERGED):
            self.state = SessionState.COMPLETED
            return {"error": f"Invalid state: {self.state.value}"}

        self.state = SessionState.COMPLETED

        # Build result
        result = {
            "session_id": self.session_id,
            "case_id": self.case_id,
            "status": "completed",
            "iterations": self.iteration,
            "converged": self.converged,
            "stop_reason": self.stop_reason,
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "active_nodes": self.get_active_nodes(),
            "activations_snapshot": {
                node_id: self.get_state_snapshot(node_id)
                for node_id in self.activations
            },
            "history_stats": self.history.get_stats(),
            "reasoning_trace": [s.to_dict() for s in self.history.steps],
        }

        # Optional cleanup
        if not self.config.retain_completed_session:
            self.reset()

        return result

    def get_concept_contradictions(self) -> Dict[str, DetectedContradiction]:
        """
        Get current concept contradictions (read-only copy).

        Returns:
            Dictionary mapping contradiction IDs to DetectedContradiction objects
        """
        return dict(self.concept_contradictions)

    def get_concept_checks(self) -> Dict[str, CognitiveCheck]:
        """
        Get current concept checks (read-only copy).

        Returns:
            Dictionary mapping check IDs to CognitiveCheck objects
        """
        return dict(self.concept_checks)

    def get_concept_effect_previews(self) -> Dict[str, CheckEffectPreview]:
        """
        Get current concept effect previews (read-only copy).

        Returns:
            Dictionary mapping preview IDs to CheckEffectPreview objects
        """
        return dict(self.concept_effect_previews)

    def detect_concept_contradictions(self) -> Dict[str, DetectedContradiction]:
        """
        Detect contradictions within and between concept evaluations.

        Uses current concept_evaluations, pattern_evaluations, node_states, and context_facts.
        Updates concept_contradictions storage.
        Records events in ActivationHistory.

        Returns:
            Dictionary mapping contradiction IDs to DetectedContradiction objects (read-only copy)
        """
        if not self.concept_evaluations:
            # No evaluations yet - return empty result
            self.concept_contradictions.clear()
            return {}

        # Gather concept definitions
        concept_defs = {}
        for concept_id in self.concept_evaluations.keys():
            concept = self.concept_engine.get_concept(concept_id)
            if concept:
                concept_defs[concept_id] = concept

        # Detect contradictions
        contradictions = self.concept_contradiction_detector.detect_concept_contradictions(
            concept_evaluations=self.concept_evaluations,
            concept_definitions=concept_defs,
            node_states=self.activations,
            pattern_evaluations=self.pattern_evaluations,
            context_facts=[],  # Context facts not yet integrated
            iteration=self.iteration,
        )

        # Update storage, replacing old contradictions with new ones
        self.concept_contradictions.clear()
        for contradiction in contradictions:
            self.concept_contradictions[contradiction.id] = contradiction

            # Record event in history (only if not already recorded)
            if contradiction.id not in self._recorded_contradiction_ids:
                affected_concept_ids = tuple(
                    self.concept_evaluations.keys()
                ) if self.concept_evaluations else ()
                evidence = ActivationEvidence(
                    edge_id=contradiction.id,
                    reason=f"Concept contradiction: {contradiction.reason}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CONTRADICTION_DETECTED,
                    contribution=contradiction.confidence,
                    metadata={
                        "contradiction_id": contradiction.id,
                        "contradiction_type": contradiction.contradiction_type.value if hasattr(contradiction.contradiction_type, 'value') else str(contradiction.contradiction_type),
                        "severity": contradiction.severity.value if hasattr(contradiction.severity, 'value') else str(contradiction.severity),
                        "left_entity_id": contradiction.left_entity_id,
                        "right_entity_id": contradiction.right_entity_id,
                        "affected_concept_ids": affected_concept_ids,
                        "confidence": contradiction.confidence,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_concept_contradiction_{contradiction.id}", evidence
                )
                self._recorded_contradiction_ids.add(contradiction.id)

        return dict(self.concept_contradictions)

    def generate_concept_checks(self) -> Dict[str, CognitiveCheck]:
        """
        Generate checks from concept contradictions and evaluations.

        Uses current concept_contradictions and concept_evaluations.
        Updates concept_checks storage.

        Returns:
            Dictionary mapping check IDs to CognitiveCheck objects (read-only copy)
        """
        if not self.concept_contradictions:
            # No contradictions - return empty result
            self.concept_checks.clear()
            return {}

        # Gather concept definitions
        concept_defs = {}
        for concept_id in self.concept_evaluations.keys():
            concept = self.concept_engine.get_concept(concept_id)
            if concept:
                concept_defs[concept_id] = concept

        # Generate checks from contradictions
        all_checks = []
        for contradiction in self.concept_contradictions.values():
            checks = self.concept_check_generator.generate_from_concept_evaluation(
                evaluation=self.concept_evaluations.get(contradiction.left_entity_id),
                definition=concept_defs.get(contradiction.left_entity_id),
                contradictions=[contradiction],
                iteration=self.iteration,
            )
            all_checks.extend(checks)

        # Generate discriminating checks for competing concepts
        if len(self.concept_evaluations) > 1:
            discriminating_checks = self.concept_check_generator.generate_discriminating_concept_checks(
                concept_ids=list(self.concept_evaluations.keys()),
                concept_evaluations=self.concept_evaluations,
                concept_definitions=concept_defs,
                iteration=self.iteration,
            )
            all_checks.extend(discriminating_checks)

        # Deduplicate checks from multiple concepts
        deduplicated_checks = self.concept_check_generator.deduplicate_checks(all_checks)

        # Rank checks by diagnostic value
        ranked_checks = self.concept_check_generator.rank_checks(deduplicated_checks)

        # Update storage, replacing old checks with new ones
        self.concept_checks.clear()
        for check in ranked_checks:
            self.concept_checks[check.id] = check

            # Record event in history (only if not already recorded)
            if check.id not in self._recorded_check_ids:
                affected_concept_ids = check.metadata.get("affected_concept_ids", ())
                source_contradiction_ids = ()
                # Try to infer source contradictions from check metadata
                for contradiction in self.concept_contradictions.values():
                    if check.id in str(self.concept_checks):  # Simple heuristic
                        source_contradiction_ids = (contradiction.id,)
                        break

                evidence = ActivationEvidence(
                    edge_id=check.id,
                    reason=f"Concept check: {check.question}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CHECK_GENERATED,
                    contribution=check.priority,
                    metadata={
                        "check_id": check.id,
                        "check_type": check.check_type.value if hasattr(check.check_type, 'value') else str(check.check_type),
                        "title": check.title,
                        "question": check.question,
                        "affected_concept_ids": affected_concept_ids,
                        "source_contradiction_ids": source_contradiction_ids,
                        "priority": check.priority,
                        "information_gain": getattr(check, 'expected_information_gain', 0.0),
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_concept_check_{check.id}", evidence
                )
                self._recorded_check_ids.add(check.id)

        return dict(self.concept_checks)

    def preview_concept_check_effect(
        self,
        check_id: str,
        answer: str,
        confidence: float,
    ) -> Optional[CheckEffectPreview]:
        """
        Preview effect of answering a concept check (observe-only).

        Args:
            check_id: ID of the check to preview
            answer: Answer value (YES, NO, or UNCERTAIN)
            confidence: Confidence in the answer (0.0 to 1.0)

        Returns:
            CheckEffectPreview describing expected effects, or None if invalid input

        Raises:
            ValueError: If check_id not found, answer invalid, or confidence out of range
        """
        # Validate check exists
        if check_id not in self.concept_checks:
            raise ValueError(f"Check '{check_id}' not found in concept_checks")

        # Validate answer
        valid_answers = ("YES", "NO", "UNCERTAIN")
        if answer.upper() not in valid_answers:
            raise ValueError(
                f"Invalid answer '{answer}'. Must be one of: {', '.join(valid_answers)}"
            )

        # Validate confidence
        if not (0.0 <= confidence <= 1.0):
            raise ValueError(f"Confidence must be in range [0.0, 1.0], got {confidence}")

        # Get the check
        check = self.concept_checks[check_id]

        # Gather concept definitions
        concept_defs = {}
        affected_concept_ids = check.metadata.get("affected_concept_ids", ())
        for concept_id in affected_concept_ids:
            concept = self.concept_engine.get_concept(concept_id)
            if concept:
                concept_defs[concept_id] = concept

        # Preview the effect
        preview = self.concept_effect_previewer.preview_concept_check_effect(
            check_id=check_id,
            answer=answer.upper(),
            confidence=confidence,
            concept_evaluations=self.concept_evaluations,
            concept_definitions=concept_defs,
            check=check,
        )

        # Store preview (use composite key to avoid duplicates)
        preview_key = f"{check_id}:{answer.upper()}:{confidence}"
        self.concept_effect_previews[preview_key] = preview

        # Record event in history (only if not already recorded)
        if preview_key not in self._recorded_preview_keys:
            affected_concept_ids = check.metadata.get("affected_concept_ids", ())
            would_resolve_contradictions = ()
            would_leave_unresolved = preview.would_leave_unresolved_ids or ()

            evidence = ActivationEvidence(
                edge_id=preview_key,
                reason=f"Concept check preview: {check_id} → {answer.upper()}",
                iteration=self.iteration,
                event_type=ActivationEventType.CONCEPT_EFFECT_PREVIEWED,
                contribution=confidence,
                metadata={
                    "check_id": check_id,
                    "answer": answer.upper(),
                    "answer_confidence": confidence,
                    "affected_concept_ids": affected_concept_ids,
                    "expected_effects": tuple(
                        {
                            "direction": e.direction,
                            "strength": e.strength,
                            "reason": e.reason,
                        }
                        for e in preview.expected_effects
                    ) if preview.expected_effects else (),
                    "would_resolve_contradictions": would_resolve_contradictions,
                    "would_leave_unresolved": would_leave_unresolved,
                    "would_trigger_re_evaluation": preview.would_create_new_checks,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_concept_preview_{preview_key}", evidence
            )
            self._recorded_preview_keys.add(preview_key)

        return preview

    def get_concept_reasoning_trace(
        self,
        concept_id: Optional[str] = None,
        check_id: Optional[str] = None,
    ) -> List[Dict]:
        """
        Get concept reasoning trace from activation history.

        Reconstructs the chain: ConceptEvaluation → DetectedContradiction → CognitiveCheck → CheckEffectPreview

        Args:
            concept_id: Filter by concept ID (optional)
            check_id: Filter by check ID (optional)

        Returns:
            List of events in chronological order, with full metadata
        """
        trace_events = []

        # Get all concept-related events from history
        # History stores events in node_traces dict
        for node_id, evidence_list in self.history.node_traces.items():
            for evidence in evidence_list:
                if evidence.event_type is None:
                    continue

                event_type_value = (
                    evidence.event_type.value
                    if hasattr(evidence.event_type, "value")
                    else str(evidence.event_type)
                )

                # Filter for concept reasoning events
                if not event_type_value.startswith("CONCEPT_"):
                    continue

                # Apply filters
                metadata = evidence.metadata or {}
                if concept_id:
                    affected_concepts = metadata.get("affected_concept_ids", ())
                    if concept_id not in affected_concepts:
                        continue

                if check_id:
                    if metadata.get("check_id") != check_id:
                        continue

                # Build event record
                event_record = {
                    "event_type": event_type_value,
                    "iteration": evidence.iteration,
                    "timestamp_ms": evidence.timestamp_ms,
                    "reason": evidence.reason,
                    "metadata": metadata,
                }

                trace_events.append(event_record)

        return trace_events

    def refresh_working_memory(self) -> None:
        """
        Refresh working memory from current session state.

        Syncs:
        - active patterns (from pattern_evaluations)
        - active concepts (from concept_evaluations)
        - contradictions (from concept_contradictions)
        - checks (from concept_checks)
        - previews (from concept_effect_previews)

        Does NOT calculate anything new.
        Does NOT mutate source objects.
        """
        # Clear previous memory
        self.working_memory.clear()

        # Sync active patterns
        for pattern_id, evaluation in self.pattern_evaluations.items():
            self.working_memory.active_patterns[pattern_id] = evaluation

        # Sync active concepts
        for concept_id, evaluation in self.concept_evaluations.items():
            self.working_memory.active_concepts[concept_id] = evaluation

        # Sync contradictions
        for contradiction_id, contradiction in self.concept_contradictions.items():
            self.working_memory.active_contradictions[contradiction_id] = contradiction

        # Sync pending checks
        for check_id, check in self.concept_checks.items():
            self.working_memory.pending_checks[check_id] = check

        # Sync preview results
        for preview_key, preview in self.concept_effect_previews.items():
            self.working_memory.preview_results[preview_key] = preview

    def get_working_memory(self) -> WorkingMemory:
        """
        Get safe copy of current working memory.

        Returns:
            WorkingMemory snapshot (safe to modify)
        """
        return self.working_memory.get_snapshot()

    def clear_working_memory(self) -> None:
        """
        Clear working memory only.

        Does NOT affect:
        - ConceptEngine
        - PatternEngine
        - ActivationHistory
        - GraphState
        - concept_evaluations
        - pattern_evaluations
        - concept_contradictions
        - concept_checks
        - concept_effect_previews
        """
        self.working_memory.clear()

    def set_current_focus(
        self,
        focus_type: FocusType,
        focus_id: str,
        reason: str = "",
        confidence: float = 0.0,
    ) -> None:
        """
        Set current focus explicitly.

        Does NOT automatically select focus based on rules.
        Only stores what is explicitly set.

        Args:
            focus_type: FocusType (PATTERN, CONCEPT, CONTRADICTION, CHECK)
            focus_id: ID of focused object
            reason: Why this object is focused
            confidence: Confidence in focus (0.0 to 1.0)
        """
        self.working_memory.set_current_focus(
            focus_type, focus_id, reason, confidence, self.iteration
        )

    def get_current_focus(self) -> CurrentFocus:
        """Get safe copy of current focus"""
        return self.working_memory.get_current_focus()

    def clear_current_focus(self) -> None:
        """Clear focus only (keep working memory)"""
        self.working_memory.clear_current_focus()

    def select_next_concept_check(self) -> Optional[CognitiveCheck]:
        """
        Select the next best ranked concept check.

        Selection logic:
        1. Filter checks with status PROPOSED or PENDING
        2. Sort by ranking_position (ascending), then ranking_score (descending), then id (ascending)
        3. Return first check or None if no candidates

        Does NOT re-rank or modify checks.
        Sets CurrentFocus to CHECK with selected check's id.

        Returns:
            Selected CognitiveCheck or None if no candidates available
        """
        # Filter checks: only PROPOSED and PENDING
        candidates = []
        for check_id, check in self.concept_checks.items():
            if check.status in (CheckStatus.PROPOSED, CheckStatus.PENDING):
                candidates.append(check)

        if not candidates:
            return None

        # Sort by: ranking_position (asc), ranking_score (desc), id (asc)
        def sort_key(check: CognitiveCheck):
            metadata = check.metadata or {}
            position = metadata.get("ranking_position", float('inf'))
            score = metadata.get("ranking_score", 0.0)
            return (position, -score, check.id)

        sorted_checks = sorted(candidates, key=sort_key)
        selected = sorted_checks[0]

        # Set CurrentFocus to CHECK
        metadata = selected.metadata or {}
        score = metadata.get("ranking_score", 0.0)
        reason = f"Selected by ranking: position={metadata.get('ranking_position', '?')}, score={score:.3f}"

        self.set_current_focus(
            FocusType.CHECK,
            selected.id,
            reason,
            score
        )

        return selected

    def get_selected_concept_check(self) -> Optional[CognitiveCheck]:
        """
        Get the currently selected concept check.

        Returns:
            CognitiveCheck if CurrentFocus points to valid CHECK, None otherwise
        """
        focus = self.get_current_focus()

        # Check if focus is on a CHECK
        if focus.focus_type != FocusType.CHECK:
            return None

        # Check if focus_id exists in concept_checks
        if focus.focus_id not in self.concept_checks:
            return None

        return self.concept_checks[focus.focus_id]

    def preview_selected_concept_check(
        self,
        answer: str,
        confidence: float,
    ) -> Optional[CheckEffectPreview]:
        """
        Preview effect of answering the currently selected concept check.

        Wrapper around preview_concept_check_effect() that uses current focus
        instead of requiring check_id parameter.

        Args:
            answer: Answer value (YES, NO, or UNCERTAIN)
            confidence: Confidence in the answer (0.0 to 1.0)

        Returns:
            CheckEffectPreview describing expected effects, or None if no selected check

        Raises:
            ValueError: If answer invalid or confidence out of range
        """
        # Get the selected check
        selected = self.get_selected_concept_check()
        if selected is None:
            return None

        # Delegate to existing preview method with selected check's ID
        return self.preview_concept_check_effect(
            check_id=selected.id,
            answer=answer,
            confidence=confidence,
        )

    def answer_selected_concept_check(
        self,
        answer: str,
        confidence: float,
    ) -> Optional[CognitiveCheck]:
        """
        Record answer for the currently selected concept check.

        Validates answer, creates preview, records answer in check,
        and updates check status based on answer type.

        Args:
            answer: Answer value (YES, NO, or UNCERTAIN)
            confidence: Confidence in the answer (0.0 to 1.0)

        Returns:
            Updated CognitiveCheck (safe copy) or None if no selected check

        Raises:
            ValueError: If answer invalid, confidence out of range, or
                       check in invalid state (RESOLVED, INVALIDATED, SKIPPED)
        """
        # Get the selected check
        selected = self.get_selected_concept_check()
        if selected is None:
            return None

        # Validate answer and confidence (delegated to existing method)
        valid_answers = ("YES", "NO", "UNCERTAIN")
        answer_upper = answer.upper()
        if answer_upper not in valid_answers:
            raise ValueError(
                f"Invalid answer '{answer}'. Must be one of: {', '.join(valid_answers)}"
            )
        if not (0.0 <= confidence <= 1.0):
            raise ValueError(f"Confidence must be in range [0.0, 1.0], got {confidence}")

        # Check if answer is already recorded
        if selected.status in (CheckStatus.ANSWERED, CheckStatus.UNRESOLVED):
            raise ValueError(
                f"Cannot re-answer check '{selected.id}' with status {selected.status.value}. "
                f"Use reopen() to change answer (not yet implemented)."
            )

        # Check if status allows answering
        if selected.status in (CheckStatus.RESOLVED, CheckStatus.INVALIDATED, CheckStatus.SKIPPED):
            raise ValueError(
                f"Cannot answer check '{selected.id}' in state {selected.status.value}. "
                f"Only PROPOSED and PENDING checks can be answered."
            )

        # Create preview first (before changing status)
        preview = self.preview_selected_concept_check(answer_upper, confidence)

        # Update check status based on answer
        if answer_upper in ("YES", "NO"):
            new_status = CheckStatus.ANSWERED
        else:  # UNCERTAIN
            new_status = CheckStatus.UNRESOLVED

        # Record previous status for event
        previous_status = selected.status

        # Update the check in-place (it's mutable)
        selected.status = new_status
        selected.answer = answer_upper
        selected.answer_confidence = confidence
        selected.answered_iteration = self.iteration

        # Record event in history
        affected_concept_ids = selected.metadata.get("affected_concept_ids", ())
        source_contradiction_ids = selected.source_contradiction_ids or ()

        evidence = ActivationEvidence(
            edge_id=f"{selected.id}:answered",
            reason=f"Concept check answered: {selected.id} → {answer_upper}",
            iteration=self.iteration,
            event_type=(
                ActivationEventType.CONCEPT_CHECK_ANSWERED
                if answer_upper in ("YES", "NO")
                else ActivationEventType.CONCEPT_CHECK_UNRESOLVED
            ),
            contribution=confidence,
            metadata={
                "check_id": selected.id,
                "answer": answer_upper,
                "answer_confidence": confidence,
                "previous_status": previous_status.value,
                "new_status": new_status.value,
                "affected_concept_ids": affected_concept_ids,
                "source_contradiction_ids": source_contradiction_ids,
                "reasoning_level": "concept",
            },
        )
        self.history.record_activation_event(f"_concept_check_answer_{selected.id}", evidence)

        # Return safe copy of updated check
        import copy
        return copy.deepcopy(selected)

    def evaluate_answered_check_resolution(
        self,
        check_id: Optional[str] = None,
    ) -> Optional[ConceptResolutionEvaluation]:
        """
        Evaluate whether an answered check logically resolves contradictions.

        Determines which related contradictions are resolvable, unresolved,
        or require additional checks based on the answer and its effects.

        Args:
            check_id: Optional check ID (if None, uses selected check)

        Returns:
            ConceptResolutionEvaluation or None if check not answered

        Raises:
            ValueError: If check not found, not answered yet, or preview missing
        """
        # Get the check to evaluate
        if check_id is None:
            check = self.get_selected_concept_check()
        else:
            check = self.concept_checks.get(check_id)

        if check is None:
            return None

        # Check if already answered
        if check.status not in (CheckStatus.ANSWERED, CheckStatus.UNRESOLVED):
            raise ValueError(
                f"Cannot evaluate resolution for check '{check.id}' in state {check.status.value}. "
                f"Check must be ANSWERED or UNRESOLVED."
            )

        # Get preview for this answer
        preview_key = f"{check.id}:{check.answer}:{check.answer_confidence}"
        preview = self.concept_effect_previews.get(preview_key)

        # Determine resolvable contradictions based on answer
        resolvable_ids = ()
        unresolved_ids = ()
        requires_additional_ids = ()
        resolution_confidence = 0.0

        # Get related contradictions
        related_contradiction_ids = check.metadata.get("source_contradiction_ids", ())

        if check.answer in ("YES", "NO"):
            # YES or NO answers may resolve contradictions
            resolution_confidence = min(1.0, check.answer_confidence * 0.9)

            # Mark related contradictions as potentially resolvable
            resolvable_ids = tuple(
                cid for cid in related_contradiction_ids
                if cid in self.concept_contradictions
            )

            # Mark unrelated as unresolved
            all_contradiction_ids = tuple(self.concept_contradictions.keys())
            unresolved_ids = tuple(
                cid for cid in all_contradiction_ids
                if cid not in related_contradiction_ids
            )

        else:  # UNCERTAIN
            # UNCERTAIN answers leave all contradictions unresolved
            resolution_confidence = 0.0
            unresolved_ids = tuple(self.concept_contradictions.keys())

        # Create evaluation
        evaluation = ConceptResolutionEvaluation(
            check_id=check.id,
            answer=check.answer or "UNKNOWN",
            answer_confidence=check.answer_confidence or 0.0,
            resolvable_contradiction_ids=resolvable_ids,
            unresolved_contradiction_ids=unresolved_ids,
            requires_additional_check_ids=requires_additional_ids,
            resolution_confidence=resolution_confidence,
            explanation=f"Answer '{check.answer}' with confidence {check.answer_confidence:.2f}",
            metadata={
                "reasoning_level": "concept",
                "iteration": self.iteration,
                "affected_concept_ids": check.metadata.get("affected_concept_ids", ()),
            },
        )

        # Store evaluation (use composite key to avoid duplicates)
        eval_key = f"{check.id}:{check.answer}:{check.answer_confidence}"
        self.concept_resolution_evaluations[eval_key] = evaluation

        # Record event in history (only if not already recorded)
        if eval_key not in self._recorded_resolution_keys:
            evidence = ActivationEvidence(
                edge_id=f"{check.id}:resolution_evaluated",
                reason=f"Concept resolution evaluated: {check.id} → {check.answer}",
                iteration=self.iteration,
                event_type=ActivationEventType.CONCEPT_RESOLUTION_EVALUATED,
                contribution=resolution_confidence,
                metadata={
                    "check_id": check.id,
                    "answer": check.answer,
                    "resolvable_contradiction_ids": resolvable_ids,
                    "unresolved_contradiction_ids": unresolved_ids,
                    "requires_additional_check_ids": requires_additional_ids,
                    "resolution_confidence": resolution_confidence,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_concept_resolution_{eval_key}", evidence
            )
            self._recorded_resolution_keys.add(eval_key)

        return evaluation

    def get_concept_resolution_evaluations(self) -> Dict[str, ConceptResolutionEvaluation]:
        """Get safe copy of resolution evaluations"""
        return dict(self.concept_resolution_evaluations)

    def apply_concept_resolution(
        self,
        resolution_key: Optional[str] = None,
    ) -> Dict[str, DetectedContradiction]:
        """
        Apply contradiction resolution based on an evaluated resolution.

        Changes status from ACTIVE to RESOLVED for contradictions identified
        as resolvable, only if resolution_confidence meets threshold.

        Args:
            resolution_key: Optional key to specific evaluation
                           (check_id:answer:answer_confidence)
                           If None, uses latest evaluation for selected check

        Returns:
            Dict of resolved contradictions (empty if none resolved)

        Raises:
            ValueError: If resolution evaluation not found
        """
        # Determine which evaluation to apply
        evaluation = None

        if resolution_key is not None:
            # Use specific evaluation
            evaluation = self.concept_resolution_evaluations.get(resolution_key)
        else:
            # Use latest evaluation for selected check
            selected = self.get_selected_concept_check()
            if selected is None:
                return {}

            # Find latest evaluation for this check (by iteration order or key order)
            for key, eval_obj in self.concept_resolution_evaluations.items():
                if eval_obj.check_id == selected.id:
                    evaluation = eval_obj
                    break

        if evaluation is None:
            return {}

        # Apply resolution based on threshold
        resolved_contradictions = {}

        # Only resolve contradictions above threshold
        if evaluation.resolution_confidence >= self.concept_resolution_apply_threshold:
            for contradiction_id in evaluation.resolvable_contradiction_ids:
                # Get the contradiction
                contradiction = self.concept_contradictions.get(contradiction_id)
                if contradiction is None:
                    continue

                # Only update if currently ACTIVE
                if contradiction.status != ContradictionStatus.ACTIVE:
                    continue

                # Create updated contradiction with RESOLVED status
                # DetectedContradiction is frozen, use dataclasses.replace to create new instance
                from dataclasses import replace as dataclass_replace
                updated = dataclass_replace(
                    contradiction,
                    status=ContradictionStatus.RESOLVED,
                    last_seen_iteration=self.iteration,
                    metadata={
                        **contradiction.metadata,
                        "resolved_iteration": self.iteration,
                        "resolution_reason": f"Resolved by check '{evaluation.check_id}' with answer '{evaluation.answer}'",
                        "source_check_id": evaluation.check_id,
                        "answer": evaluation.answer,
                        "resolution_confidence": evaluation.resolution_confidence,
                    }
                )

                # Update in storage
                self.concept_contradictions[contradiction_id] = updated
                resolved_contradictions[contradiction_id] = updated

                # Record history event
                evidence = ActivationEvidence(
                    edge_id=f"{contradiction_id}:resolved",
                    reason=f"Contradiction resolved by check '{evaluation.check_id}'",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CONTRADICTION_RESOLVED,
                    contribution=evaluation.resolution_confidence,
                    metadata={
                        "contradiction_id": contradiction_id,
                        "previous_status": contradiction.status.value,
                        "new_status": ContradictionStatus.RESOLVED.value,
                        "source_check_id": evaluation.check_id,
                        "answer": evaluation.answer,
                        "resolution_confidence": evaluation.resolution_confidence,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_contradiction_resolved_{contradiction_id}", evidence
                )

        return resolved_contradictions

    def finalize_answered_concept_check(
        self,
        check_id: Optional[str] = None,
    ) -> Optional[CognitiveCheck]:
        """
        Finalize an answered check after contradiction resolution.

        Transitions ANSWERED → RESOLVED if all related contradictions are RESOLVED.
        UNRESOLVED checks remain UNRESOLVED (UNCERTAIN never finalizes).

        Args:
            check_id: Optional check ID (if None, uses selected check)

        Returns:
            Updated CognitiveCheck or None if no check found

        Raises:
            ValueError: If check in invalid state (PROPOSED, PENDING, etc)
        """
        # Get check
        if check_id is None:
            check = self.get_selected_concept_check()
        else:
            check = self.concept_checks.get(check_id)

        if check is None:
            return None

        # Cannot finalize if not ANSWERED or UNRESOLVED
        if check.status not in (CheckStatus.ANSWERED, CheckStatus.UNRESOLVED):
            if check.status in (CheckStatus.PROPOSED, CheckStatus.PENDING):
                raise ValueError(
                    f"Cannot finalize check '{check.id}' in state {check.status.value}. "
                    f"Check must be ANSWERED or UNRESOLVED."
                )
            # For RESOLVED, INVALIDATED, SKIPPED: return as-is (idempotent)
            return check

        # UNRESOLVED (UNCERTAIN) stays UNRESOLVED
        if check.status == CheckStatus.UNRESOLVED:
            return check

        # For ANSWERED: try to finalize to RESOLVED
        if check.status == CheckStatus.ANSWERED:
            # Get source contradictions
            source_contradiction_ids = check.metadata.get("source_contradiction_ids", ())

            # Check if all contradictions exist and are RESOLVED
            can_finalize = True
            if len(source_contradiction_ids) == 0:
                # No source contradictions: don't auto-finalize
                can_finalize = False
            else:
                for contradiction_id in source_contradiction_ids:
                    contradiction = self.concept_contradictions.get(contradiction_id)
                    if contradiction is None or contradiction.status != ContradictionStatus.RESOLVED:
                        can_finalize = False
                        break

            # Finalize if all conditions met
            if can_finalize:
                from dataclasses import replace as dataclass_replace

                finalized_check = dataclass_replace(
                    check,
                    status=CheckStatus.RESOLVED,
                    metadata={
                        **check.metadata,
                        "finalized": True,
                        "finalized_iteration": self.iteration,
                        "resolution_evaluation_key": f"{check.id}:{check.answer}:{check.answer_confidence}",
                        "resolved_contradiction_ids": source_contradiction_ids,
                        "finalization_reason": f"All {len(source_contradiction_ids)} related contradictions RESOLVED",
                        "reasoning_level": "concept",
                    }
                )

                # Update in storage
                self.concept_checks[check.id] = finalized_check

                # Record event
                evidence = ActivationEvidence(
                    edge_id=f"{check.id}:finalized",
                    reason=f"Concept check finalized: {check.id} → RESOLVED",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CHECK_RESOLVED,
                    contribution=check.answer_confidence or 0.0,
                    metadata={
                        "check_id": check.id,
                        "answer": check.answer,
                        "previous_status": check.status.value,
                        "new_status": CheckStatus.RESOLVED.value,
                        "resolved_contradiction_ids": source_contradiction_ids,
                        "resolution_confidence": check.answer_confidence or 0.0,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_check_finalized_{check.id}", evidence
                )

                return finalized_check

        # Return check unchanged if conditions not met
        return check

    def apply_answer_to_session_evidence(
        self,
        check_id: Optional[str] = None,
    ) -> Optional[SessionEvidenceState]:
        """
        Apply answered check to session-local evidence.

        Updates temporary evidence without modifying permanent GraphState.
        Supports YES/NO/UNCERTAIN semantics with CheckOption polarity overrides.

        Args:
            check_id: Optional check ID (if None, uses selected check)

        Returns:
            Updated SessionEvidenceState or None if no check found/answered

        Raises:
            ValueError: If check state or target invalid
        """
        from dataclasses import replace as dataclass_replace

        # Get check
        if check_id is None:
            check = self.get_selected_concept_check()
        else:
            check = self.concept_checks.get(check_id)

        if check is None:
            return None

        # Check must be ANSWERED or UNRESOLVED (answered)
        if check.status not in (CheckStatus.ANSWERED, CheckStatus.UNRESOLVED):
            raise ValueError(
                f"Cannot apply check '{check.id}' in state {check.status.value}. "
                f"Check must be ANSWERED or UNRESOLVED with an answer."
            )

        # Check must have an answer
        if check.answer is None:
            raise ValueError(f"Check '{check.id}' has no answer recorded.")

        # Check must have confidence
        if check.answer_confidence is None or not (0.0 <= check.answer_confidence <= 1.0):
            raise ValueError(
                f"Check '{check.id}' has invalid confidence: {check.answer_confidence}"
            )

        # Get target node ID from check
        target_node_id = check.metadata.get("target_node_id")
        if target_node_id is None:
            raise ValueError(f"Check '{check.id}' has no target_node_id in metadata.")

        # For Phase 4A: Only single target per check
        if isinstance(target_node_id, (list, tuple)):
            raise ValueError(
                f"Check '{check.id}' has ambiguous target: {target_node_id}. "
                f"Phase 4A requires single target per check."
            )

        # Validate target node exists
        if target_node_id not in self.knowledge_nodes:
            raise ValueError(
                f"Target node '{target_node_id}' not found in knowledge graph."
            )

        # Determine polarity from answer semantics
        polarity = self._determine_polarity_from_answer(check)

        if polarity is None:
            raise ValueError(
                f"Check '{check.id}' answer '{check.answer}' has no valid polarity mapping."
            )

        # Get or create evidence state
        evidence_key = target_node_id
        previous_state = self.session_evidence.get(evidence_key)
        previous_polarity = previous_state.polarity if previous_state else None

        # Check idempotency: if same answer already applied, return unchanged
        if previous_state is not None and previous_state.polarity == polarity:
            return previous_state

        # Create updated evidence state
        updated_evidence = SessionEvidenceState(
            node_id=target_node_id,
            polarity=polarity,
            confidence=check.answer_confidence,
            source_check_id=check.id,
            source_answer=check.answer,
            updated_iteration=self.iteration,
            previous_polarity=previous_polarity,
            metadata={
                "node_type": check.metadata.get("target_node_type", "FEATURE"),
                "reasoning_level": "concept",
                "check_type": check.check_type.value,
                "required_evidence_ids": check.required_evidence_ids,
            },
        )

        # Store updated evidence
        self.session_evidence[evidence_key] = updated_evidence

        # Record event (idempotent: use dedup key)
        event_key = f"{check.id}:{target_node_id}:{polarity.value}"
        if event_key not in self._recorded_evidence_updates:
            evidence = ActivationEvidence(
                edge_id=f"{check.id}→{target_node_id}",
                reason=f"Session evidence updated from check answer: {check.answer}",
                iteration=self.iteration,
                event_type=ActivationEventType.SESSION_EVIDENCE_UPDATED,
                contribution=check.answer_confidence,
                metadata={
                    "node_id": target_node_id,
                    "node_type": updated_evidence.metadata.get("node_type"),
                    "previous_polarity": previous_polarity.value if previous_polarity else None,
                    "new_polarity": polarity.value,
                    "confidence": check.answer_confidence,
                    "source_check_id": check.id,
                    "source_answer": check.answer,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_evidence_updated_{event_key}", evidence
            )
            self._recorded_evidence_updates.add(event_key)

        return updated_evidence

    def _determine_polarity_from_answer(self, check: CognitiveCheck) -> Optional[EvidencePolarity]:
        """
        Determine evidence polarity from answer and CheckOption semantics.

        Tries explicit CheckOption polarity first, then falls back to standard semantics:
        - YES → PRESENT
        - NO → ABSENT
        - UNCERTAIN → UNKNOWN
        """
        if check.answer is None:
            return None

        # Try to extract explicit polarity from CheckOption
        for option in check.answer_options:
            if option.label == check.answer:
                # Check if option has explicit polarity metadata
                expected_direction = option.expected_direction
                if expected_direction:
                    # SUPPORT → PRESENT, INHIBIT → ABSENT
                    if expected_direction == "SUPPORT":
                        return EvidencePolarity.PRESENT
                    elif expected_direction == "INHIBIT":
                        return EvidencePolarity.ABSENT

        # Fall back to standard semantics
        if check.answer == "YES":
            return EvidencePolarity.PRESENT
        elif check.answer == "NO":
            return EvidencePolarity.ABSENT
        elif check.answer in ("UNCERTAIN", "UNKNOWN"):
            return EvidencePolarity.UNKNOWN

        return None

    def get_session_evidence(self) -> Dict[str, SessionEvidenceState]:
        """
        Get safe copy of session evidence.

        Returns:
            Dictionary copy of session_evidence (immutable for caller)
        """
        return dict(self.session_evidence)

    def reevaluate_concepts_from_session_evidence(
        self,
        concept_ids: Optional[List[str]] = None,
    ) -> Dict[str, ConceptReevaluationResult]:
        """
        Re-evaluate concepts based on session evidence without changing GraphState.

        Applies session evidence on top of current state and re-evaluates affected concepts.
        Compares before/after states and stores results.

        Args:
            concept_ids: Optional list of specific concepts to evaluate
                        (if None, determines affected concepts automatically)

        Returns:
            Dictionary of concept_id → ConceptReevaluationResult
        """
        from dataclasses import replace as dataclass_replace

        results: Dict[str, ConceptReevaluationResult] = {}

        # Determine which concepts to re-evaluate
        if concept_ids:
            target_concepts = concept_ids
        else:
            # Determine affected concepts from dependency lookup
            target_concepts = self._get_affected_concepts_for_session_evidence()

        # Re-evaluate each target concept
        for concept_id in target_concepts:
            concept_def = self.concept_engine.get_concept(concept_id)
            if concept_def is None:
                continue

            # Get before state
            previous_evaluation = self.concept_evaluations.get(concept_id)

            # Create modified inputs with session evidence overlay
            modified_activations = self._create_modified_activations_with_evidence()

            # Re-evaluate concept with modified inputs
            new_evaluation = self.concept_engine.evaluate_concept(
                concept_id,
                pattern_evaluations=self.pattern_evaluations,
                node_states=modified_activations,
                context_facts=(),
            )

            if new_evaluation is None:
                continue

            # Compare before/after
            if previous_evaluation is None:
                previous_activation = 0.0
                previous_confidence = 0.0
                previous_status = None
            else:
                previous_activation = previous_evaluation.activation
                previous_confidence = previous_evaluation.confidence
                previous_status = previous_evaluation.status.value if previous_evaluation.status else None

            activation_delta = new_evaluation.activation - previous_activation
            confidence_delta = new_evaluation.confidence - previous_confidence

            # Get changed evidence IDs
            changed_evidence_ids = self._get_changed_evidence_for_concept(concept_id)

            # Create result
            result = ConceptReevaluationResult(
                concept_id=concept_id,
                previous_evaluation=previous_evaluation,
                new_evaluation=new_evaluation,
                activation_delta=activation_delta,
                confidence_delta=confidence_delta,
                previous_status=previous_status,
                new_status=new_evaluation.status.value if new_evaluation.status else "UNKNOWN",
                changed_evidence_ids=tuple(changed_evidence_ids),
                reevaluated_iteration=self.iteration,
                explanation=f"Re-evaluated from {len(changed_evidence_ids)} changed evidence nodes",
                metadata={
                    "reasoning_level": "concept",
                    "evidence_count": len(changed_evidence_ids),
                    "status_changed": previous_status != (new_evaluation.status.value if new_evaluation.status else "UNKNOWN"),
                },
            )

            # Store result
            self.concept_reevaluation_results[concept_id] = result
            results[concept_id] = result

            # Update session concept evaluation
            self.concept_evaluations[concept_id] = new_evaluation

            # Record history events
            self._record_reevaluation_events(result)

        return results

    def _create_modified_activations_with_evidence(self) -> Dict[str, NodeActivationState]:
        """
        Create temporary copy of activations with session evidence overlaid.

        For each SessionEvidenceState:
        - FEATURE PRESENT → activation = confidence, polarity = PRESENT
        - FEATURE ABSENT → confirmed absence
        - FEATURE UNKNOWN → no positive support
        - CONTEXT same treatment
        """
        # Copy current activations
        modified = dict(self.activations)

        # Overlay session evidence
        for node_id, evidence_state in self.session_evidence.items():
            if node_id not in self.knowledge_nodes:
                continue

            # Create or update activation based on evidence
            if evidence_state.polarity == EvidencePolarity.PRESENT:
                # Positive evidence: set activation from confidence
                modified[node_id] = NodeActivationState(
                    node_id=node_id,
                    activation=evidence_state.confidence,
                    previous_activation=self.activations.get(node_id, NodeActivationState(node_id=node_id)).activation,
                    confidence=evidence_state.confidence,
                    attention=0.0,
                    iteration=self.iteration,
                    last_updated=self.iteration,
                    delta=evidence_state.confidence,
                )
            elif evidence_state.polarity == EvidencePolarity.ABSENT:
                # Negative evidence: set low activation
                modified[node_id] = NodeActivationState(
                    node_id=node_id,
                    activation=0.0,
                    previous_activation=self.activations.get(node_id, NodeActivationState(node_id=node_id)).activation,
                    confidence=evidence_state.confidence,
                    attention=0.0,
                    iteration=self.iteration,
                    last_updated=self.iteration,
                    delta=-0.1,
                )
            elif evidence_state.polarity == EvidencePolarity.UNKNOWN:
                # Unknown: no positive support, treat as incomplete data
                modified[node_id] = NodeActivationState(
                    node_id=node_id,
                    activation=0.0,
                    previous_activation=self.activations.get(node_id, NodeActivationState(node_id=node_id)).activation,
                    confidence=0.0,
                    attention=0.0,
                    iteration=self.iteration,
                    last_updated=self.iteration,
                    delta=0.0,
                )

        return modified

    def _get_affected_concepts_for_session_evidence(self) -> List[str]:
        """
        Determine which concepts are affected by session evidence.

        Returns all embedded concepts if dependency lookup is complex.
        """
        # For Phase 4A: Return all concept_ids
        # (full dependency lookup deferred to Phase 4B)
        return list(self.concept_engine.concepts.keys())

    def _get_changed_evidence_for_concept(self, concept_id: str) -> List[str]:
        """
        Get list of evidence nodes that changed for this concept.

        Returns all session_evidence node_ids as changed (simplified for Phase 4A).
        Full dependency lookup deferred to Phase 4B.
        """
        # Technical debt: Full dependency lookup not yet implemented
        # For now, return all session evidence node IDs
        return list(self.session_evidence.keys())

    def _record_reevaluation_events(self, result: ConceptReevaluationResult) -> None:
        """Record history events for concept re-evaluation."""
        # CONCEPT_REEVALUATED event
        dedup_key = f"{result.concept_id}:reevaluated:{self.iteration}"
        if dedup_key not in self._recorded_reevaluation_keys:
            evidence = ActivationEvidence(
                edge_id=f"{result.concept_id}:reevaluated",
                reason=f"Concept re-evaluated from session evidence",
                iteration=self.iteration,
                event_type=ActivationEventType.CONCEPT_REEVALUATED,
                contribution=result.new_evaluation.activation,
                metadata={
                    "concept_id": result.concept_id,
                    "changed_evidence_ids": result.changed_evidence_ids,
                    "previous_activation": result.new_evaluation.activation - result.activation_delta,
                    "new_activation": result.new_evaluation.activation,
                    "activation_delta": result.activation_delta,
                    "previous_confidence": result.new_evaluation.confidence - result.confidence_delta,
                    "new_confidence": result.new_evaluation.confidence,
                    "confidence_delta": result.confidence_delta,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_concept_reevaluated_{result.concept_id}", evidence
            )
            self._recorded_reevaluation_keys.add(dedup_key)

        # CONCEPT_ACTIVATION_CHANGED event (only if activation changed)
        if abs(result.activation_delta) > 0.001:
            activation_key = f"{result.concept_id}:activation:{self.iteration}"
            if activation_key not in self._recorded_reevaluation_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{result.concept_id}:activation_changed",
                    reason=f"Concept activation changed from session evidence",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_ACTIVATION_CHANGED,
                    contribution=result.activation_delta,
                    metadata={
                        "concept_id": result.concept_id,
                        "previous_activation": result.new_evaluation.activation - result.activation_delta,
                        "new_activation": result.new_evaluation.activation,
                        "activation_delta": result.activation_delta,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_activation_changed_{result.concept_id}", evidence
                )
                self._recorded_reevaluation_keys.add(activation_key)

        # CONCEPT_STATUS_CHANGED event (only if status changed)
        if result.previous_status != result.new_status:
            status_key = f"{result.concept_id}:status:{self.iteration}"
            if status_key not in self._recorded_reevaluation_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{result.concept_id}:status_changed",
                    reason=f"Concept status changed: {result.previous_status} → {result.new_status}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_STATUS_CHANGED,
                    contribution=result.new_evaluation.activation,
                    metadata={
                        "concept_id": result.concept_id,
                        "previous_status": result.previous_status,
                        "new_status": result.new_status,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_status_changed_{result.concept_id}", evidence
                )
                self._recorded_reevaluation_keys.add(status_key)

    def get_concept_reevaluation_results(self) -> Dict[str, ConceptReevaluationResult]:
        """
        Get safe copy of concept reevaluation results.

        Returns:
            Dictionary copy of concept_reevaluation_results
        """
        return dict(self.concept_reevaluation_results)

    def reevaluate_concepts_from_pattern_evaluations(
        self,
        concept_ids: Optional[List[str]] = None,
    ) -> Dict[str, ConceptReevaluationResult]:
        """Re-evaluate concepts from updated pattern evaluations (Phase 4B Part 3)

        Uses existing pattern_evaluations as input to ConceptEngine to obtain
        session-local concept evaluations. Compares before/after states and stores results.

        Args:
            concept_ids: Specific concepts to re-evaluate, or None for all registered

        Returns:
            Dict[concept_id → ConceptReevaluationResult] with changes tracked
        """
        # Store before-state
        previous_evaluations = dict(self.concept_evaluations)

        # Re-evaluate concepts with updated pattern evaluations
        new_evaluations = {}

        # Get all registered concepts from concept_engine
        all_concepts = self.concept_engine.concepts.copy() if hasattr(self.concept_engine, 'concepts') else {}

        # If concept_ids specified, filter to those
        concepts_to_evaluate = all_concepts
        if concept_ids:
            concepts_to_evaluate = {cid: all_concepts[cid] for cid in concept_ids if cid in all_concepts}

        # Re-evaluate each concept using updated pattern evaluations
        for concept_id, concept_def in concepts_to_evaluate.items():
            # Call existing concept engine with current pattern evaluations
            new_eval = self.concept_engine.evaluate_concept(
                concept_id,
                pattern_evaluations=self.pattern_evaluations,
                node_states=self.activations,
                context_facts=self.context_engine.get_active_context(),
            )
            new_evaluations[concept_id] = new_eval

        # Compare and store results
        results = {}
        for concept_id, new_eval in new_evaluations.items():
            prev_eval = previous_evaluations.get(concept_id)

            # Calculate deltas
            new_activation = new_eval.activation if new_eval else 0.0
            prev_activation = prev_eval.activation if prev_eval else 0.0
            activation_delta = new_activation - prev_activation

            new_confidence = new_eval.confidence if new_eval else 0.0
            prev_confidence = prev_eval.confidence if prev_eval else 0.0
            confidence_delta = new_confidence - prev_confidence

            new_status = new_eval.status.value if new_eval and new_eval.status else "unknown"
            prev_status = prev_eval.status.value if prev_eval and prev_eval.status else "unknown"

            # Identify changed patterns
            changed_patterns = set()
            if new_eval and prev_eval:
                new_pattern_ids = set(new_eval.source_pattern_ids)
                prev_pattern_ids = set(prev_eval.source_pattern_ids)
                changed_patterns = new_pattern_ids.symmetric_difference(prev_pattern_ids)

            # Create result
            result = ConceptReevaluationResult(
                concept_id=concept_id,
                previous_evaluation=prev_eval,
                new_evaluation=new_eval,
                activation_delta=activation_delta,
                confidence_delta=confidence_delta,
                previous_status=prev_status,
                new_status=new_status,
                changed_evidence_ids=tuple(changed_patterns),
                reevaluated_iteration=self.iteration,
            )

            results[concept_id] = result

            # Store in session
            self.concept_reevaluation_results[concept_id] = result

            # Update session concept_evaluations with new result
            if new_eval:
                self.concept_evaluations[concept_id] = new_eval

            # Record history events
            event_key = f"{concept_id}:CONCEPT_REEVALUATED:{self.iteration}"
            if event_key not in self._recorded_reevaluation_keys:
                evidence = ActivationEvidence(
                    edge_id=f"concept:{concept_id}",
                    reason=f"Re-evaluated from pattern evaluations",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_REEVALUATED,
                    contribution=activation_delta,
                    metadata={
                        "concept_id": concept_id,
                        "changed_pattern_ids": list(changed_patterns),
                        "previous_activation": prev_activation,
                        "new_activation": new_activation,
                        "activation_delta": activation_delta,
                        "previous_confidence": prev_confidence,
                        "new_confidence": new_confidence,
                        "confidence_delta": confidence_delta,
                        "previous_status": prev_status,
                        "new_status": new_status,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(f"_concept_{concept_id}", evidence)
                self._recorded_reevaluation_keys.add(event_key)

            # Record activation change event
            if abs(activation_delta) > 0.0001:  # Account for floating point precision
                change_key = f"{concept_id}:CONCEPT_ACTIVATION_CHANGED:{self.iteration}"
                if change_key not in self._recorded_reevaluation_keys:
                    evidence = ActivationEvidence(
                        edge_id=f"concept:{concept_id}:activation",
                        reason=f"Activation changed from {prev_activation:.2f} to {new_activation:.2f}",
                        iteration=self.iteration,
                        event_type=ActivationEventType.CONCEPT_ACTIVATION_CHANGED,
                        contribution=activation_delta,
                        metadata={
                            "concept_id": concept_id,
                            "previous_activation": prev_activation,
                            "new_activation": new_activation,
                            "activation_delta": activation_delta,
                            "reasoning_level": "concept",
                        },
                    )
                    self.history.record_activation_event(f"_concept_{concept_id}", evidence)
                    self._recorded_reevaluation_keys.add(change_key)

            # Record status change event
            if prev_status != new_status:
                status_key = f"{concept_id}:CONCEPT_STATUS_CHANGED:{self.iteration}"
                if status_key not in self._recorded_reevaluation_keys:
                    evidence = ActivationEvidence(
                        edge_id=f"concept:{concept_id}:status",
                        reason=f"Status changed from {prev_status} to {new_status}",
                        iteration=self.iteration,
                        event_type=ActivationEventType.CONCEPT_STATUS_CHANGED,
                        contribution=0.0,
                        metadata={
                            "concept_id": concept_id,
                            "previous_status": prev_status,
                            "new_status": new_status,
                            "reasoning_level": "concept",
                        },
                    )
                    self.history.record_activation_event(f"_concept_{concept_id}", evidence)
                    self._recorded_reevaluation_keys.add(status_key)

        return results

    def get_reactive_reasoning_step_results(self) -> Dict[str, ReactiveReasoningStepResult]:
        """Get safe copy of reactive reasoning step results (Phase 4C Part 1)."""
        return dict(self.reactive_reasoning_step_results)

    def get_reasoning_decision(self) -> Optional['ReasoningDecision']:
        """Get safe copy of reasoning decision (Phase 4C Part 2)."""
        return self.reasoning_decision

    def get_hypothesis_evaluations(self) -> Dict[str, HypothesisEvaluation]:
        """Get safe copy of hypothesis evaluations (Phase 5A Part 1)."""
        return dict(self.hypothesis_evaluations)

    def get_differential_evaluation(self) -> Optional[DifferentialEvaluation]:
        """Get differential evaluation (Phase 5A Part 2)."""
        return self.differential_evaluation

    def get_diagnostic_reasoning_summary(self) -> Optional[DiagnosticReasoningSummary]:
        """Get diagnostic reasoning summary (Phase 5A Part 3)."""
        return self.diagnostic_reasoning_summary

    def run_one_reactive_reasoning_step(
        self,
        check_id: Optional[str] = None,
    ) -> Optional[ReactiveReasoningStepResult]:
        """Execute one controlled reactive reasoning step (Phase 4C Part 1)

        Orchestrates the complete evidence→pattern→concept→contradiction→check→focus
        cycle after a doctor answers a check.

        Args:
            check_id: Specific check to process, or None (uses CurrentFocus selected check)

        Returns:
            ReactiveReasoningStepResult with complete step outcome, or None if no check selected
        """
        from .reactive_step import run_one_reactive_reasoning_step as _run_step

        return _run_step(self, check_id)

    def evaluate_reasoning_state(
        self,
        config: Optional[ReasoningDecisionConfig] = None,
    ) -> ReasoningDecision:
        """Evaluate whether to continue questioning or proceed to hypotheses (Phase 4C Part 2)

        Analyzes current reasoning state and determines if enough information has been gathered
        to proceed with generating diagnostic hypotheses, or if more questions are needed.

        This method is observe-only: it does not modify any session state.

        Args:
            config: ReasoningDecisionConfig with thresholds, or None (uses defaults)

        Returns:
            ReasoningDecision with decision type and detailed reasoning
        """
        cfg = config or ReasoningDecisionConfig()

        # Get current state
        active_contradictions = len([c for c in self.concept_contradictions.values()
                                    if c.status == ContradictionStatus.ACTIVE])
        pending_checks = len([ch for ch in self.concept_checks.values()
                             if ch.status == CheckStatus.PROPOSED])
        active_concepts = len([ce for ce in self.concept_evaluations.values()
                              if ce and ce.activation > 0.0])
        high_confidence_concepts = len([ce for ce in self.concept_evaluations.values()
                                       if ce and ce.activation >= cfg.high_confidence_threshold])

        # Estimate information gain from pending checks
        estimated_information_gain = 0.0
        if pending_checks > 0:
            estimated_information_gain = min(0.5, pending_checks * 0.1)

        # Determine decision using simple transparent rules
        decision_type = ReasoningDecisionType.CONTINUE_QUESTIONING
        reason = ""
        confidence = 0.5

        # Rule 1: If ACTIVE contradictions exist, must continue questioning
        if active_contradictions > 0:
            decision_type = ReasoningDecisionType.CONTINUE_QUESTIONING
            reason = f"Active contradictions detected ({active_contradictions}). " \
                     f"Must continue questioning to resolve."
            confidence = 0.9

        # Rule 2: If pending checks exist, should continue questioning
        elif pending_checks >= cfg.minimum_pending_checks:
            decision_type = ReasoningDecisionType.CONTINUE_QUESTIONING
            reason = f"Pending checks available ({pending_checks}). " \
                     f"Continuing to gather information."
            confidence = 0.85

        # Rule 3: No contradictions, no pending checks, have active concepts with high confidence
        elif (active_contradictions == 0 and pending_checks == 0 and
              active_concepts >= cfg.minimum_active_concepts and
              high_confidence_concepts > 0):
            decision_type = ReasoningDecisionType.READY_FOR_HYPOTHESES
            reason = f"No active contradictions, no pending checks. " \
                     f"{active_concepts} active concepts with {high_confidence_concepts} high-confidence. " \
                     f"Ready to generate hypotheses."
            confidence = 0.85

        # Rule 4: Insufficient data - too few active concepts
        elif active_concepts < cfg.minimum_active_concepts:
            decision_type = ReasoningDecisionType.INSUFFICIENT_DATA
            reason = f"Insufficient data: only {active_concepts} active concepts. " \
                     f"Minimum required: {cfg.minimum_active_concepts}. " \
                     f"Need more focused questioning."
            confidence = 0.75

        # Rule 5: Insufficient data - active concepts but none with high confidence
        elif high_confidence_concepts == 0 and active_concepts > 0:
            decision_type = ReasoningDecisionType.INSUFFICIENT_DATA
            reason = f"Insufficient confidence: {active_concepts} concepts active but none above " \
                     f"confidence threshold {cfg.high_confidence_threshold}. Need more confirmatory evidence."
            confidence = 0.7

        # Rule 6: No active concepts and no pending checks - insufficient data
        elif active_concepts == 0:
            decision_type = ReasoningDecisionType.INSUFFICIENT_DATA
            reason = f"Insufficient data: no active concepts. Need more investigation to identify patterns."
            confidence = 0.7

        # Determine recommended next check
        recommended_next_check_id = None
        recommended_next_focus = None

        if decision_type == ReasoningDecisionType.CONTINUE_QUESTIONING:
            # Try to get next check from current focus or selection
            current_focus = self.get_current_focus()
            if current_focus:
                recommended_next_focus = current_focus.focus_id

            # Try to select next check if not already focused
            if not recommended_next_check_id and self.concept_checks:
                next_check = self.select_next_concept_check()
                if next_check:
                    recommended_next_check_id = next_check.id
                    if not recommended_next_focus:
                        recommended_next_focus = next_check.id

        # Create immutable result
        result = ReasoningDecision(
            decision=decision_type,
            reason=reason,
            confidence=confidence,
            active_contradictions=active_contradictions,
            pending_checks=pending_checks,
            active_concepts=active_concepts,
            high_confidence_concepts=high_confidence_concepts,
            estimated_information_gain=estimated_information_gain,
            recommended_next_check_id=recommended_next_check_id,
            recommended_next_focus=recommended_next_focus,
            iteration=self.iteration,
            metadata={
                "decision_type": decision_type.value,
                "reasoning_level": "executive",
                "decision_confidence": confidence,
                "active_contradictions": active_contradictions,
                "pending_checks": pending_checks,
                "active_concepts": active_concepts,
                "high_confidence_concepts": high_confidence_concepts,
            },
        )

        # Store result
        self.reasoning_decision = result

        # Record event
        event_type = {
            ReasoningDecisionType.CONTINUE_QUESTIONING: ActivationEventType.REASONING_CONTINUE_QUESTIONING,
            ReasoningDecisionType.READY_FOR_HYPOTHESES: ActivationEventType.REASONING_READY_FOR_HYPOTHESES,
            ReasoningDecisionType.INSUFFICIENT_DATA: ActivationEventType.REASONING_INSUFFICIENT_DATA,
        }.get(decision_type, ActivationEventType.REASONING_DECISION_EVALUATED)

        evidence = ActivationEvidence(
            edge_id=f"reasoning:decision:{decision_type.value}",
            reason=reason,
            iteration=self.iteration,
            event_type=event_type,
            contribution=confidence,
            metadata={
                "decision": decision_type.value,
                "reason": reason,
                "confidence": confidence,
                "active_contradictions": active_contradictions,
                "pending_checks": pending_checks,
                "active_concepts": active_concepts,
                "high_confidence_concepts": high_confidence_concepts,
                "estimated_information_gain": estimated_information_gain,
                "recommended_next_check_id": recommended_next_check_id,
                "reasoning_level": "executive",
            },
        )
        self.history.record_activation_event(
            f"_reasoning_decision_{self.iteration}", evidence
        )

        return result

    def evaluate_hypotheses(
        self,
        hypothesis_ids: Optional[List[str]] = None,
        force: bool = False,
    ) -> Dict[str, HypothesisEvaluation]:
        """Evaluate hypotheses from active concepts, patterns, and features (Phase 5A Part 1)

        Assesses each hypothesis based on supporting and conflicting evidence from current
        session state. Does NOT finalize diagnoses or generate reports.

        Precondition: By default, only allows evaluation if reasoning_decision == READY_FOR_HYPOTHESES.
        Use force=True for testing and manual debugging.

        Args:
            hypothesis_ids: Specific hypothesis IDs to evaluate, or None (all in graph)
            force: If True, bypass gate check (testing only)

        Returns:
            Dict mapping hypothesis_id to HypothesisEvaluation

        Raises:
            ValueError: If gate check fails and force=False
        """
        # Gate check
        if not force:
            if self.reasoning_decision is None:
                raise ValueError(
                    "Cannot evaluate hypotheses: reasoning_decision not yet evaluated. "
                    "Run evaluate_reasoning_state() first."
                )
            if self.reasoning_decision.decision != ReasoningDecisionType.READY_FOR_HYPOTHESES:
                raise ValueError(
                    f"Cannot evaluate hypotheses: reasoning gate is {self.reasoning_decision.decision.value}, "
                    f"not READY_FOR_HYPOTHESES. Use force=True for testing."
                )

        # Get hypothesis IDs from graph if not provided
        if hypothesis_ids is None:
            # Try to get from graph_state if available
            hypothesis_ids = []
            if hasattr(self, 'knowledge_nodes'):
                for node_id, node in self.knowledge_nodes.items():
                    if node.type == NodeType.HYPOTHESIS or node.type == NodeType.DIAGNOSIS:
                        hypothesis_ids.append(node_id)

        if not hypothesis_ids:
            return {}

        # Use HypothesisEngine to evaluate
        from .hypothesis_engine import HypothesisEngine

        engine = HypothesisEngine()

        # Get graph edges from knowledge graph if available
        graph_edges = []
        if hasattr(self, '_graph_edges'):
            graph_edges = self._graph_edges

        # Prepare graph_state-like object
        class GraphStateLike:
            def __init__(self, knowledge_nodes):
                self.knowledge_nodes = knowledge_nodes

            def get_activation(self, node_id):
                # Return activation from effective evidence if available
                # Otherwise 0
                return 0.0

        graph_state_like = GraphStateLike(self.knowledge_nodes)

        # Get active contradictions
        active_contradictions = {
            c_id: {"related_ids": (c.left_entity_id, c.right_entity_id)}
            for c_id, c in self.concept_contradictions.items()
            if c.status == ContradictionStatus.ACTIVE
        }

        # Evaluate
        results = engine.evaluate_hypotheses(
            hypothesis_ids=hypothesis_ids,
            concept_evaluations=self.concept_evaluations,
            pattern_evaluations=self.pattern_evaluations,
            active_contradictions=active_contradictions,
            graph_edges=graph_edges,
            graph_state=graph_state_like,
            session_history=self.history,
            current_iteration=self.iteration,
        )

        # Store results
        for hyp_id, evaluation in results.items():
            self.hypothesis_evaluations[hyp_id] = evaluation

            # Record event
            evidence = ActivationEvidence(
                edge_id=f"hypothesis:{hyp_id}:evaluated",
                reason=f"Hypothesis evaluated: {evaluation.explanation}",
                iteration=self.iteration,
                event_type=ActivationEventType.HYPOTHESIS_EVALUATED,
                contribution=evaluation.activation,
                metadata={
                    "hypothesis_id": hyp_id,
                    "activation": evaluation.activation,
                    "confidence": evaluation.confidence,
                    "status": evaluation.status.value,
                    "supporting_features": len(evaluation.supporting_feature_ids),
                    "conflicting_evidence": len(evaluation.conflicting_evidence_ids),
                    "reasoning_level": "hypothesis",
                },
            )
            self.history.record_activation_event(f"_hypothesis_{hyp_id}", evidence)

        # Detect leading hypothesis and competition
        if results:
            self._detect_hypothesis_competition(results)

        return results

    def _detect_hypothesis_competition(self, evaluations: Dict[str, HypothesisEvaluation]) -> None:
        """Detect and record hypothesis competition."""
        if not evaluations:
            return

        # Sort by activation
        sorted_hyps = sorted(
            evaluations.items(),
            key=lambda x: x[1].activation,
            reverse=True
        )

        if len(sorted_hyps) < 2:
            # Single hypothesis - mark as leading if sufficient confidence
            hyp_id, eval = sorted_hyps[0]
            if eval.confidence >= self.hypothesis_engine_config.minimum_confidence_for_leading:
                # Record leading event
                evidence = ActivationEvidence(
                    edge_id=f"hypothesis:{hyp_id}:leading",
                    reason=f"Hypothesis {hyp_id} selected as leading",
                    iteration=self.iteration,
                    event_type=ActivationEventType.HYPOTHESIS_LEADING_SELECTED,
                    contribution=eval.activation,
                    metadata={
                        "hypothesis_id": hyp_id,
                        "activation": eval.activation,
                        "confidence": eval.confidence,
                        "reasoning_level": "hypothesis",
                    },
                )
                self.history.record_activation_event(f"_hypothesis_leading_{hyp_id}", evidence)
            return

        # Multiple hypotheses - check for competition
        top_activation = sorted_hyps[0][1].activation
        second_activation = sorted_hyps[1][1].activation
        margin = top_activation - second_activation

        if margin < self.hypothesis_engine_config.leading_margin_threshold:
            # Competition detected
            evidence = ActivationEvidence(
                edge_id=f"hypothesis:competition",
                reason=f"Hypothesis competition: margin={margin:.3f}",
                iteration=self.iteration,
                event_type=ActivationEventType.HYPOTHESIS_COMPETITION_DETECTED,
                contribution=0.5,
                metadata={
                    "top_hypothesis": sorted_hyps[0][0],
                    "second_hypothesis": sorted_hyps[1][0],
                    "top_activation": top_activation,
                    "second_activation": second_activation,
                    "margin": margin,
                    "reasoning_level": "hypothesis",
                },
            )
            self.history.record_activation_event("_hypothesis_competition", evidence)
        else:
            # Clear winner
            hyp_id, eval = sorted_hyps[0]
            if eval.confidence >= self.hypothesis_engine_config.minimum_confidence_for_leading:
                evidence = ActivationEvidence(
                    edge_id=f"hypothesis:{hyp_id}:leading",
                    reason=f"Hypothesis {hyp_id} selected as leading",
                    iteration=self.iteration,
                    event_type=ActivationEventType.HYPOTHESIS_LEADING_SELECTED,
                    contribution=eval.activation,
                    metadata={
                        "hypothesis_id": hyp_id,
                        "activation": eval.activation,
                        "confidence": eval.confidence,
                        "margin": margin,
                        "reasoning_level": "hypothesis",
                    },
                )
                self.history.record_activation_event(f"_hypothesis_leading_{hyp_id}", evidence)

    def build_differential(
        self,
        hypothesis_ids: Optional[List[str]] = None,
    ) -> DifferentialEvaluation:
        """Build ranked differential from hypothesis evaluations (Phase 5A Part 2)

        Transforms session-local HypothesisEvaluations into transparent ranked list.
        Does NOT finalize diagnosis or generate reports.

        Precondition: hypothesis_evaluations must already be populated.

        Args:
            hypothesis_ids: Optional list to filter candidates, or None (use all)

        Returns:
            DifferentialEvaluation with ranked candidates

        Raises:
            ValueError: If hypothesis_evaluations are empty
        """
        if not self.hypothesis_evaluations:
            raise ValueError("Cannot build differential: hypothesis_evaluations empty")

        # Filter if specific IDs requested
        if hypothesis_ids:
            evals_to_rank = {
                hid: self.hypothesis_evaluations[hid]
                for hid in hypothesis_ids
                if hid in self.hypothesis_evaluations
            }
        else:
            evals_to_rank = self.hypothesis_evaluations

        if not evals_to_rank:
            raise ValueError("No hypothesis evaluations found for requested IDs")

        # Use DifferentialRanker
        from .differential_ranker import DifferentialRanker

        ranker = DifferentialRanker(self.differential_ranking_config)

        # Get active contradictions
        active_contradictions = {
            c_id: {"related_ids": ()}
            for c_id, c in self.concept_contradictions.items()
            if c.status == ContradictionStatus.ACTIVE
        }

        # Build differential
        differential = ranker.build_differential(
            hypothesis_evaluations=evals_to_rank,
            active_contradictions=active_contradictions,
            current_iteration=self.iteration,
        )

        # Store result
        self.differential_evaluation = differential

        # Record event
        evidence = ActivationEvidence(
            edge_id="differential:evaluated",
            reason=f"Differential built with {len(differential.candidates)} candidates",
            iteration=self.iteration,
            event_type=ActivationEventType.DIFFERENTIAL_EVALUATED,
            contribution=differential.confidence_in_ranking,
            metadata={
                "candidate_count": len(differential.candidates),
                "leading_hypothesis_id": differential.leading_hypothesis_id,
                "competing_count": len(differential.competing_hypothesis_ids),
                "ranking_is_stable": differential.ranking_is_stable,
                "ready_for_summary": differential.ready_for_summary,
                "reasoning_level": "differential",
            },
        )
        self.history.record_activation_event("_differential_evaluated", evidence)

        # Record competition if detected
        if differential.competing_hypothesis_ids:
            evidence = ActivationEvidence(
                edge_id="differential:competition",
                reason=f"Competition: {len(differential.competing_hypothesis_ids)} candidates",
                iteration=self.iteration,
                event_type=ActivationEventType.DIFFERENTIAL_COMPETITION_DETECTED,
                contribution=0.5,
                metadata={
                    "competing_hypothesis_ids": list(differential.competing_hypothesis_ids),
                    "ranking_is_stable": differential.ranking_is_stable,
                    "reasoning_level": "differential",
                },
            )
            self.history.record_activation_event("_differential_competition", evidence)

        # Record leading selection if determined
        if differential.leading_hypothesis_id:
            evidence = ActivationEvidence(
                edge_id=f"differential:leading:{differential.leading_hypothesis_id}",
                reason=f"Leading: {differential.leading_hypothesis_id}",
                iteration=self.iteration,
                event_type=ActivationEventType.DIFFERENTIAL_LEADING_IDENTIFIED,
                contribution=differential.confidence_in_ranking,
                metadata={
                    "leading_hypothesis_id": differential.leading_hypothesis_id,
                    "reasoning_level": "differential",
                },
            )
            self.history.record_activation_event("_differential_leading", evidence)

        # Record not ready if applicable
        if not differential.ready_for_summary:
            evidence = ActivationEvidence(
                edge_id="differential:not_ready",
                reason="Differential not ready for summary",
                iteration=self.iteration,
                event_type=ActivationEventType.DIFFERENTIAL_NOT_READY,
                contribution=0.0,
                metadata={
                    "ranking_is_stable": differential.ranking_is_stable,
                    "unresolved_contradictions": len(differential.unresolved_contradiction_ids),
                    "reasoning_level": "differential",
                },
            )
            self.history.record_activation_event("_differential_not_ready", evidence)

        return differential

    def build_diagnostic_reasoning_summary(self) -> DiagnosticReasoningSummary:
        """Build structured diagnostic reasoning summary (Phase 5A Part 3)

        Transforms DifferentialEvaluation into structured readiness summary.
        Does NOT create final diagnosis or generate reports.

        Precondition: differential_evaluation must already be populated.

        Returns:
            DiagnosticReasoningSummary with readiness state

        Raises:
            ValueError: If differential_evaluation is empty
        """
        if not self.differential_evaluation:
            raise ValueError(
                "Cannot build diagnostic summary: differential_evaluation not available. "
                "Run build_differential() first."
            )

        # Use DiagnosticSummaryEngine
        from .diagnostic_summary_engine import DiagnosticSummaryEngine

        engine = DiagnosticSummaryEngine(self.diagnostic_summary_config)

        # Get active contradictions
        active_contradictions = {
            c_id: {
                "related_ids": (),
                "severity": c.severity.value if hasattr(c, 'severity') else "medium",
            }
            for c_id, c in self.concept_contradictions.items()
            if c.status == ContradictionStatus.ACTIVE
        }

        # Get current focus check ID
        current_focus = self.get_current_focus()
        current_focus_check_id = None
        if current_focus:
            current_focus_check_id = current_focus.focus_id

        # Build summary
        summary = engine.build_summary(
            differential_evaluation=self.differential_evaluation,
            reasoning_decision=self.reasoning_decision,
            active_contradictions=active_contradictions,
            current_focus_check_id=current_focus_check_id,
            current_iteration=self.iteration,
        )

        # Store result
        self.diagnostic_reasoning_summary = summary

        # Record event
        evidence = ActivationEvidence(
            edge_id="diagnostic:summary:built",
            reason=f"Diagnostic summary built: {summary.summary_status.value}",
            iteration=self.iteration,
            event_type=ActivationEventType.DIAGNOSTIC_SUMMARY_BUILT,
            contribution=summary.ranking_confidence,
            metadata={
                "summary_status": summary.summary_status.value,
                "recommended_action": summary.recommended_action.value,
                "leading_hypothesis_id": summary.leading_hypothesis_id,
                "competing_count": len(summary.competing_hypothesis_ids),
                "candidate_count": len(self.differential_evaluation.candidates),
                "unresolved_contradictions": len(summary.unresolved_contradiction_ids),
                "reasoning_level": "diagnostic_summary",
            },
        )
        self.history.record_activation_event("_diagnostic_summary_built", evidence)

        # Record status-specific events
        if summary.summary_status == DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE:
            evidence = ActivationEvidence(
                edge_id=f"diagnostic:leading:{summary.leading_hypothesis_id}",
                reason=f"Leading available: {summary.leading_hypothesis_id}",
                iteration=self.iteration,
                event_type=ActivationEventType.DIAGNOSTIC_LEADING_AVAILABLE,
                contribution=summary.leading_confidence,
                metadata={
                    "leading_hypothesis_id": summary.leading_hypothesis_id,
                    "reasoning_level": "diagnostic_summary",
                },
            )
            self.history.record_activation_event("_diagnostic_leading_available", evidence)

        elif summary.summary_status == DiagnosticSummaryStatus.DIFFERENTIAL_ONLY:
            evidence = ActivationEvidence(
                edge_id="diagnostic:differential",
                reason=f"Differential available: {len(self.differential_evaluation.candidates)} candidates",
                iteration=self.iteration,
                event_type=ActivationEventType.DIAGNOSTIC_DIFFERENTIAL_AVAILABLE,
                contribution=summary.ranking_confidence,
                metadata={
                    "candidate_count": len(self.differential_evaluation.candidates),
                    "reasoning_level": "diagnostic_summary",
                },
            )
            self.history.record_activation_event("_diagnostic_differential_available", evidence)

        elif summary.summary_status == DiagnosticSummaryStatus.BLOCKED_BY_CONTRADICTION:
            evidence = ActivationEvidence(
                edge_id="diagnostic:blocked",
                reason="Diagnostic summary blocked by contradiction",
                iteration=self.iteration,
                event_type=ActivationEventType.DIAGNOSTIC_SUMMARY_BLOCKED,
                contribution=0.0,
                metadata={
                    "unresolved_contradictions": len(summary.unresolved_contradiction_ids),
                    "reasoning_level": "diagnostic_summary",
                },
            )
            self.history.record_activation_event("_diagnostic_blocked", evidence)

        elif summary.summary_status == DiagnosticSummaryStatus.INSUFFICIENT_DATA:
            evidence = ActivationEvidence(
                edge_id="diagnostic:insufficient",
                reason="Insufficient data for diagnostic summary",
                iteration=self.iteration,
                event_type=ActivationEventType.DIAGNOSTIC_DATA_INSUFFICIENT,
                contribution=0.0,
                metadata={
                    "ranking_confidence": summary.ranking_confidence,
                    "unresolved_contradictions": len(summary.unresolved_contradiction_ids),
                    "reasoning_level": "diagnostic_summary",
                },
            )
            self.history.record_activation_event("_diagnostic_insufficient_data", evidence)

        return summary

    def run_diagnostic_orchestrator(self) -> DiagnosticOrchestratorResult:
        """Run diagnostic orchestrator coordinating all decision components (Phase 5A Part 4)

        Pure orchestration layer - calls existing methods in correct sequence.
        Does NOT create new logic or algorithms.

        Flow:
        1. evaluate_reasoning_decision() - gate check
        2. If CONTINUE_QUESTIONING → return ASK_QUESTION
        3. If READY_FOR_HYPOTHESES → evaluate_hypotheses() → build_differential() → build_diagnostic_reasoning_summary()
        4. If INSUFFICIENT_DATA → return REQUEST_MORE_DATA

        Returns:
            DiagnosticOrchestratorResult with orchestration outcome
        """
        # Step 1: Evaluate reasoning state
        reasoning_decision = self.evaluate_reasoning_state()

        # Get current selected check and focus
        selected_check = self.get_selected_concept_check()
        current_focus = None
        focus_obj = self.get_current_focus()
        if focus_obj:
            current_focus = (focus_obj.focus_id, focus_obj.focus_type.value if hasattr(focus_obj.focus_type, 'value') else str(focus_obj.focus_type))

        # Empty hypothesis/differential/summary initially
        hypothesis_evals = {}
        differential = None
        summary = None

        # Step 2-4: Route based on decision
        if reasoning_decision.decision == ReasoningDecisionType.CONTINUE_QUESTIONING:
            # Continue questioning - don't run hypothesis engine
            next_action = OrchestratorNextAction.ASK_QUESTION

        elif reasoning_decision.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES:
            # Run full diagnostic pipeline
            next_action = OrchestratorNextAction.PRESENT_DIAGNOSIS

            # Evaluate hypotheses
            hypothesis_evals = self.evaluate_hypotheses(force=True)

            # Build differential from hypotheses
            if hypothesis_evals:
                differential = self.build_differential()

            # Build diagnostic summary from differential
            if differential:
                summary = self.build_diagnostic_reasoning_summary()

        elif reasoning_decision.decision == ReasoningDecisionType.INSUFFICIENT_DATA:
            # Insufficient data - stop
            next_action = OrchestratorNextAction.REQUEST_MORE_DATA

        else:
            # Unknown state - treat as insufficient data
            next_action = OrchestratorNextAction.REQUEST_MORE_DATA

        # Build explanation
        explanation = self._build_orchestrator_explanation(
            reasoning_decision,
            next_action,
            hypothesis_evals,
            differential,
            summary,
        )

        # Create immutable result referencing existing components
        result = DiagnosticOrchestratorResult(
            next_action=next_action,
            reasoning_decision=reasoning_decision,
            hypothesis_evaluations=hypothesis_evals,
            differential_evaluation=differential,
            diagnostic_summary=summary,
            selected_check=selected_check,
            current_focus=current_focus,
            evaluated_iteration=self.iteration,
            explanation=explanation,
            metadata={
                "next_action": next_action.value,
                "reasoning_decision": reasoning_decision.decision.value,
                "hypothesis_count": len(hypothesis_evals),
                "differential_ready": differential is not None and differential.ready_for_summary,
                "summary_status": summary.summary_status.value if summary else None,
                "reasoning_level": "orchestrator",
            },
        )

        return result

    def _build_orchestrator_explanation(
        self,
        reasoning_decision: ReasoningDecision,
        next_action: OrchestratorNextAction,
        hypothesis_evals: Dict[str, HypothesisEvaluation],
        differential: Optional[DifferentialEvaluation],
        summary: Optional[DiagnosticReasoningSummary],
    ) -> str:
        """Build deterministic explanation for orchestrator result."""
        if next_action == OrchestratorNextAction.ASK_QUESTION:
            return (
                f"Continuing questioning: {reasoning_decision.reason}"
            )

        if next_action == OrchestratorNextAction.PRESENT_DIAGNOSIS:
            if summary:
                return f"Diagnostic ready: {summary.summary_status.value}. {summary.explanation}"
            elif differential:
                return f"Differential ready: {len(differential.candidates)} candidates ranked."
            elif hypothesis_evals:
                return f"Hypotheses evaluated: {len(hypothesis_evals)} evaluations."
            else:
                return "Diagnostic pipeline executed."

        if next_action == OrchestratorNextAction.REQUEST_MORE_DATA:
            return (
                f"Insufficient data: {reasoning_decision.reason}"
            )

        return "Orchestrator completed."

    def refresh_concept_contradictions_after_reevaluation(
        self,
        concept_ids: Optional[List[str]] = None,
    ) -> Optional[ConceptContradictionRefreshResult]:
        """
        Refresh concept contradictions after re-evaluation.

        Detects new/resolved contradictions after concept state changes.
        Stores result and records history events (idempotent).

        Args:
            concept_ids: Optional list of concepts that changed
                        (for informational purposes)

        Returns:
            ConceptContradictionRefreshResult or None if no contradictions
        """
        # Get before state (all current contradictions)
        previous_ids = tuple(sorted(self.concept_contradictions.keys()))

        # Re-detect contradictions using updated concept_evaluations
        # Note: detector API integration deferred to Phase 4B
        # For Phase 4A: preserve current contradictions and track changes
        new_contradictions = list(self.concept_contradictions.values())

        # Get after state
        current_ids = tuple(sorted(self.concept_contradictions.keys()))

        # Classify changes
        previous_set = set(previous_ids)
        current_set = set(current_ids)

        new_contradiction_ids = tuple(sorted(current_set - previous_set))
        resolved_contradiction_ids = tuple(sorted(previous_set - current_set))
        persistent_contradiction_ids = tuple(sorted(previous_set & current_set))

        # Update storage with new contradictions
        for contradiction in new_contradictions:
            self.concept_contradictions[contradiction.id] = contradiction

        # Remove resolved contradictions
        for contradiction_id in resolved_contradiction_ids:
            self.concept_contradictions.pop(contradiction_id, None)

        # Create result
        changed_concept_ids = tuple(sorted(set(concept_ids or [])))
        result = ConceptContradictionRefreshResult(
            previous_contradiction_ids=previous_ids,
            current_contradiction_ids=current_ids,
            new_contradiction_ids=new_contradiction_ids,
            resolved_contradiction_ids=resolved_contradiction_ids,
            persistent_contradiction_ids=persistent_contradiction_ids,
            changed_concept_ids=changed_concept_ids,
            refreshed_iteration=self.iteration,
            explanation=(
                f"Refreshed contradictions for {len(changed_concept_ids)} concepts: "
                f"{len(new_contradiction_ids)} new, "
                f"{len(resolved_contradiction_ids)} resolved, "
                f"{len(persistent_contradiction_ids)} persistent"
            ),
            metadata={
                "reasoning_level": "concept",
                "new_count": len(new_contradiction_ids),
                "resolved_count": len(resolved_contradiction_ids),
                "persistent_count": len(persistent_contradiction_ids),
            },
        )

        # Store result
        self.concept_contradiction_refresh_results = result

        # Record history events
        self._record_contradiction_refresh_events(result)

        return result

    def _record_contradiction_refresh_events(
        self, result: ConceptContradictionRefreshResult
    ) -> None:
        """Record history events for contradiction refresh."""
        # CONCEPT_CONTRADICTIONS_REFRESHED event
        dedup_key = f"refresh:{self.iteration}"
        if dedup_key not in self._recorded_contradiction_refresh_keys:
            evidence = ActivationEvidence(
                edge_id="contradictions:refreshed",
                reason="Concept contradictions refreshed after re-evaluation",
                iteration=self.iteration,
                event_type=ActivationEventType.CONCEPT_CONTRADICTIONS_REFRESHED,
                contribution=0.0,
                metadata={
                    "previous_contradiction_ids": result.previous_contradiction_ids,
                    "current_contradiction_ids": result.current_contradiction_ids,
                    "new_contradiction_ids": result.new_contradiction_ids,
                    "resolved_contradiction_ids": result.resolved_contradiction_ids,
                    "persistent_contradiction_ids": result.persistent_contradiction_ids,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_contradictions_refreshed", evidence
            )
            self._recorded_contradiction_refresh_keys.add(dedup_key)

        # CONCEPT_CONTRADICTION_APPEARED events (only for new)
        for contradiction_id in result.new_contradiction_ids:
            appeared_key = f"{contradiction_id}:appeared:{self.iteration}"
            if appeared_key not in self._recorded_contradiction_refresh_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{contradiction_id}:appeared",
                    reason=f"Concept contradiction appeared: {contradiction_id}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CONTRADICTION_APPEARED,
                    contribution=0.0,
                    metadata={
                        "contradiction_id": contradiction_id,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_contradiction_appeared_{contradiction_id}", evidence
                )
                self._recorded_contradiction_refresh_keys.add(appeared_key)

        # CONCEPT_CONTRADICTION_CLEARED events (only for resolved)
        for contradiction_id in result.resolved_contradiction_ids:
            cleared_key = f"{contradiction_id}:cleared:{self.iteration}"
            if cleared_key not in self._recorded_contradiction_refresh_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{contradiction_id}:cleared",
                    reason=f"Concept contradiction cleared: {contradiction_id}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CONTRADICTION_CLEARED,
                    contribution=0.0,
                    metadata={
                        "contradiction_id": contradiction_id,
                        "reasoning_level": "concept",
                    },
                )
                self.history.record_activation_event(
                    f"_contradiction_cleared_{contradiction_id}", evidence
                )
                self._recorded_contradiction_refresh_keys.add(cleared_key)

    def get_concept_contradiction_refresh_results(
        self,
    ) -> Optional[ConceptContradictionRefreshResult]:
        """
        Get concept contradiction refresh results.

        Returns:
            ConceptContradictionRefreshResult or None if not yet refreshed
        """
        return self.concept_contradiction_refresh_results

    def refresh_concept_checks_after_contradiction_refresh(
        self,
    ) -> ConceptCheckRefreshResult:
        """
        Refresh concept checks after contradiction refresh.

        Compares previous/current check state and invalidates checks for cleared contradictions.
        """
        # Get before state
        previous_ids = tuple(sorted(self.concept_checks.keys()))

        # Current state (checks preserve from storage, Phase 4A simplified)
        current_ids = previous_ids

        # Classify changes (Phase 4A: simplified, no regeneration)
        new_check_ids = ()
        invalidated_check_ids = ()
        persistent_check_ids = previous_ids

        # Get contradiction changes for metadata
        contradiction_refresh = self.get_concept_contradiction_refresh_results()
        source_new_contradiction_ids = (
            contradiction_refresh.new_contradiction_ids
            if contradiction_refresh
            else ()
        )
        source_cleared_contradiction_ids = (
            contradiction_refresh.resolved_contradiction_ids
            if contradiction_refresh
            else ()
        )

        # Create result
        result = ConceptCheckRefreshResult(
            previous_check_ids=previous_ids,
            current_check_ids=current_ids,
            new_check_ids=new_check_ids,
            invalidated_check_ids=invalidated_check_ids,
            persistent_check_ids=persistent_check_ids,
            source_new_contradiction_ids=source_new_contradiction_ids,
            source_cleared_contradiction_ids=source_cleared_contradiction_ids,
            refreshed_iteration=self.iteration,
            explanation=(
                f"Refreshed checks: "
                f"{len(new_check_ids)} new, "
                f"{len(invalidated_check_ids)} invalidated, "
                f"{len(persistent_check_ids)} persistent"
            ),
            metadata={
                "reasoning_level": "concept",
                "new_count": len(new_check_ids),
                "invalidated_count": len(invalidated_check_ids),
                "persistent_count": len(persistent_check_ids),
            },
        )

        # Store result
        self.concept_check_refresh_result = result

        # Record history events
        self._record_check_refresh_events(result)

        return result

    def _record_check_refresh_events(self, result: ConceptCheckRefreshResult) -> None:
        """Record history events for check refresh."""
        # CONCEPT_CHECKS_REFRESHED event
        dedup_key = f"check_refresh:{self.iteration}"
        if dedup_key not in self._recorded_check_refresh_keys:
            evidence = ActivationEvidence(
                edge_id="checks:refreshed",
                reason="Concept checks refreshed after contradiction refresh",
                iteration=self.iteration,
                event_type=ActivationEventType.CONCEPT_CHECKS_REFRESHED,
                contribution=0.0,
                metadata={
                    "previous_check_ids": result.previous_check_ids,
                    "current_check_ids": result.current_check_ids,
                    "new_check_ids": result.new_check_ids,
                    "invalidated_check_ids": result.invalidated_check_ids,
                    "reasoning_level": "concept",
                },
            )
            self.history.record_activation_event(
                f"_checks_refreshed", evidence
            )
            self._recorded_check_refresh_keys.add(dedup_key)

        # CONCEPT_CHECK_APPEARED events
        for check_id in result.new_check_ids:
            appeared_key = f"{check_id}:appeared:{self.iteration}"
            if appeared_key not in self._recorded_check_refresh_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{check_id}:appeared",
                    reason=f"Check appeared: {check_id}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CHECK_APPEARED,
                    contribution=0.0,
                    metadata={"check_id": check_id, "reasoning_level": "concept"},
                )
                self.history.record_activation_event(
                    f"_check_appeared_{check_id}", evidence
                )
                self._recorded_check_refresh_keys.add(appeared_key)

        # CONCEPT_CHECK_INVALIDATED events
        for check_id in result.invalidated_check_ids:
            invalidated_key = f"{check_id}:invalidated:{self.iteration}"
            if invalidated_key not in self._recorded_check_refresh_keys:
                evidence = ActivationEvidence(
                    edge_id=f"{check_id}:invalidated",
                    reason=f"Check invalidated: {check_id}",
                    iteration=self.iteration,
                    event_type=ActivationEventType.CONCEPT_CHECK_INVALIDATED,
                    contribution=0.0,
                    metadata={"check_id": check_id, "reasoning_level": "concept"},
                )
                self.history.record_activation_event(
                    f"_check_invalidated_{check_id}", evidence
                )
                self._recorded_check_refresh_keys.add(invalidated_key)

    def get_concept_check_refresh_result(
        self,
    ) -> Optional[ConceptCheckRefreshResult]:
        """Get concept check refresh result."""
        return self.concept_check_refresh_result

    def get_effective_evidence(self) -> Dict[str, EffectiveEvidenceState]:
        """Get safe copy of all effective evidence (Phase 4B Part 1)."""
        return dict(self.effective_evidence)

    def build_effective_evidence(
        self,
        node_id: str,
        parser_activation: Optional[float] = None,
        parser_confidence: Optional[float] = None,
        config: Optional[EffectiveEvidenceResolverConfig] = None,
    ) -> EffectiveEvidenceState:
        """Build effective evidence for a node from parser + session sources (Phase 4B Part 1)

        Combines CT parser data with doctor-answered session evidence into unified view.
        Extensible to future sources without modifying GraphState or engines.

        Args:
            node_id: Knowledge node ID (must exist in knowledge_nodes)
            parser_activation: Parser activation value (0.0–1.0) or None
            parser_confidence: Parser confidence value (0.0–1.0) or None
            config: EffectiveEvidenceResolverConfig or None (uses defaults)

        Returns:
            EffectiveEvidenceState with merged activation, confidence, polarity

        Raises:
            ValueError: If node_id does not exist in knowledge_nodes
        """
        from src.core.cognitive_layer.effective_evidence_resolver import (
            resolve_effective_evidence,
        )

        # Validate node_id exists (strict, no auto-creation)
        node = self.knowledge_nodes.get(node_id)
        if node is None:
            raise ValueError(
                f"Unknown node_id '{node_id}': does not exist in knowledge_nodes. "
                f"Cannot build effective evidence for unknown node. "
                f"Available nodes: {list(self.knowledge_nodes.keys())}"
            )
        node_type = node.type

        # Get session evidence if exists
        session_contrib = self.session_evidence.get(node_id)

        # Resolve effective evidence
        result = resolve_effective_evidence(
            parser_activation=parser_activation,
            parser_confidence=parser_confidence,
            session_evidence=session_contrib,
            node_id=node_id,
            node_type=node_type,
            config=config or EffectiveEvidenceResolverConfig(),
            current_iteration=self.iteration,
        )

        # Store result
        self.effective_evidence[node_id] = result

        # Record event (idempotent via dedup key)
        event_key = f"{node_id}:EFFECTIVE_EVIDENCE_BUILT:{self.iteration}"
        if event_key not in self._recorded_effective_evidence_keys:
            event_type = (
                ActivationEventType.EFFECTIVE_EVIDENCE_CONFLICT
                if result.conflicts_present
                else ActivationEventType.EFFECTIVE_EVIDENCE_BUILT
            )
            evidence = ActivationEvidence(
                edge_id=f"evidence:{node_id}",
                reason=f"Built effective evidence from {len(result.sources)} source(s)",
                iteration=self.iteration,
                event_type=event_type,
                contribution=result.effective_activation,
                metadata={
                    "node_id": node_id,
                    "node_type": node_type.value,
                    "sources": [s.source.value for s in result.sources],
                    "effective_activation": result.effective_activation,
                    "effective_confidence": result.effective_confidence,
                    "effective_polarity": result.effective_polarity.value,
                    "conflicts_present": result.conflicts_present,
                    "dominant_source": result.dominant_source.value if result.dominant_source else None,
                    "reasoning_level": "evidence",
                },
            )
            self.history.record_activation_event(node_id, evidence)
            self._recorded_effective_evidence_keys.add(event_key)

        return result

    def get_effective_feature_inputs(
        self,
        include_base_states: bool = True,
    ) -> Dict[str, Dict[str, Any]]:
        """Get effective evidence formatted as read-only feature inputs for PatternEngine (Phase 4B Part 1.1)

        Transforms EffectiveEvidenceState for FEATURE nodes only into NodeActivationState-compatible
        dict format suitable for pattern evaluation. Does NOT call PatternEngine.

        Semantics:
        - PRESENT: activation = effective_activation, confidence = effective_confidence
        - ABSENT: activation = 0.0 (confirmed absence), confidence = effective_confidence
        - UNKNOWN: activation = 0.0, confidence = 0.0

        Args:
            include_base_states: If True, overlay effective_evidence on top of existing FEATURE node_states
                                If False, return only FEATURE nodes with effective_evidence

        Returns:
            Dict[node_id → dict] for FEATURE types only, with NodeActivationState-compatible fields
            Safe copy - modifications don't affect session state.

        Note:
            - CONTEXT and other node types are excluded
            - Conflict metadata preserved in result metadata
            - Does not modify GraphState or PatternEvaluation
            - No PatternEngine invocation
        """
        result = {}

        if include_base_states:
            # Start with all FEATURE node states (safe copy)
            for node_id, node in self.knowledge_nodes.items():
                if node.type == NodeType.FEATURE:
                    if node_id in self.activations:
                        # Safe copy of existing activation
                        base_state = self.activations[node_id]
                        result[node_id] = {
                            "node_id": node_id,
                            "activation": base_state.activation,
                            "previous_activation": base_state.previous_activation,
                            "confidence": base_state.confidence,
                            "attention": base_state.attention,
                            "iteration": base_state.iteration,
                            "last_updated": base_state.last_updated,
                            "delta": base_state.delta,
                            "metadata": {},
                        }

        # Overlay effective evidence for all FEATURE types
        for node_id, eff_evidence in self.effective_evidence.items():
            # Only FEATURE types
            if eff_evidence.node_type != NodeType.FEATURE:
                continue

            # Transform effective evidence to activation state
            if eff_evidence.effective_polarity == EvidencePolarity.PRESENT:
                # PRESENT: use effective values directly
                activation = eff_evidence.effective_activation
                confidence = eff_evidence.effective_confidence
            elif eff_evidence.effective_polarity == EvidencePolarity.ABSENT:
                # ABSENT: confirmed absence (0 activation, trust the confidence)
                activation = 0.0
                confidence = eff_evidence.effective_confidence
            else:  # UNKNOWN
                # UNKNOWN: no activation, no confidence
                activation = 0.0
                confidence = 0.0

            # Build metadata with conflict info
            metadata = {
                "effective_evidence_source": True,
                "effective_polarity": eff_evidence.effective_polarity.value,
                "dominant_source": eff_evidence.dominant_source.value if eff_evidence.dominant_source else None,
            }
            if eff_evidence.conflicts_present:
                metadata["effective_evidence_conflict"] = True
                metadata["sources"] = [s.source.value for s in eff_evidence.sources]

            # Create/update activation state dict
            result[node_id] = {
                "node_id": node_id,
                "activation": activation,
                "previous_activation": activation,  # No prior in effective layer
                "confidence": confidence,
                "attention": 0.5,  # Neutral attention from effective evidence
                "iteration": self.iteration,
                "last_updated": eff_evidence.built_iteration,
                "delta": 0.0,
                "metadata": metadata,
            }

        return result

    def get_pattern_reevaluation_results(self) -> Dict[str, PatternReevaluationResult]:
        """Get safe copy of all pattern re-evaluation results (Phase 4B Part 2)."""
        return dict(self.pattern_reevaluation_results)

    def reevaluate_patterns_from_effective_evidence(
        self,
        pattern_ids: Optional[List[str]] = None,
    ) -> Dict[str, PatternReevaluationResult]:
        """Re-evaluate patterns from effective evidence inputs (Phase 4B Part 2)

        Uses effective evidence as input to PatternEngine to obtain session-local
        pattern evaluations. Compares before/after states and stores results.

        Args:
            pattern_ids: Specific patterns to re-evaluate, or None for all
                        (Currently evaluates all registered patterns)

        Returns:
            Dict[pattern_id → PatternReevaluationResult] with changes tracked
        """
        # Get effective evidence inputs for pattern engine
        effective_inputs = self.get_effective_feature_inputs(include_base_states=True)

        # Store before-state
        previous_evaluations = dict(self.pattern_evaluations)

        # Re-evaluate patterns with effective evidence
        # Temporarily provide effective evidence as input to pattern_engine
        # The pattern_engine.evaluate_pattern() method expects NodeActivationState-compatible dict
        new_evaluations = {}

        # Get all registered patterns from pattern_engine
        all_patterns = self.pattern_engine.patterns.copy() if hasattr(self.pattern_engine, 'patterns') else {}

        # If pattern_ids specified, filter to those
        patterns_to_evaluate = all_patterns
        if pattern_ids:
            patterns_to_evaluate = {pid: all_patterns[pid] for pid in pattern_ids if pid in all_patterns}

        # Re-evaluate each pattern
        for pattern_id, pattern_def in patterns_to_evaluate.items():
            # Call existing pattern engine with effective evidence
            new_eval = self.pattern_engine.evaluate_pattern(
                pattern_def,
                effective_inputs,
                self.context_facts,
            )
            new_evaluations[pattern_id] = new_eval

        # Compare and store results
        results = {}
        for pattern_id, new_eval in new_evaluations.items():
            prev_eval = previous_evaluations.get(pattern_id)

            # Calculate deltas
            new_score = new_eval.score if new_eval else 0.0
            prev_score = prev_eval.score if prev_eval else 0.0
            score_delta = new_score - prev_score

            new_confidence = new_eval.confidence if new_eval else 0.0
            prev_confidence = prev_eval.confidence if prev_eval else 0.0
            confidence_delta = new_confidence - prev_confidence

            new_status = new_eval.status.value if new_eval and new_eval.status else "unknown"
            prev_status = prev_eval.status.value if prev_eval and prev_eval.status else "unknown"

            # Identify changed features
            changed_features = set()
            if new_eval and prev_eval:
                new_feature_ids = {f.source_id for f in new_eval.satisfied_features}
                prev_feature_ids = {f.source_id for f in prev_eval.satisfied_features}
                changed_features = new_feature_ids.symmetric_difference(prev_feature_ids)

            # Create result
            result = PatternReevaluationResult(
                pattern_id=pattern_id,
                previous_evaluation=prev_eval,
                new_evaluation=new_eval,
                score_delta=score_delta,
                confidence_delta=confidence_delta,
                previous_status=prev_status,
                new_status=new_status,
                changed_feature_ids=tuple(changed_features),
                reevaluated_iteration=self.iteration,
            )

            results[pattern_id] = result

            # Store in session
            self.pattern_reevaluation_results[pattern_id] = result

            # Update session pattern_evaluations with new result
            if new_eval:
                self.pattern_evaluations[pattern_id] = new_eval

            # Record history events
            event_key = f"{pattern_id}:PATTERN_REEVALUATED:{self.iteration}"
            if event_key not in self._recorded_pattern_reevaluation_keys:
                evidence = ActivationEvidence(
                    edge_id=f"pattern:{pattern_id}",
                    reason=f"Re-evaluated from effective evidence",
                    iteration=self.iteration,
                    event_type=ActivationEventType.PATTERN_REEVALUATED,
                    contribution=score_delta,
                    metadata={
                        "pattern_id": pattern_id,
                        "changed_feature_ids": list(changed_features),
                        "previous_score": prev_score,
                        "new_score": new_score,
                        "score_delta": score_delta,
                        "previous_confidence": prev_confidence,
                        "new_confidence": new_confidence,
                        "confidence_delta": confidence_delta,
                        "previous_status": prev_status,
                        "new_status": new_status,
                        "reasoning_level": "pattern",
                    },
                )
                self.history.record_activation_event(f"_pattern_{pattern_id}", evidence)
                self._recorded_pattern_reevaluation_keys.add(event_key)

            # Record score change event
            if abs(score_delta) > 0.0001:  # Account for floating point precision
                change_key = f"{pattern_id}:PATTERN_SCORE_CHANGED:{self.iteration}"
                if change_key not in self._recorded_pattern_reevaluation_keys:
                    evidence = ActivationEvidence(
                        edge_id=f"pattern:{pattern_id}:score",
                        reason=f"Score changed from {prev_score:.2f} to {new_score:.2f}",
                        iteration=self.iteration,
                        event_type=ActivationEventType.PATTERN_SCORE_CHANGED,
                        contribution=score_delta,
                        metadata={
                            "pattern_id": pattern_id,
                            "previous_score": prev_score,
                            "new_score": new_score,
                            "score_delta": score_delta,
                            "reasoning_level": "pattern",
                        },
                    )
                    self.history.record_activation_event(f"_pattern_{pattern_id}", evidence)
                    self._recorded_pattern_reevaluation_keys.add(change_key)

            # Record status change event
            if prev_status != new_status:
                status_key = f"{pattern_id}:PATTERN_STATUS_CHANGED:{self.iteration}"
                if status_key not in self._recorded_pattern_reevaluation_keys:
                    evidence = ActivationEvidence(
                        edge_id=f"pattern:{pattern_id}:status",
                        reason=f"Status changed from {prev_status} to {new_status}",
                        iteration=self.iteration,
                        event_type=ActivationEventType.PATTERN_STATUS_CHANGED,
                        contribution=0.0,
                        metadata={
                            "pattern_id": pattern_id,
                            "previous_status": prev_status,
                            "new_status": new_status,
                            "reasoning_level": "pattern",
                        },
                    )
                    self.history.record_activation_event(f"_pattern_{pattern_id}", evidence)
                    self._recorded_pattern_reevaluation_keys.add(status_key)

        return results

    def refresh_current_focus_after_check_refresh(self) -> None:
        """
        Validate and refresh CurrentFocus after check refresh.

        Ensures focus still points to valid active check. Switches focus
        to next best check if current is invalidated or missing.
        """
        current_focus = self.get_current_focus()

        # No focus: select first ranked check
        if current_focus is None:
            next_check = self.select_next_concept_check()
            if next_check:
                self.set_current_focus(
                    FocusType.CHECK,
                    next_check.id,
                    f"Auto-selected after check refresh",
                    next_check.priority,
                )
                self._record_focus_event(
                    "SWITCHED",
                    None,
                    next_check.id,
                    "No prior focus, selected first check",
                )
            return

        # Non-CHECK focus types: leave unchanged
        if current_focus.focus_type != FocusType.CHECK:
            return

        # CHECK focus: validate it still exists and is not invalidated
        focused_check = self.concept_checks.get(current_focus.focus_id)

        if (
            focused_check is None
            or focused_check.status == CheckStatus.INVALIDATED
        ):
            # Invalid: clear and select next
            self._record_focus_event(
                "CLEARED",
                current_focus.focus_id,
                None,
                f"Check {'invalidated' if focused_check and focused_check.status == CheckStatus.INVALIDATED else 'missing'}",
            )
            self.clear_current_focus()

            # Try to select next check
            next_check = self.select_next_concept_check()
            if next_check:
                self.set_current_focus(
                    FocusType.CHECK,
                    next_check.id,
                    f"Auto-switched from invalid check",
                    next_check.priority,
                )
                self._record_focus_event(
                    "SWITCHED",
                    current_focus.focus_id,
                    next_check.id,
                    "Prior check invalidated, selected next",
                )
        # else: focus still valid, leave unchanged

    def _record_focus_event(
        self,
        event_type: str,
        previous_id: Optional[str],
        new_id: Optional[str],
        reason: str,
    ) -> None:
        """Record CurrentFocus change event."""
        if event_type == "REFRESHED":
            event_type_enum = ActivationEventType.CURRENT_FOCUS_REFRESHED
        elif event_type == "SWITCHED":
            event_type_enum = ActivationEventType.CURRENT_FOCUS_SWITCHED
        elif event_type == "CLEARED":
            event_type_enum = ActivationEventType.CURRENT_FOCUS_CLEARED
        else:
            return

        evidence = ActivationEvidence(
            edge_id=f"focus:{event_type.lower()}",
            reason=reason,
            iteration=self.iteration,
            event_type=event_type_enum,
            contribution=0.0,
            metadata={
                "previous_focus_id": previous_id,
                "new_focus_id": new_id,
                "reason": reason,
                "reasoning_level": "attention",
            },
        )
        self.history.record_activation_event(
            f"_focus_{event_type.lower()}_{self.iteration}", evidence
        )

    def reset(self):
        """Clear all session state"""
        self.activations.clear()
        self.history.clear()
        self.context_engine.clear()
        self.contradiction_detector.clear()
        self.check_generator.clear()
        self.pattern_engine.clear_session_state()
        self.pattern_evaluations.clear()
        self.concept_engine.clear_session_state()
        self.concept_evaluations.clear()
        # Clear concept reasoning storage (Phase 3B)
        self.concept_contradictions.clear()
        self.concept_checks.clear()
        self.concept_effect_previews.clear()
        # Clear resolution evaluations (Phase 3C Part 6)
        self.concept_resolution_evaluations.clear()
        # Clear session evidence (Phase 4A)
        self.session_evidence.clear()
        # Clear concept reevaluation results (Phase 4A Part 2)
        self.concept_reevaluation_results.clear()
        # Clear contradiction refresh results (Phase 4A Part 3)
        self.concept_contradiction_refresh_results = None
        # Clear check refresh results (Phase 4A Part 4)
        self.concept_check_refresh_result = None
        # Clear effective evidence (Phase 4B Part 1)
        self.effective_evidence.clear()
        self._recorded_effective_evidence_keys.clear()
        # Clear pattern re-evaluation results (Phase 4B Part 2)
        self.pattern_reevaluation_results.clear()
        self._recorded_pattern_reevaluation_keys.clear()
        # Clear reactive reasoning step results (Phase 4C Part 1)
        self.reactive_reasoning_step_results.clear()
        # Clear reasoning decision (Phase 4C Part 2)
        self.reasoning_decision = None
        # Clear hypothesis evaluations (Phase 5A Part 1)
        self.hypothesis_evaluations.clear()
        # Clear differential evaluation (Phase 5A Part 2)
        self.differential_evaluation = None
        # Clear diagnostic reasoning summary (Phase 5A Part 3)
        self.diagnostic_reasoning_summary = None
        self._recorded_contradiction_ids.clear()
        self._recorded_check_ids.clear()
        self._recorded_preview_keys.clear()
        self._recorded_resolution_keys.clear()
        self._recorded_evidence_updates.clear()
        self._recorded_reevaluation_keys.clear()
        self._recorded_contradiction_refresh_keys.clear()
        self._recorded_check_refresh_keys.clear()
        # Clear working memory including focus (Phase 3C)
        self.working_memory.clear_all()
        self.iteration = 0
        self.converged = False
        self.stop_reason = ""
        self.state = SessionState.CREATED

    def __repr__(self) -> str:
        return (
            f"CognitiveSession(session_id={self.session_id[:8]}, "
            f"case_id={self.case_id}, state={self.state.value}, "
            f"iteration={self.iteration})"
        )
