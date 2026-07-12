"""
Phase 3B: Concept Check Generator

Generates cognitive checks (questions) from concept evaluations.
Handles group semantics (ANY/ALL/AT_LEAST) and deduplication.
Observe-only: creates CognitiveCheck records without mutating GraphState.

Uses standard CognitiveCheck schema with concept metadata in check.metadata.
"""

from dataclasses import dataclass
from typing import Mapping, Sequence, Dict, Tuple, Optional, List
from src.core.cognitive_layer import (
    ConceptEvaluation,
    ConceptDefinition,
    ConceptStatus,
    DetectedContradiction,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    ContradictionSeverity,
    EvidenceGroupMode,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option


@dataclass
class ConceptCheckGeneratorConfig:
    """Configuration for concept check generation"""
    min_information_gain: float = 0.1
    include_supporting_evidence: bool = True
    max_checks_per_concept: int = 5
    prioritize_critical_groups: bool = True


@dataclass
class CheckRankingConfig:
    """Configuration for ranking checks by diagnostic value"""
    # Weighting coefficients for scoring components
    priority_weight: float = 0.25
    information_gain_weight: float = 0.30
    severity_weight: float = 0.20
    merge_count_weight: float = 0.15
    concept_count_weight: float = 0.10

    # Severity multipliers
    severity_high: float = 1.0
    severity_medium: float = 0.7
    severity_low: float = 0.4

    # Ensure all weights sum to 1.0 (for normalization)
    def validate_weights(self) -> bool:
        """Verify weights sum to approximately 1.0"""
        total = (
            self.priority_weight
            + self.information_gain_weight
            + self.severity_weight
            + self.merge_count_weight
            + self.concept_count_weight
        )
        return abs(total - 1.0) < 0.01


class ConceptCheckGenerator:
    """Generate checks from concept evaluations"""

    def __init__(
        self,
        config: ConceptCheckGeneratorConfig = None,
        ranking_config: CheckRankingConfig = None,
    ):
        self.config = config or ConceptCheckGeneratorConfig()
        self.ranking_config = ranking_config or CheckRankingConfig()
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

        # Only generate checks if concept is not satisfied
        if evaluation.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE):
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
            if cid in concept_evaluations and concept_evaluations[cid].activation > 0.25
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
                if check:
                    checks.append(check)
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
            create_concept_check_option(
                value=req.source_id,
                label=req.source_id.replace("_", " ").title(),
                effect=f"Confirms {req.source_id}",
                target_concept_ids=[definition.id],
                expected_direction="SUPPORT",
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
            status=CheckStatus.PROPOSED,
            title=f"Verify {group.id.replace('_', ' ').title()}",
            question=f"Which {group.id.replace('_', ' ').lower()} is present?",
            reason=f"Missing required alternative evidence for {definition.id}",
            priority=0.7,
            severity=ContradictionSeverity.HIGH,
            affected_hypothesis_ids=(),  # Empty; concept IDs in metadata
            required_evidence_ids=missing,
            answer_options=answer_options,
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.5,
            created_iteration=iteration,
            would_block_output=True,
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": (definition.id,),
                "source_concept_ids": (definition.id,),
                "source_group_ids": (group.id,),
                "group_mode": "ANY",
                "missing_count": len(missing),
                "information_gain": 0.5,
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
                status=CheckStatus.PROPOSED,
                title=f"Verify {missing_req_id.replace('_', ' ').title()}",
                question=f"Is {missing_req_id.replace('_', ' ').lower()} present?",
                reason=f"Required evidence for {definition.id}: {missing_req_id}",
                priority=0.8,
                severity=ContradictionSeverity.HIGH,
                affected_hypothesis_ids=(),  # Empty; concept IDs in metadata
                required_evidence_ids=(missing_req_id,),
                answer_options=(
                    create_concept_check_option(
                        value="YES", label="Yes", effect="Confirms evidence",
                        target_concept_ids=[definition.id], expected_direction="SUPPORT"
                    ),
                    create_concept_check_option(
                        value="NO", label="No", effect="Rejects evidence",
                        target_concept_ids=[definition.id], expected_direction="INHIBIT"
                    ),
                ),
                recommended_source=CheckSource.IMAGE,
                expected_information_gain=0.6,
                created_iteration=iteration,
                would_block_output=True,
                metadata={
                    "reasoning_level": "concept",
                    "affected_concept_ids": (definition.id,),
                    "source_concept_ids": (definition.id,),
                    "source_group_ids": (group.id,),
                    "group_mode": "ALL",
                    "information_gain": 0.6,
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
                status=CheckStatus.PROPOSED,
                title=f"Verify {missing_req_id.replace('_', ' ').title()}",
                question=f"Is {missing_req_id.replace('_', ' ').lower()} present?",
                reason=f"Supporting evidence for {definition.id}: {missing_req_id}",
                priority=0.6,
                severity=ContradictionSeverity.MEDIUM,
                affected_hypothesis_ids=(),  # Empty; concept IDs in metadata
                required_evidence_ids=(missing_req_id,),
                answer_options=(
                    create_concept_check_option(
                        value="YES", label="Yes", effect="Adds supporting evidence",
                        target_concept_ids=[definition.id], expected_direction="SUPPORT"
                    ),
                    create_concept_check_option(
                        value="NO", label="No", effect="No change",
                        target_concept_ids=[definition.id], expected_direction="NO_CHANGE"
                    ),
                ),
                recommended_source=CheckSource.IMAGE,
                expected_information_gain=0.5,
                created_iteration=iteration,
                metadata={
                    "reasoning_level": "concept",
                    "affected_concept_ids": (definition.id,),
                    "source_concept_ids": (definition.id,),
                    "source_group_ids": (group.id,),
                    "group_mode": "AT_LEAST",
                    "minimum_matches": group.minimum_matches,
                    "information_gain": 0.5,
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
            status=CheckStatus.PROPOSED,
            title=f"Resolve: {contradiction.reason[:50]}",
            question=question,
            reason=contradiction.reason,
            priority=0.9,
            severity=contradiction.severity,
            affected_hypothesis_ids=(),  # Empty; concept IDs in metadata
            source_contradiction_ids=(contradiction.id,),
            required_evidence_ids=(contradiction.right_entity_id,) if contradiction.right_entity_id else (),
            answer_options=(
                create_concept_check_option(
                    value="YES", label="Yes", effect="Confirms finding",
                    target_concept_ids=[definition.id], expected_direction="SUPPORT"
                ),
                create_concept_check_option(
                    value="NO", label="No", effect="Rejects finding",
                    target_concept_ids=[definition.id], expected_direction="INHIBIT"
                ),
                create_concept_check_option(
                    value="UNCERTAIN", label="Uncertain", effect="Cannot determine",
                    target_concept_ids=[definition.id], expected_direction="NO_CHANGE"
                ),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.7,
            created_iteration=iteration,
            would_block_output=contradiction.blocks_stable_output,
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": (definition.id,),
                "source_concept_ids": (definition.id,),
                "source_contradiction_ids": (contradiction.id,),
                "contradiction_type": contradiction.contradiction_type.value,
                "information_gain": 0.7,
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
                is_a_only = target_evidence[0] in only_a
                check = CognitiveCheck(
                    id=f"check_discriminate_{concept_a}_{concept_b}_{self._check_counter}_{iteration}",
                    check_type=CheckType.DISCRIMINATE_CONCEPTS,
                    status=CheckStatus.PROPOSED,
                    title=f"Discriminate: {concept_a} vs {concept_b}",
                    question=f"Is {target_evidence[0].replace('_', ' ').lower()} present?",
                    reason=f"Discriminate between {concept_a} and {concept_b}",
                    priority=0.85,
                    severity=ContradictionSeverity.MEDIUM,
                    affected_hypothesis_ids=(),  # Empty; concept IDs in metadata
                    required_evidence_ids=tuple(target_evidence),
                    answer_options=(
                        create_concept_check_option(
                            value="YES",
                            label="Yes",
                            effect=f"Supports {concept_a}" if is_a_only else f"Supports {concept_b}",
                            target_concept_ids=[concept_a] if is_a_only else [concept_b],
                            expected_direction="SUPPORT" if is_a_only else "INHIBIT",
                        ),
                        create_concept_check_option(
                            value="NO",
                            label="No",
                            effect=f"Supports {concept_b}" if is_a_only else f"Supports {concept_a}",
                            target_concept_ids=[concept_b] if is_a_only else [concept_a],
                            expected_direction="INHIBIT" if is_a_only else "SUPPORT",
                        ),
                    ),
                    recommended_source=CheckSource.IMAGE,
                    expected_information_gain=0.8,
                    created_iteration=iteration,
                    metadata={
                        "reasoning_level": "concept",
                        "affected_concept_ids": (concept_a, concept_b),
                        "source_concept_ids": (concept_a, concept_b),
                        "discriminating_evidence": target_evidence[0],
                        "discriminates_between": [concept_a, concept_b],
                        "information_gain": 0.8,
                    },
                )
                checks.append(check)

        return checks

    def deduplicate_checks(self, checks: Sequence[CognitiveCheck]) -> Tuple[CognitiveCheck, ...]:
        """
        Deduplicate and merge checks from multiple concepts.

        Creates a single merged check for checks that target the same evidence/reasoning,
        combining their affected_concept_ids and metadata.

        Deduplication key is based on:
        - check_type
        - required_evidence_ids (sorted)
        - source_group_ids (from metadata)
        - group_mode (from metadata)
        - answer semantics (answer_options structure)

        Does NOT deduplicate if differing:
        - check_type
        - required_evidence_ids
        - group_mode
        - answer semantics
        - source_group_ids

        Returns:
            Tuple of deduplicated CognitiveCheck objects
        """
        if not checks:
            return ()

        # Build deduplication key
        key_map: Dict[str, List[CognitiveCheck]] = {}

        for check in checks:
            key = self._make_check_dedup_key(check)
            if key not in key_map:
                key_map[key] = []
            key_map[key].append(check)

        # Merge checks with same key
        merged_checks = []
        for key, group in key_map.items():
            if len(group) == 1:
                # No merge needed
                merged_checks.append(group[0])
            else:
                # Merge multiple checks
                merged = self._merge_checks(group)
                merged_checks.append(merged)

        return tuple(merged_checks)

    def rank_checks(self, checks: Sequence[CognitiveCheck]) -> Tuple[CognitiveCheck, ...]:
        """
        Rank checks by diagnostic value.

        Scores each check based on:
        - priority (direct importance)
        - information_gain (expected diagnostic value)
        - severity (criticality of related contradictions)
        - merge_count (confidence from multiple sources)
        - concept_count (scope of impact)

        Returns checks sorted by score (highest first), with ranking metadata added.

        Does NOT mutate original checks.
        """
        if not checks:
            return ()

        # Score each check
        scored_checks = []
        for check in checks:
            score, reason = self._compute_ranking_score(check)
            scored_checks.append((check, score, reason))

        # Sort by score (descending), then by ID (deterministic tiebreaker)
        scored_checks.sort(
            key=lambda x: (-x[1], x[0].id)  # Negative for descending, ID for determinism
        )

        # Add ranking metadata
        ranked_checks = []
        for position, (check, score, reason) in enumerate(scored_checks, start=1):
            ranked_check = self._add_ranking_metadata(
                check, score, position, reason, len(checks)
            )
            ranked_checks.append(ranked_check)

        return tuple(ranked_checks)

    def _compute_ranking_score(self, check: CognitiveCheck) -> tuple[float, str]:
        """
        Compute diagnostic value score for a check.

        Returns: (score, reason_string)
        """
        metadata = check.metadata or {}

        # Extract components
        priority = float(check.priority or 0.0)
        information_gain = float(metadata.get("information_gain", 0.0) or 0.0)
        merge_count = float(metadata.get("merge_count", 1.0) or 1.0)
        affected_concepts = metadata.get("affected_concept_ids", ())
        concept_count = float(len(affected_concepts))

        # Severity from the check itself
        severity_value = check.severity.value if hasattr(check.severity, 'value') else str(check.severity)
        severity_score = self._get_severity_score(severity_value)

        # Normalize merge_count (cap at 5 to avoid dominance)
        normalized_merge = min(merge_count / 5.0, 1.0)

        # Normalize concept_count (cap at 10)
        normalized_concepts = min(concept_count / 10.0, 1.0)

        # Compute weighted score
        score = (
            priority * self.ranking_config.priority_weight
            + information_gain * self.ranking_config.information_gain_weight
            + severity_score * self.ranking_config.severity_weight
            + normalized_merge * self.ranking_config.merge_count_weight
            + normalized_concepts * self.ranking_config.concept_count_weight
        )

        # Build reason string
        reason = (
            f"priority={priority:.2f} "
            f"info_gain={information_gain:.2f} "
            f"severity={severity_score:.2f} "
            f"merge={normalized_merge:.2f} "
            f"concepts={normalized_concepts:.2f}"
        )

        return score, reason

    def _get_severity_score(self, severity_value: str) -> float:
        """Map severity to score"""
        severity_map = {
            "high": self.ranking_config.severity_high,
            "medium": self.ranking_config.severity_medium,
            "low": self.ranking_config.severity_low,
        }
        return severity_map.get(severity_value.lower(), 0.5)

    def _add_ranking_metadata(
        self,
        check: CognitiveCheck,
        score: float,
        position: int,
        reason: str,
        total_checks: int,
    ) -> CognitiveCheck:
        """Add ranking metadata to check (returns new check, doesn't mutate original)"""
        new_metadata = dict(check.metadata or {})
        new_metadata["ranking_score"] = score
        new_metadata["ranking_position"] = position
        new_metadata["ranking_reason"] = reason
        new_metadata["ranking_version"] = 1

        # Create new check with updated metadata
        ranked_check = CognitiveCheck(
            id=check.id,
            check_type=check.check_type,
            status=check.status,
            title=check.title,
            question=check.question,
            reason=check.reason,
            priority=check.priority,
            severity=check.severity,
            affected_hypothesis_ids=check.affected_hypothesis_ids,
            required_evidence_ids=check.required_evidence_ids,
            answer_options=check.answer_options,
            recommended_source=check.recommended_source,
            expected_information_gain=check.expected_information_gain,
            created_iteration=check.created_iteration,
            would_block_output=check.would_block_output,
            metadata=new_metadata,
        )
        return ranked_check

    def _make_check_dedup_key(self, check: CognitiveCheck) -> str:
        """Build deduplication key for a check"""
        metadata = check.metadata or {}

        # Components of the key (NOT including source_group_ids or affected_concept_ids)
        check_type = check.check_type.value if hasattr(check.check_type, 'value') else str(check.check_type)
        evidence_ids = ",".join(sorted(check.required_evidence_ids or ()))
        group_mode = metadata.get("group_mode", "")

        # Build answer semantics signature from answer_options
        # This MUST differ if the answer options differ
        answer_sig = ""
        if check.answer_options:
            answer_values = []
            for opt in check.answer_options:
                # Get direction from the expected_direction field, not metadata
                direction = opt.expected_direction if hasattr(opt, 'expected_direction') else "UNKNOWN"
                if isinstance(direction, str):
                    direction = direction
                else:
                    direction = str(direction)
                # Include the value to ensure YES:SUPPORT vs NO:SUPPORT are different
                answer_values.append(f"{opt.value}={direction}")
            # Sort to ensure deterministic order
            answer_sig = "|".join(sorted(answer_values))

        # Combine into key (source_group_ids NOT included - groups are merged, not dedup key)
        key = f"{check_type}|{evidence_ids}|{group_mode}|{answer_sig}"
        return key

    def _merge_checks(self, checks: List[CognitiveCheck]) -> CognitiveCheck:
        """Merge multiple checks into one"""
        if not checks:
            raise ValueError("Cannot merge empty check list")

        # Use first check as base
        base_check = checks[0]

        # Collect affected concept IDs from all checks
        all_concept_ids = []
        all_contradiction_ids = []
        all_group_ids = set()

        for check in checks:
            metadata = check.metadata or {}
            affected = metadata.get("affected_concept_ids", ())
            all_concept_ids.extend(affected)

            contradictions = metadata.get("source_contradiction_ids", ())
            all_contradiction_ids.extend(contradictions)

            groups = metadata.get("source_group_ids", ())
            all_group_ids.update(groups)

        # Remove duplicates and sort deterministically
        unique_concepts = tuple(sorted(set(all_concept_ids)))
        unique_contradictions = tuple(sorted(set(all_contradiction_ids)))
        unique_groups = tuple(sorted(all_group_ids))

        # Calculate merged priority and information gain
        max_priority = max(float(c.priority or 0.0) for c in checks)
        max_info_gain = max(
            float(c.metadata.get("information_gain", 0.0) or 0.0) for c in checks
        )

        # Build merged metadata
        base_metadata = dict(base_check.metadata or {})
        base_metadata["affected_concept_ids"] = unique_concepts
        base_metadata["source_concept_ids"] = unique_concepts
        base_metadata["source_contradiction_ids"] = unique_contradictions
        base_metadata["source_group_ids"] = unique_groups
        base_metadata["information_gain"] = max_info_gain
        base_metadata["merged_from_concepts"] = unique_concepts
        base_metadata["merged_from_contradictions"] = unique_contradictions
        base_metadata["merge_count"] = len(checks)

        # Create merged check with new ID
        self._check_counter += 1
        merged_check = CognitiveCheck(
            id=f"check_merged_{self._check_counter}",
            check_type=base_check.check_type,
            status=base_check.status,
            title=base_check.title,
            question=base_check.question,
            reason=base_check.reason,
            priority=max_priority,
            severity=base_check.severity,
            affected_hypothesis_ids=base_check.affected_hypothesis_ids,
            required_evidence_ids=base_check.required_evidence_ids,
            answer_options=base_check.answer_options,
            recommended_source=base_check.recommended_source,
            expected_information_gain=max_info_gain,
            created_iteration=base_check.created_iteration,
            would_block_output=base_check.would_block_output,
            metadata=base_metadata,
        )

        return merged_check
