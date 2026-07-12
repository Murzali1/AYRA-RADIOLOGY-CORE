# Phase 3B Check Schema Alignment

**Date:** 2026-07-12  
**Purpose:** Document actual CognitiveCheck/CheckOption schema and concept layer mapping strategy  
**Status:** Schema freeze for Phase 3B Part 1

---

## 1. CognitiveCheck Schema (Actual)

### Required Fields

| Field | Type | Purpose | Concept Usage |
|-------|------|---------|---------------|
| `id` | str | Unique check ID | `check_{concept}_{group}_{counter}_{iter}` |
| `check_type` | CheckType | Type of check | `REVIEW_REQUIRED_EVIDENCE`, `DISCRIMINATE_CONCEPTS`, `RESOLVE_CONTRADICTION` |
| `status` | CheckStatus | Current status | `CheckStatus.PROPOSED` (always on creation) |
| `title` | str | Check title | "Verify {group_id}" |
| `question` | str | Question asked | "Is {evidence_id} present?" |
| `reason` | str | Why this check | "Required evidence for {concept_id}: {evidence_id}" |
| `priority` | float | 0.0–1.0 | ALL: 0.8, ANY: 0.7, AT_LEAST: 0.6, discriminate: 0.85, resolve: 0.9 |
| `severity` | ContradictionSeverity | CRITICAL/HIGH/MEDIUM/LOW | Based on blocking status |

### Optional Fields with Defaults

| Field | Type | Default | Concept Usage |
|-------|------|---------|---------------|
| `source_contradiction_ids` | Tuple[str,...] | () | Contradiction IDs this check resolves |
| `affected_hypothesis_ids` | Tuple[str,...] | () | Hypothesis IDs affected; concept IDs in metadata |
| `required_evidence_ids` | Tuple[str,...] | () | Evidence IDs this check covers |
| `target_scope` | Optional[str] | None | Not used in concept checks |
| `target_series_id` | Optional[str] | None | Not used in concept checks |
| `target_node_id` | Optional[str] | None | Not used in concept checks |
| `answer_options` | Tuple[CheckOption,...] | () | Possible answers |
| `recommended_source` | CheckSource | USER | IMAGE for imaging-based checks |
| `expected_information_gain` | float | 0.5 | Information gain 0.0–1.0 |
| `would_block_output` | bool | False | True if concept INSUFFICIENT_DATA |
| `created_iteration` | int | 0 | Iteration where check created |
| `answered_iteration` | Optional[int] | None | Iteration where check answered |
| `answer` | Optional[str] | None | Given answer (runtime) |
| `answer_confidence` | Optional[float] | None | Confidence in answer (runtime) |
| `metadata` | Dict[str, Any] | {} | **Concept metadata stored here** |

---

## 2. CheckOption Schema (Actual)

### Required Fields

| Field | Type | Purpose | Concept Usage |
|-------|------|---------|---------------|
| `value` | str | Answer value | "YES", "NO", "UNCERTAIN" |
| `label` | str | Display text | "Yes", "No", "Uncertain" |
| `effect` | str | Effect description | "Supports evidence", "Inhibits concept", "No change" |

### Optional Fields

| Field | Type | Default | Concept Usage |
|-------|------|---------|---------------|
| `target_hypothesis_ids` | Tuple[str,...] | () | Empty; concept targets in metadata |
| `expected_direction` | Optional[str] | None | "SUPPORT", "INHIBIT", "NO_CHANGE" |
| `metadata` | Dict[str, Any] | {} | Answer-level concept metadata |

---

## 3. Concept Metadata Strategy

**Location:** `CognitiveCheck.metadata` and `CheckOption.metadata`

### CognitiveCheck.metadata structure

```python
metadata = {
    # Reasoning level
    "reasoning_level": "concept",  # vs "hypothesis", "pattern"
    
    # Concept layer identifiers
    "affected_concept_ids": ("concept_id_1", "concept_id_2"),
    "source_concept_ids": ("concept_id_1",),
    "source_group_ids": ("group_id_1", "group_id_2"),
    
    # Group semantics
    "group_mode": "ANY" | "ALL" | "AT_LEAST",
    "minimum_matches": 1,  # for AT_LEAST
    "missing_count": 2,
    
    # Check generation context
    "information_gain": 0.6,
    "contradiction_type": "missing_critical_concept_evidence",
    "discriminating_evidence": "evidence_id",
    "discriminates_between": ["concept_a", "concept_b"],
}
```

