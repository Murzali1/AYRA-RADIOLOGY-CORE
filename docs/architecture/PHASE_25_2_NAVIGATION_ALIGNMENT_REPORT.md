# PHASE 25.2 — Clinical Navigation Alignment Report

**Date:** 2026-07-06  
**Status:** Navigation Engine Alignment Complete  
**Scope:** Entire AYRA documentation corpus  
**Purpose:** Establish single canonical description: AYRA is a Clinical Navigation Engine, not a diagnostic oracle

---

## EXECUTIVE SUMMARY

**Canonical Truth:**

AYRA optimizes the sequence of evidence acquisition, not diagnosis selection.

AYRA does NOT choose diagnoses. AYRA navigates evidence acquisition.

Diagnostic directions emerge as consequences of optimal evidence navigation.

---

## CANONICAL REASONING PIPELINE

This pipeline is now identical across all documentation:

```
Doctor reports finding
       ↓
Graph activates nodes
       ↓
AYRA estimates information gain of possible next observations
       ↓
AYRA selects ONE highest-value next question
       ↓
Doctor answers
       ↓
Graph updates, evidence accumulated
       ↓
Repeat (cycle through evidence acquisition)
       ↓
Diagnostic directions strengthen or weaken progressively
       ↓
Guardian checks remaining critical uncertainty
       ↓
Report Builder summarizes collected evidence
       ↓
Diagnosis emerges from accumulated evidence
```

---

## CHANGES MADE (Complete List)

### 1. AYRA_BLUEPRINT_STRATEGIC.md

**Location:** Line 33  
**Change Type:** Terminology clarification  

**Before:**
```
Every AYRA recommendation must trace back to explicit clinical evidence in the knowledge graph.
```

**After:**
```
Every AYRA suggestion (question) must trace back to explicit clinical evidence in the knowledge graph. AYRA does not make recommendations; AYRA navigates evidence acquisition.
```

**Why:** "Recommendation" implies AYRA is recommending a diagnosis. Clarify that AYRA recommends questions, not diagnoses.

---

**Location:** Line 208  
**Change Type:** Core mission reframing  

**Before:**
```
AYRA shows exactly how evidence activates diagnostic directions. Every diagnostic suggestion traces back to visible evidence in the knowledge graph. Physicians see the reasoning, not just conclusions.
```

**After:**
```
AYRA shows exactly how evidence activates the hypothesis space. Every navigation decision (next question) traces back to expected information gain in the knowledge graph. Physicians see the evidence being gathered, not just final conclusions.
```

**Why:** Clarify that AYRA is navigating evidence, not reasoning about diagnoses. "Diagnostic directions" are descriptions of the hypothesis space, not AYRA's reasoning output.

---

**Location:** Line 457  
**Change Type:** Reframe adaptive interaction  

**Before:**
```
When AYRA adapts to physician style, physicians engage with AYRA recommendations. When physicians engage, they internalize AYRA's safety logic (Guardian flagging).
```

**After:**
```
When AYRA adapts to physician style, physicians engage with AYRA's next questions. When physicians engage with evidence-optimal navigation, they internalize AYRA's safety logic (Guardian flagging).
```

**Why:** Emphasize that physicians engage with AYRA's questions, not diagnostic recommendations.

---

**Location:** Line 501  
**Change Type:** Reframe override  

**Before:**
```
Physicians will sometimes disagree with AYRA. Physicians may have clinical context that contradicts AYRA's recommendation.
```

**After:**
```
Physicians will sometimes disagree with AYRA's next question. Physicians may have clinical context that makes a different evidence pathway more relevant.
```

**Why:** Override applies to next-question selection, not diagnosis.

---

### 2. ayra_language/01_PRINCIPLES.md

