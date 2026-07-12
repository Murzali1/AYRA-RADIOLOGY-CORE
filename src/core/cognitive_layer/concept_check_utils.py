"""
Concept Check Utilities

Helper functions for working with concept-derived cognitive checks.
Bridges concept layer with CognitiveCheck/CheckEffectPreview schemas.
"""

from typing import Dict, Optional, Sequence, Tuple, Any
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckOption,
    ExpectedCheckEffect,
)


def get_affected_concept_ids(check: CognitiveCheck) -> Tuple[str, ...]:
    """Extract concept IDs affected by this check"""
    return tuple(check.metadata.get("affected_concept_ids", ()))


def get_source_group_ids(check: CognitiveCheck) -> Tuple[str, ...]:
    """Extract group IDs this check covers"""
    return tuple(check.metadata.get("source_group_ids", ()))


def get_source_concept_ids(check: CognitiveCheck) -> Tuple[str, ...]:
    """Extract source concept IDs (generator context)"""
    return tuple(check.metadata.get("source_concept_ids", ()))


def get_group_mode(check: CognitiveCheck) -> str:
    """Extract group semantics (ANY/ALL/AT_LEAST)"""
    return check.metadata.get("group_mode", "ANY")


def get_reasoning_level(check: CognitiveCheck) -> str:
    """Get reasoning level (hypothesis/pattern/concept)"""
    return check.metadata.get("reasoning_level", "hypothesis")


def is_concept_check(check: CognitiveCheck) -> bool:
    """Check if this is a concept-derived check"""
    return get_reasoning_level(check) == "concept"


def get_expected_concept_effect(
    option: CheckOption, concept_id: str
) -> Optional[Dict[str, Any]]:
    """Extract expected effect for specific concept from option"""
    effects = option.metadata.get("expected_concept_effects", {})
    return effects.get(concept_id)


def get_target_concept_ids_from_option(option: CheckOption) -> Tuple[str, ...]:
    """Extract concept IDs targeted by this option"""
    return tuple(option.metadata.get("target_concept_ids", ()))


def create_concept_check_option(
    value: str,
    label: str,
    effect: str,
    target_concept_ids: Sequence[str] = (),
    expected_direction: str = "NO_CHANGE",
    concept_effects: Dict[str, Dict] = None,
) -> CheckOption:
    """
    Create CheckOption with concept-level metadata

    Args:
        value: Answer value ("YES", "NO", "UNCERTAIN")
        label: Display label
        effect: Effect description
        target_concept_ids: Concept IDs affected by this option
        expected_direction: SUPPORT/INHIBIT/NO_CHANGE
        concept_effects: Dict of concept_id → {direction, strength, reason}

    Returns:
        CheckOption with concept metadata
    """
    return CheckOption(
        value=value,
        label=label,
        effect=effect,
        target_hypothesis_ids=(),  # Empty; concept IDs in metadata
        expected_direction=expected_direction,
        metadata={
            "target_concept_ids": tuple(target_concept_ids),
            "expected_concept_effects": concept_effects or {},
        },
    )


def extract_concept_effect_from_check(
    check: CognitiveCheck, answer: str
) -> Optional[str]:
    """Extract effect description for given answer"""
    for option in check.answer_options:
        if option.value == answer:
            return option.effect
    return None


def make_concept_effect_hypothesis_id(
    concept_id: str, check_id: str
) -> str:
    """
    Create identifier for concept in CheckEffectPreview

    Since ExpectedCheckEffect.hypothesis_id is used, we temporarily
    repurpose it for concept IDs when reasoning_level="concept".

    This is a semantic bridge; actual concept ID is identifiable via metadata.
    """
    return f"concept:{concept_id}"


def is_concept_hypothesis_id(hypothesis_id: str) -> bool:
    """Check if this is a concept ID encoded as hypothesis_id"""
    return hypothesis_id.startswith("concept:")


def extract_concept_id_from_hypothesis_id(hypothesis_id: str) -> Optional[str]:
    """Extract concept ID if this is an encoded concept reference"""
    if is_concept_hypothesis_id(hypothesis_id):
        return hypothesis_id.split(":", 1)[1]
    return None


def validate_concept_check(check: CognitiveCheck) -> Tuple[bool, Optional[str]]:
    """
    Validate that concept check has required structure

    Returns:
        (is_valid, error_message)
    """
    if not is_concept_check(check):
        return False, f"reasoning_level is '{get_reasoning_level(check)}', not 'concept'"

    affected_concepts = get_affected_concept_ids(check)
    if not affected_concepts:
        return False, "metadata['affected_concept_ids'] is empty"

    if check.affected_hypothesis_ids:
        return False, "affected_hypothesis_ids should be empty for concept checks"

    if not check.answer_options:
        return False, "answer_options tuple is empty"

    source_groups = get_source_group_ids(check)
    if not source_groups:
        return False, "metadata['source_group_ids'] is empty or missing"

    return True, None