### CheckOption.metadata structure

```python
metadata = {
    "target_concept_ids": ("concept_id",),  # concept affected by this option
    "expected_concept_effects": {
        "concept_id": {
            "direction": "SUPPORT",  # or INHIBIT, NO_CHANGE
            "strength": 0.7,
            "reason": "Satisfies ANY group"
        }
    }
}
```

---

## 4. Mapping: Concept Fields → Actual Schema

| Concept Field | Location in CognitiveCheck | Rationale |
|---|---|---|
| `affected_concept_ids` | `metadata["affected_concept_ids"]` | Not a hypothesis ID |
| `source_concept_ids` | `metadata["source_concept_ids"]` | Generator context, not primary targets |
| `source_group_ids` | `metadata["source_group_ids"]` | Group structure for preview logic |
| `answer_domain` | `metadata["group_mode"]` + length of `answer_options` | Implicit in options tuple |
| `source_evidence_ids` | `required_evidence_ids` | Directly applicable |

---

## 5. ConceptCheckEffectPreview Alignment

**Note:** Use existing `CheckEffectPreview` schema, not new `ConceptCheckEffectPreview`

### Mapping

| ConceptCheckEffectPreview Field | CheckEffectPreview Field | Strategy |
|---|---|---|
| `check_id` | `check_id` | Direct |
| `answer` | `answer` | Direct |
| `answer_confidence` | `answer_confidence` | Direct |
| `affected_concept_ids` | `metadata["affected_concept_ids"]` | Extracted from check metadata |
| `expected_concept_effects` | `expected_effects` with metadata | Use `ExpectedCheckEffect` + concept metadata in option.metadata |
| `would_resolve_concept_conflicts` | `would_resolve_contradiction_ids` | Direct (contradiction IDs map to concepts) |
| `would_leave_unresolved` | `would_leave_unresolved_ids` | Direct |
| `would_trigger_re_evaluation` | `would_create_new_checks` | Re-evaluation triggers new checks |
| `explanation` | `explanation` | Direct |

---

## 6. ExpectedCheckEffect for Concepts

Use existing `ExpectedCheckEffect(hypothesis_id, direction, strength, reason, metadata)`.

For concept effects:

```python
ExpectedCheckEffect(
    hypothesis_id="concept_id",  # Temporarily repurpose for concept ID
    direction="SUPPORT" | "INHIBIT" | "NO_CHANGE" | "PARTIAL_SUPPORT",
    strength=0.0–1.0,
    reason="Explanation",
    metadata={
        "target_type": "concept",  # vs "hypothesis"
        "group_satisfied": True,
        "remaining_required": ["evidence_id"],
    }
)
```

**Note:** This is a semantic bridge. The field is technically `hypothesis_id`, but concept layer uses it for concept IDs. This is acceptable if:
1. ConceptEffectPreviewer correctly reads from metadata
2. Downstream consumers check metadata["target_type"]
3. No code currently depends on hypothesis_id being ONLY hypothesis IDs

---

## 7. Helper Functions (concept_check_utils.py)

**Location:** `src/core/cognitive_layer/concept_check_utils.py` (new file)

```python
def get_affected_concept_ids(check: CognitiveCheck) -> Tuple[str, ...]:
    """Extract concept IDs from check metadata"""
    return tuple(check.metadata.get("affected_concept_ids", ()))

def get_source_group_ids(check: CognitiveCheck) -> Tuple[str, ...]:
    """Extract group IDs from check metadata"""
    return tuple(check.metadata.get("source_group_ids", ()))

def get_group_mode(check: CognitiveCheck) -> str:
    """Extract group semantics"""
    return check.metadata.get("group_mode", "ANY")

def get_expected_concept_effect(
    option: CheckOption, concept_id: str
) -> Optional[Dict[str, Any]]:
    """Extract expected effect for concept from option metadata"""
    effects = option.metadata.get("expected_concept_effects", {})
    return effects.get(concept_id)

def create_concept_check_option(
    value: str,
    label: str,
    effect: str,
    target_concept_ids: Sequence[str] = (),
    expected_direction: str = "NO_CHANGE",
    concept_effects: Dict[str, Dict] = None,
) -> CheckOption:
    """Create CheckOption with concept-level metadata"""
    return CheckOption(
        value=value,
        label=label,
        effect=effect,
        target_hypothesis_ids=(),  # Empty; concept IDs in metadata
        expected_direction=expected_direction,
        metadata={
            "target_concept_ids": tuple(target_concept_ids),
            "expected_concept_effects": concept_effects or {},
        }
    )
```