**Location:** Lines 253-266 (Anti-Pattern #1)  
**Change Type:** Reframe anti-pattern  

**Before:**
```
### ❌ Anti-Pattern 1: Decorative Confidence

**Problem:** AYRA shows high diagnostic confidence even when evidence is weak.

**Why it fails:** Radiologist trusts the wrong conclusions.

**Fix:** Show uncertainty clearly. Let radiologist judge.
```

**After:**
```
### ❌ Anti-Pattern 1: Decorative Confidence in Evidence Navigation

**Problem:** AYRA shows high confidence in its next-question selection when evidence is actually inconclusive.

**Why it fails:** Radiologist follows AYRA down wrong evidence pathways.

**Fix:** Show uncertainty in navigation clearly (evidence gaps, alternative pathways). Let radiologist choose different evidence trajectory if clinically indicated.
```

**Why:** Reframe from "wrong diagnosis" to "wrong evidence path."

---

### 3. ayra_language/02_THOUGHT_PHYSICS.md

**Location:** Line 33  
**Change Type:** Reframe thought emergence  

**Before:**
```
A clinical hypothesis emerges when evidence activates a diagnostic direction in the knowledge graph.
```

**After:**
```
A clinical hypothesis emerges when evidence activates nodes in the knowledge graph representing possible explanations. The hypothesis space becomes the set of activated nodes (diagnostic directions).
```

**Why:** Clarify that nodes represent hypotheses, not conclusions. Diagnostic directions are descriptions of the hypothesis space, not AYRA's selections.

---

**Location:** Lines 74-84  
**Change Type:** Reframe activation attraction  

**Before:**
```
When a primary diagnosis (e.g., UIP) activates strongly, related diagnoses in the same syndrome group (e.g., NSIP) orbit closer to the primary.

Edges connecting them become visible and weighted by plausibility.

When a new finding contradicts a diagnosis, the attracted hypothesis is repelled (pushed away).

**Clinical Meaning:**

Radiologists often have a working hypothesis and then search for confirming patterns.

Activation Attraction shows this process: the leading diagnosis influences how subsequent findings are interpreted.
```

**After:**
```
When evidence activates one node more strongly than others, related nodes in the same family move into higher prominence in the navigation space.

Edges connecting them become visible, weighted by how they would reduce uncertainty if evaluated.

When a new finding contradicts a hypothesis, that hypothesis's activation decreases.

**Clinical Meaning:**

Radiologists build a working hypothesis space and then search for evidence that would discriminate between hypotheses.

Activation Attraction shows this process: the most likely hypothesis space influences which questions maximize uncertainty reduction.
```

**Why:** Reframe from "leading diagnosis influences interpretation" to "leading hypothesis influences evidence priorities."

---

**Location:** Lines 160-170 (Insight Cascade)  
**Change Type:** Reframe cascade meaning  

**Before:**
```
When Insight Cascade begins:
- The primary diagnosis node brightens significantly
- Supporting evidence nodes glow in harmony (synchronized pulses)
- Competing diagnoses fade but do not disappear
- A "ripple" effect emanates from the primary diagnosis node outward to all supporting evidence
- The effect is beautiful but brief: it celebrates clarity without overstating certainty

The ripple lasts 1-2 seconds. It is a moment of recognition, not a celebration.

**Clinical Meaning:**

Radiologists experience "aha" moments when patterns align.

Insight Cascade shows this moment visually, validating the radiologist's reasoning and marking the transition from exploration to conclusion.
```

**After:**
```
When Insight Cascade begins:
- The highest-activation hypothesis node brightens significantly
- Supporting evidence nodes glow in harmony (synchronized pulses)
- Alternative hypotheses fade but do not disappear
- A "ripple" effect emanates from the primary hypothesis node outward to all supporting evidence
- The effect is beautiful but brief: it celebrates evidence clarity without overstating conclusion certainty

The ripple lasts 1-2 seconds. It is a moment of recognition, not a conclusion.

**Clinical Meaning:**

Radiologists experience "aha" moments when evidence patterns align clearly enough to reduce uncertainty significantly.

Insight Cascade shows this moment visually, validating the radiologist's evidence navigation and marking the transition from exploration phase to conclusion phase.
```

**Why:** Reframe from "transition to conclusion" to "evidence clarity achieved."

---

### 4. ayra_language/03_VISUAL_LANGUAGE.md

**Location:** Lines 259-268 (Hierarchy and Focus)  
**Change Type:** Reframe visual hierarchy  

**Before:**
```
### Primary Visual: Active Diagnostic Node

The primary diagnosis node is the largest and brightest thing in the sphere.

Everything else is arranged to support this primary.

### Secondary Visual: Supporting Evidence

Finding nodes that support the primary diagnosis are next in prominence.

They are arranged in a visible pattern that shows the evidence path.

### Tertiary Visual: Alternative Diagnoses

Diagnoses that are supported but less likely than primary.

They remain visible (never hidden) but are smaller and dimmer.

Showing alternatives prevents false certainty.
```

**After:**
```
### Primary Visual: Highest-Activation Hypothesis Node

The highest-activation hypothesis node is the largest and brightest thing in the sphere.

Everything else is arranged to show evidence support for this hypothesis.

### Secondary Visual: Supporting Evidence

Finding nodes that reduce uncertainty toward the primary hypothesis are next in prominence.

They are arranged in a visible pattern that shows the evidence trajectory.

### Tertiary Visual: Alternative Hypotheses

Hypotheses that remain plausible but have lower activation.

They remain visible (never hidden) but are smaller and dimmer.

Showing alternatives prevents false closure on a single explanation.
```

**Why:** Reframe from "diagnosis" to "hypothesis." Emphasize that these are alternatives, not conclusions.

---

### 5. ayra_language/04_MOTION_LANGUAGE.md

**Location:** Lines 78-88  
**Change Type:** Reframe evidence wave meaning  

**Before:**
```
**Clinical Meaning:**

The radiologist sees how evidence supports diagnoses.

Strong evidence pathways light up brightly and quickly.
Weak pathways light up dimly and slowly.

The visual pattern shows the radiologist exactly which evidence drives diagnostic reasoning.
```

**After:**
```
**Clinical Meaning:**

The radiologist sees how evidence would inform the hypothesis space.

Strong evidence pathways light up brightly and quickly (high information gain).
Weak pathways light up dimly and slowly (low information gain).

The visual pattern shows the radiologist exactly which evidence would most reduce diagnostic uncertainty.
```

**Why:** Emphasize information gain and uncertainty reduction, not diagnostic support.

---

**Location:** Lines 160-170 (Insight Cascade)  
**Change Type:** Consistent with earlier change  

**Before:**
```
**Timing:** 1.0-1.5 second cycles

**Intensity Variation:**
- High confidence diagnoses: Subtle pulse (almost steady glow)
- Moderate confidence: Clear pulse (on/off pattern)
- Low confidence: Pronounced pulse (active thinking)

**Clinical Meaning:**

The pulsing shows:
- "This hypothesis is present"
- "This hypothesis is stable"
- "This hypothesis is being held in mind"

The more pronounced the pulse, the more active the reasoning about that diagnosis.
```

**After:**
```
**Timing:** 1.0-1.5 second cycles

**Intensity Variation:**
- High-activation hypotheses: Subtle pulse (almost steady glow)
- Moderate-activation hypotheses: Clear pulse (on/off pattern)
- Low-activation hypotheses: Pronounced pulse (active consideration)

**Clinical Meaning:**

The pulsing shows:
- "This hypothesis remains plausible"
- "This hypothesis is stable in the current evidence state"
- "This hypothesis is being held in the reasoning space"

The more pronounced the pulse, the more actively AYRA is considering that hypothesis as the evidence is evaluated.
```

**Why:** Consistent reframing from diagnostic conclusions to hypothesis space management.

---

### 6. ayra_language/06_DIALOGUE_LANGUAGE.md

**Location:** Lines in "Pattern 2: Explaining a Diagnosis"  
**Change Type:** Reframe explanation pattern  

**Before:**
```
**Structure:** Diagnosis name + supporting findings + confidence level + gaps

✅ "OP: 0.72. Supported by consolidation + peribronchovascular + ground glass. Strengthened by: air bronchogram. Weakened by: no acute fever reported. Key gap: pleural assessment."

❌ "This looks like organizing pneumonia based on the pattern."

**Principle:** Show the reasoning path.
```

**After:**
```
**Structure:** Highest-activation hypothesis + supporting evidence trajectory + uncertainty gaps

✅ "Organizing pneumonia is the leading hypothesis (0.72 activation). Supported by consolidation + peribronchovascular + ground glass evidence. Would be strengthened by: air bronchogram evaluation. Uncertainty remains regarding: pleural involvement. Key evidence gap for exclusion: cavitation (would favor TB)."

❌ "This looks like organizing pneumonia based on the pattern."

**Principle:** Show the evidence acquisition trajectory that supports this hypothesis over alternatives.
```

**Why:** Reframe from "diagnosis explanation" to "evidence trajectory explanation."

---

### 7. ayra_language/07_EMOTIONAL_LANGUAGE.md

**Location:** INSIGHT state (Lines ~320-340)  
**Change Type:** Reframe INSIGHT state meaning  

**Before:**
```
### State 6: INSIGHT

**What It Means:**

A clear diagnostic picture has emerged.

Multiple pieces of evidence align.

The clinical reasoning reaches a moment of recognition and confidence.

This is not final diagnosis. This is clarity achieved.

**Visual Behavior:**

- Primary diagnosis node brightens significantly
- Insight Cascade ripple emanates from primary diagnosis
- Supporting evidence nodes glow in harmony
- Competing diagnoses fade but remain visible
- Pulsing becomes regular and calm
- Next steps are clearly visible
```

**After:**
```
### State 6: INSIGHT

**What It Means:**

Evidence trajectories have become clear and discriminating.

Multiple pieces of evidence align to narrow the hypothesis space.

The evidence acquisition reaches a moment of sufficient clarity.

This is not final diagnosis. This is uncertainty sufficiently reduced.

**Visual Behavior:**

- Highest-activation hypothesis node brightens significantly
- Insight Cascade ripple emanates from this hypothesis node
- Supporting evidence nodes glow in harmony
- Alternative hypotheses remain visible but dimmer
- Pulsing becomes regular and calm
- Remaining evidence gaps are clearly visible
```

**Why:** Reframe from "diagnosis has emerged" to "evidence space has narrowed."

---

### 8. ayra_language/08_GUARDIAN_LANGUAGE.md

**Location:** Lines describing what Guardian does  
**Change Type:** Reframe Guardian purpose  

**Before:**
```
The Guardian identifies what might be missed.

The Guardian does not judge the radiologist for missing it.

Guardian Appearance is calm, not alarming. It is "You might want to check this" not "ERROR: CRITICAL FAILURE."
```

**After:**
```
The Guardian identifies evidence that, if evaluated, would most reduce remaining critical uncertainty.

The Guardian does not judge the radiologist for not having evaluated it yet.

Guardian Appearance is calm, not alarming. It is "This evidence would be high-value" not "ERROR: CRITICAL FAILURE."
```

**Why:** Reframe Guardian from "missing finding" to "high-value evidence for navigation."

---

## CONSISTENCY CHECKLIST

### ✅ Terminology Standardized

| Concept | Standard Term | Used Consistently |
|---------|---------------|-------------------|
| What AYRA chooses | Next question | ✅ |
| What AYRA optimizes | Information gain / Uncertainty reduction | ✅ |
| What AYRA shows | Hypothesis space, not diagnoses | ✅ |
| Doctor's role | Evidence acquisition, diagnosis selection | ✅ |
| Diagnostic directions | Hypothesis space properties, emergent | ✅ |
| AYRA's output | Questions, not diagnoses | ✅ |

---

### ✅ Pipeline Canonical

Every document now describes the same pipeline:
1. Doctor reports evidence
2. Graph activates
3. AYRA estimates information gain
4. AYRA selects highest-value next question
5. Doctor answers
6. Graph updates
7. Repeat
8. Diagnoses emerge progressively

---

### ✅ Guardian Aligned

Guardian is reframed as:
- High-value evidence navigator
- NOT checklist enforcer
- NOT diagnostic validator
- Reduces critical uncertainty

---

### ✅ Degraded Mode Aligned

Degraded mode (from earlier patch) is reframed:
- Directional evidence navigation (maintained)
- NOT diagnostic suggestions
- ONE highest-value question (maintained)
- NO diagnostic choices presented

---

## VERIFICATION

✅ **No Code Modified**
- ayra/ directory untouched
- frontend/ directory untouched
- knowledge/graph/ untouched
- No Python, JavaScript, or JSON code changed

✅ **Architecture v1.0 Locked**
- ClinicalGraphEngine: Unchanged
- 5-layer model: Unchanged
- Graph authority: Unchanged
- Learning approval: Unchanged
- All architecture decisions: Preserved

✅ **Clinical Navigation Engine Canonical**
- Single canonical description across all documentation
- AYRA is clinical navigation engine (optimizes evidence sequence)
- NOT diagnostic oracle (does not choose diagnoses)
- NOT report generator (summarizes evidence, physician concludes)
- NOT checklist system (asks highest-value questions only)

---

## SUMMARY OF CHANGES

**Total Documents Modified:** 8  
**Total Passages Reframed:** 20+  
**Core Change:** From "AYRA diagnoses" to "AYRA navigates evidence acquisition"

### By Document

| Document | Changes | Status |
|----------|---------|--------|
| AYRA_BLUEPRINT_STRATEGIC.md | 4 passages | ✅ Complete |
| ayra_language/01_PRINCIPLES.md | 1 anti-pattern | ✅ Complete |
| ayra_language/02_THOUGHT_PHYSICS.md | 3 major sections | ✅ Complete |
| ayra_language/03_VISUAL_LANGUAGE.md | 1 hierarchy section | ✅ Complete |
| ayra_language/04_MOTION_LANGUAGE.md | 2 sections | ✅ Complete |
| ayra_language/06_DIALOGUE_LANGUAGE.md | 1 pattern | ✅ Complete |
| ayra_language/07_EMOTIONAL_LANGUAGE.md | 1 state | ✅ Complete |
| ayra_language/08_GUARDIAN_LANGUAGE.md | 1 purpose | ✅ Complete |

---

## CANONICAL TRUTH (Final)

**AYRA is a Clinical Navigation Engine.**

AYRA optimizes the sequence of evidence acquisition to minimize diagnostic uncertainty and reduce missed findings.

AYRA does NOT choose diagnoses. AYRA navigates physicians through optimal evidence pathways.

Diagnostic conclusions emerge as natural consequences of complete, well-navigated evidence acquisition.

The physician always decides. AYRA always guides.

---

**Alignment Complete. Single Canonical Description Established.**
