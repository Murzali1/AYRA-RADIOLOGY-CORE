"""
Phase 3B: Concept Check Generator

Generates cognitive checks (questions) from concept evaluations.
Handles group semantics (ANY/ALL/AT_LEAST) and deduplication.
Observe-only: creates CognitiveCheck records without mutating GraphState.
"""

from dataclasses import dataclass, field
from typing import Mapping, Sequence, Dict, Tuple, Optional
from src.core.cognitive_layer import (
    ConceptEvaluation,
    ConceptDefinition,
    ConceptStatus,
    DetectedContradiction,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    CheckOption,
    ContradictionSeverity,
    EvidenceGroupMode,
    PatternEvaluation,
)


@dataclass
class ConceptCheckGeneratorConfig:
    """Configuration for concept check generation"""
    min_information_gain: float = 0.1
    include_supporting_evidence: bool = True
    max_checks_per_concept: int = 5
    prioritize_critical_groups: bool = True


class ConceptCheckGenerator:
    """Generate checks from concept evaluations"""

    def __init__(self, config: ConceptCheckGeneratorConfig = None):
        self.config = config or ConceptCheckGeneratorConfig()
        self._check_counter = 0

    def generate_from_concept_evaluation(
        self,
        *,
        evaluation: ConceptEvaluation,
        definition: ConceptDefinition,
        contradictions: Sequence[DetectedContradiction],
        iteration: int,
    ) -> Tuple[CognitiveCheck, ...]:
        """Generate checks to resolve concept uncertainty"""
        checks = []

        # Only generate checks if concept is not fully active
        if evaluation.status == ConceptStatus.ACTIVE:
            return ()

        # 1. Generate checks for missing critical evidence
        checks.extend(
            self._generate_missing_evidence_checks(definition, evaluation, iteration)
        )

        # 2. Generate checks for conflicting evidence
        checks.extend(
            self._generate_conflicting_evidence_checks(
                definition, evaluation, contradictions, iteration
            )
        )

        # Limit to max checks
        if len(checks) > self.config.max_checks_per_concept:
            # Prioritize by information gain
            checks.sort(key=lambda c: float(c.metadata.get("information_gain", 0)), reverse=True)
            checks = checks[: self.config.max_checks_per_concept]

        return tuple(checks)

    def generate_discriminating_concept_checks(
        self,
        *,
        concept_ids: Sequence[str],
        concept_evaluations: Mapping[str, ConceptEvaluation],
        concept_definitions: Mapping[str, ConceptDefinition],
        iteration: int,
    ) -> Tuple[CognitiveCheck, ...]:
        """Generate checks to discriminate between competing concepts"""
        checks = []

        # Find competing concepts (both active/probable)
        active_concepts = [
            cid
            for cid in concept_ids
            if concept_evaluations.get(cid, ConceptEvaluation()).activation > 0.25
        ]

        if len(active_concepts) < 2:
            return ()

        # Generate discriminating checks for pairs
        for i, concept_a in enumerate(active_concepts):
            for concept_b in active_concepts[i + 1 :]:
                checks.extend(
                    self._generate_discriminating_check(
                        concept_a,
                        concept_b,
                        concept_evaluations,
                        concept_definitions,
                        iteration,
                    )
                )

        return tuple(checks)

    def _generate_missing_evidence_checks(
        self,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
        iteration: int,
    ) -> Sequence[CognitiveCheck]:
        """Generate checks for missing required evidence"""
        checks = []

        for group in definition.required_groups:
            missing = self._identify_missing_in_group(definition, evaluation, group)

            if not missing:
                continue

            # Generate check based on group mode
            if group.mode == EvidenceGroupMode.ANY:
                # For ANY: create single check covering alternatives
                check = self._make_any_group_check(
                    definition, group, missing, iteration
                )
            elif group.mode == EvidenceGroupMode.ALL:
                # For ALL: create check for each missing
                checks.extend(
                    self._make_all_group_checks(definition, group, missing, iteration)
                )
            elif group.mode == EvidenceGroupMode.AT_LEAST:
                # For AT_LEAST: create checks for minimum needed
                checks.extend(
                    self._make_at_least_group_checks(
                        definition, group, missing, iteration
                    )
                )

            if check:
                checks.append(check)

        return checks

    def _generate_conflicting_evidence_checks(
        self,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
        contradictions: Sequence[DetectedContradiction],
        iteration: int,
    ) -> Sequence[CognitiveCheck]:
        """Generate checks to resolve conflicting evidence"""
        checks = []

        # Find contradictions affecting this concept
        relevant_contradictions = [
            c
            for c in contradictions
            if definition.id in c.affected_hypothesis_ids
        ]

        for contradiction in relevant_contradictions:
            check = self._make_contradiction_resolution_check(
                definition, contradiction, iteration
            )
            if check:
                checks.append(check)

        return checks

    def _identify_missing_in_group(
        self, definition: ConceptDefinition, evaluation: ConceptEvaluation, group
    ) -> Tuple[str, ...]:
        """Identify what evidence is missing in a group"""
        missing = []

        for req in group.evidence:
            if req.source_id not in evaluation.matched_required_evidence:
                missing.append(req.source_id)

        return tuple(missing)

    def _make_any_group_check(
        self, definition: ConceptDefinition, group, missing: Tuple[str, ...], iteration: int
    ) -> Optional[CognitiveCheck]:
        """Create single check for ANY group (alternatives)"""
        if not missing:
            return None

        # Create answer options from missing evidence
        answer_options = tuple(
            CheckOption(
                value=req.source_id,
                label=req.source_id.replace("_", " ").title(),
                expected_effect="SUPPORT",
            )
            for req in group.evidence
            if req.source_id in missing
        )

        if not answer_options:
            return None

        self._check_counter += 1
        return CognitiveCheck(
            id=f"check_any_{definition.id}_{group.id}_{self._check_counter}_{iteration}",
            check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
            title=f"Verify {group.id.replace('_', ' ').title()}",
            question=f"Which {group.id.replace('_', ' ').lower()} is present?",
            reason=f"Missing required alternative evidence for {definition.id}",
            priority=0.7,
            severity=ContradictionSeverity.HIGH,
            answer_options=answer_options,
            affected_hypothesis_ids=(definition.id,),
            required_evidence_ids=missing,
            recommended_source=CheckSource.IMAGE,
            status=CheckStatus.PROPOSED,
            created_iteration=iteration,
            expected_information_gain=0.5,
            metadata={
                "information_gain": 0.5,
                "group_mode": "ANY",
                "missing_count": len(missing),
                "source_group_id": group.id,
            },
        )

    def _make_all_group_checks(
        self, definition: ConceptDefinition, group, missing: Tuple[str, ...], iteration: int
    ) -> Sequence[CognitiveCheck]:
        """Create checks for ALL group (each missing required)"""
        checks = []

        for missing_req_id in missing:
            self._check_counter += 1
            check = CognitiveCheck(
                id=f"check_all_{definition.id}_{missing_req_id}_{self._check_counter}_{iteration}",
                check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
                title=f"Verify {missing_req_id.replace('_', ' ').title()}",
                question=f"Is {missing_req_id.replace('_', ' ').lower()} present?",
                reason=f"Required evidence for {definition.id}: {missing_req_id}",
                priority=0.8,
                severity=ContradictionSeverity.HIGH,
                answer_options=(
                    CheckOption(value="YES", label="Yes", expected_effect="SUPPORT"),
                    CheckOption(value="NO", label="No", expected_effect="INHIBIT"),
                ),
                affected_hypothesis_ids=(definition.id,),
                required_evidence_ids=(missing_req_id,),
                recommended_source=CheckSource.IMAGE,
                status=CheckStatus.PROPOSED,
                created_iteration=iteration,
                expected_information_gain=0.6,
                would_block_output=True,
                metadata={
                    "information_gain": 0.6,
                    "group_mode": "ALL",
                    "source_group_id": group.id,
                },
            )
            checks.append(check)

        return checks

    def _make_at_least_group_checks(
        self, definition: ConceptDefinition, group, missing: Tuple[str, ...], iteration: int
    ) -> Sequence[CognitiveCheck]:
        """Create minimal checks for AT_LEAST group"""
        checks = []

        # For AT_LEAST: only create checks for minimum_matches items
        needed = max(1, group.minimum_matches - len(missing))

        for i, missing_req_id in enumerate(missing[:needed]):
            self._check_counter += 1
            check = CognitiveCheck(
                id=f"check_atleast_{definition.id}_{missing_req_id}_{self._check_counter}_{iteration}",
                check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
                title=f"Verify {missing_req_id.replace('_', ' ').title()}",
                question=f"Is {missing_req_id.replace('_', ' ').lower()} present?",
                reason=f"Supporting evidence for {definition.id}: {missing_req_id}",
                priority=0.6,
                severity=ContradictionSeverity.MEDIUM,
                answer_options=(
                    CheckOption(value="YES", label="Yes", expected_effect="SUPPORT"),
                    CheckOption(value="NO", label="No", expected_effect="NO_CHANGE"),
                ),
                affected_hypothesis_ids=(definition.id,),
                required_evidence_ids=(missing_req_id,),
                recommended_source=CheckSource.IMAGE,
                status=CheckStatus.PROPOSED,
                created_iteration=iteration,
                expected_information_gain=0.5,
                metadata={
                    "information_gain": 0.5,
                    "group_mode": "AT_LEAST",
                    "source_group_id": group.id,
                },
            )
            checks.append(check)

        return checks

    def _make_contradiction_resolution_check(
        self, definition: ConceptDefinition, contradiction: DetectedContradiction, iteration: int
    ) -> Optional[CognitiveCheck]:
        """Create check to help resolve contradiction"""
        self._check_counter += 1

        question = f"Verify {contradiction.right_entity_id or 'evidence'} status"
        if contradiction.right_entity_id:
            question = f"Is {contradiction.right_entity_id.replace('_', ' ').lower()} present?"

        return CognitiveCheck(
            id=f"check_contradiction_{definition.id}_{self._check_counter}_{iteration}",
            check_type=CheckType.RESOLVE_CONTRADICTION,
            title=f"Resolve: {contradiction.reason[:50]}",
            question=question,
            reason=contradiction.reason,
            priority=0.9,
            severity=contradiction.severity,
            answer_options=(
                CheckOption(value="YES", label="Yes", expected_effect="SUPPORT"),
                CheckOption(value="NO", label="No", expected_effect="INHIBIT"),
                CheckOption(value="UNCERTAIN", label="Uncertain", expected_effect="NO_CHANGE"),
            ),
            affected_hypothesis_ids=(definition.id,),
            source_contradiction_ids=(contradiction.id,),
            recommended_source=CheckSource.IMAGE,
            status=CheckStatus.PROPOSED,
            created_iteration=iteration,
            expected_information_gain=0.7,
            would_block_output=contradiction.blocks_stable_output,
            metadata={
                "information_gain": 0.7,
                "contradiction_type": contradiction.contradiction_type.value,
                "contradiction_id": contradiction.id,
            },
        )

    def _generate_discriminating_check(
        self,
        concept_a: str,
        concept_b: str,
        concept_evaluations: Mapping[str, ConceptEvaluation],
        concept_definitions: Mapping[str, ConceptDefinition],
        iteration: int,
    ) -> Sequence[CognitiveCheck]:
        """Generate check to discriminate between two concepts"""
        checks = []

        def_a = concept_definitions.get(concept_a)
        def_b = concept_definitions.get(concept_b)
        eval_a = concept_evaluations.get(concept_a)
        eval_b = concept_evaluations.get(concept_b)

        if not (def_a and def_b and eval_a and eval_b):
            return []

        # Find discriminating evidence
        evidence_a = set(eval_a.matched_required_evidence)
        evidence_b = set(eval_b.matched_required_evidence)

        # Evidence supporting only one
        only_a = evidence_a - evidence_b
        only_b = evidence_b - evidence_a

        if only_a or only_b:
            self._check_counter += 1
            # Create check using most discriminating evidence
            target_evidence = list(only_a or only_b)[:1]

            if target_evidence:
                check = CognitiveCheck(
                    id=f"check_discriminate_{concept_a}_{concept_b}_{self._check_counter}_{iteration}",
                    check_type=CheckType.DISCRIMINATE_CONCEPTS,
                    title=f"Discriminate: {concept_a} vs {concept_b}",
                    question=f"Is {target_evidence[0].replace('_', ' ').lower()} present?",
                    reason=f"Discriminate between {concept_a} and {concept_b}",
                    priority=0.85,
                    severity=ContradictionSeverity.MEDIUM,
                    answer_options=(
                        CheckOption(
                            value="YES",
                            label="Yes",
                            expected_effect="SUPPORT" if target_evidence[0] in only_a else "INHIBIT",
                        ),
                        CheckOption(
                            value="NO",
                            label="No",
                            expected_effect="INHIBIT" if target_evidence[0] in only_a else "SUPPORT",
                        ),
                    ),
                    affected_hypothesis_ids=(concept_a, concept_b),
                    required_evidence_ids=tuple(target_evidence),
                    recommended_source=CheckSource.IMAGE,
                    status=CheckStatus.PROPOSED,
                    created_iteration=iteration,
                    expected_information_gain=0.8,
                    metadata={
                        "information_gain": 0.8,
                        "discriminating_evidence": target_evidence[0],
                        "discriminates_between": [concept_a, concept_b],
                    },
                )
                checks.append(check)

        return checks