---

## 8. Backward Compatibility: Hypothesis vs Concept Checks

Same `CognitiveCheck` class supports both:

### Hypothesis Check
```python
CognitiveCheck(
    id="check_hypothesis_...",
    check_type=CheckType.VERIFY_INPUT,
    status=CheckStatus.PROPOSED,
    title="Verify finding",
    question="Is X present?",
    reason="User confirmation needed",
    priority=0.5,
    severity=ContradictionSeverity.LOW,
    affected_hypothesis_ids=("hypothesis_id",),
    # metadata is empty or has hypothesis-level keys
    metadata={}
)
```

### Concept Check
```python
CognitiveCheck(
    id="check_concept_...",
    check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
    status=CheckStatus.PROPOSED,
    title="Verify evidence",
    question="Is X present?",
    reason="Required for concept",
    priority=0.7,
    severity=ContradictionSeverity.HIGH,
    affected_hypothesis_ids=(),  # Empty for concept checks
    metadata={
        "reasoning_level": "concept",
        "affected_concept_ids": ("concept_id",),
        # ... other concept metadata
    }
)
```

**Key:** Downstream consumers check `metadata["reasoning_level"]` or `metadata.get("affected_concept_ids")` to determine type.

---

## 9. CheckEffectPreview Construction for Concepts

```python
preview = CheckEffectPreview(
    check_id=check.id,
    answer="YES",
    answer_confidence=0.9,
    affected_hypothesis_ids=(),  # Empty; concepts in metadata
    expected_effects=(
        ExpectedCheckEffect(
            hypothesis_id="concept_id_1",
            direction="SUPPORT",
            strength=0.7,
            reason="Satisfies ALL group",
            metadata={"target_type": "concept"}
        ),
    ),
    would_resolve_contradiction_ids=tuple(
        c for c in check.source_contradiction_ids if c not in unresolved
    ),
    would_leave_unresolved_ids=tuple(unresolved),
    would_create_new_checks=False,
    explanation="If YES: likely to activate concept_id_1",
    metadata={
        "reasoning_level": "concept",
        "concept_check_id": check.id,
    }
)
```

---

## 10. Schema Validation Checklist

When creating concept checks, validate:

```python
✅ All required CognitiveCheck fields present
✅ check_type is REVIEW_REQUIRED_EVIDENCE, DISCRIMINATE_CONCEPTS, or RESOLVE_CONTRADICTION
✅ affected_hypothesis_ids is EMPTY () for concept checks
✅ affected_concept_ids IS in metadata
✅ answer_options tuple is non-empty
✅ All CheckOption fields valid
✅ metadata["reasoning_level"] == "concept"
✅ priority in 0.6–0.9 for concept checks
✅ severity >= MEDIUM for blocking checks
✅ expected_information_gain in 0.5–0.8 range
✅ No mutations to ConceptEvaluation or GraphState
```

---

## 11. Existing Code Not to Break

Phase 2C CheckGenerator creates checks like:

```python
CognitiveCheck(
    id="check_hypothesis_...",
    affected_hypothesis_ids=("hyp_id",),  # Direct hypothesis reference
    metadata={}  # No concept metadata
)
```

After Phase 3B Part 1:
- Existing code continues to work
- New concept checks use metadata for concept IDs
- Downstream code checks `metadata.get("reasoning_level")` to differentiate

---

## Summary

| Aspect | Decision |
|--------|----------|
| Extend CognitiveCheck? | NO — use metadata |
| Extend CheckOption? | NO — use metadata |
| New preview class? | NO — reuse CheckEffectPreview |
| Helper functions? | YES — concept_check_utils.py |
| Concept IDs field name | metadata["affected_concept_ids"] |
| Hypothesis IDs in concept checks? | Empty tuple () |
| Backward compatibility? | YES — same CognitiveCheck, differentiate on metadata |
| CheckEffectPreview for concepts? | Reuse existing, concept IDs in metadata |

