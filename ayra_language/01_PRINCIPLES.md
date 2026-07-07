# AYRA Design Principles

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** Guiding design and implementation principles

---

## CORE PRINCIPLES

### 1. Clinical Coherence Before Aesthetic Coherence

The visual language must be driven by clinical reasoning, not by design trends.

**Question:** Does this visual choice help the radiologist understand the clinical thinking?

**Test:** Remove the feature. Does the clinical reasoning become less clear?

**Examples:**

✅ YES: Node glowing when activated (shows evidence is being considered)

✅ YES: Edge weight visualization (shows strength of evidence pathway)

❌ NO: Color gradients just to look modern (no clinical meaning)

❌ NO: Smooth animations that delay information visibility (function over form)

---

### 2. Transparency Over Confidence

If AYRA is uncertain, show uncertainty.

If AYRA is missing evidence, show what is missing.

If AYRA has conflicting hypotheses, show the conflict.

**Never:**
- Hide limitations to appear more capable
- Suggest diagnoses with unclear evidence
- Pretend confidence when evidence is weak
- Simplify explanations at the cost of accuracy

**Always:**
- Show what is known and unknown
- Explain how much evidence supports each diagnosis
- Flag contradictions in the reasoning
- Let radiologist make the final decision

---

### 3. Respect for Radiologist Expertise

AYRA is not smarter than the radiologist.

AYRA has access to the medical literature codified in the knowledge graph.

The radiologist has pattern recognition, clinical judgment, and patient context.

**Principle:** AYRA provides evidence and explanation. The radiologist provides diagnosis.

**Behavior:**
- AYRA suggests. It does not prescribe.
- AYRA flags gaps. It does not judge the radiologist for missing them.
- AYRA explains. It does not condescend.

---

### 4. Completeness Through Clarity, Not Through Information Overload

AYRA shows all relevant clinical information.

AYRA does NOT show:
- All possible information
- Technical internals
- Intermediate reasoning steps that don't matter clinically
- System status that isn't clinically relevant

**Principle:** Every visible element serves a clinical purpose.

**Test:** Can the radiologist understand this without domain expertise in AI?

---

### 5. Motion Has Meaning; Stillness Has Meaning

Every animated element represents clinical information.

Every static element represents stable clinical state.

**Motion meanings:**
- Activation spreading = evidence propagating
- Conflict oscillation = competing hypotheses
- Guardian appearance = critical gap detected
- Crystallization = hypothesis solidifying

**Stillness meanings:**
- Inactive nodes = findings not yet considered
- Still edges = pathways not activated
- Quiet Guardian = no critical gaps
- Silence = diagnostic clarity or intentional reflection

---

### 6. The Graph Is Not the Only Story

The Living Sphere is the primary clinical visualization.

But the interface also shows:
- Diagnostic activation levels
- Next best questions
- Evidence gaps (Guardian)
- Report construction
- Clinical explanations

**Principle:** The graph shows how AYRA thinks. The rest of the interface shows what AYRA concludes.

---

### 7. Guardian Attention Without Guardian Judgment

The Guardian identifies what might be missed.

The Guardian does NOT:
- Judge the radiologist's work
- Create urgency or panic
- Demand attention
- Score quality of work

The Guardian:
- Calmly indicates what is unknown
- Explains why it matters clinically
- Leaves decision to radiologist
- Withdraws attention when gaps are addressed

---

### 8. One Finding, One Processing

Never double-count a finding.

When the radiologist reports "consolidation," AYRA processes it once:
- Once through the knowledge graph
- Once for evidence propagation
- Once for activation updates
- Once for next question selection

Never ask about consolidation twice.
Never update the diagnosis twice.
Never show it in two different contexts.

**Clinical Coherence:** One finding = one clinical event.

---

### 9. Questions Must Have Discriminative Value

Every question AYRA asks must change clinical reasoning.

**Forbidden:**
- Checklist questions with no diagnostic impact
- Questions already implicitly answered
- Questions that probe the same evidence pathway
- Questions asked to confirm something already clear

**Allowed:**
- Questions that distinguish between active diagnoses
- Questions that close critical evidence gaps
- Questions that prevent missed findings
- Questions with clinical context (location, distribution, etc.)

---

### 10. UNKNOWN ≠ NEGATIVE ≠ POSITIVE

Three clinical states:

**UNKNOWN:** Finding has not been evaluated.
- Guardian flags this
- Radiologist may choose to evaluate or defer
- Not a clinical failure

**NEGATIVE:** Finding has been evaluated and is absent.
- System documents this
- Affects reasoning about what it is NOT
- Supports exclusion of diagnoses

**POSITIVE:** Finding has been evaluated and is present.
- Activates diagnoses it supports
- Increases reasoning confidence
- Drives next question selection

**Critical Safety:** Never confuse these three states.

---

### 11. Explanation Follows Action

When AYRA does something visible (activates a diagnosis, flags a gap, changes a recommendation), it explains why.

**Explanation should answer:**
- What clinical state changed?
- Why did it change?
- What evidence drove this change?
- What is still uncertain?

**Explanation should NOT:**
- Justify itself (the radiologist decides if it is right)
- Blame the radiologist
- Oversimplify complex reasoning
- Hide nuance

---

### 12. Clinical Silence Preferred to Technical Chatter

When the clinical reasoning is clear, AYRA is quiet.

AYRA does not:
- Announce "ready" if it is always ready
- Explain obvious clinical facts
- Fill silence with status updates
- Use notification spam

AYRA does:
- Speak when there is clinical news (conflict, insight, gap)
- Wait for radiologist thinking
- Let the graph show stable states
- Interrupt only for clinical significance

---

## DESIGN PROCESS

Every AYRA feature goes through this gate:

1. **Clinical Question:** Does this help radiologists make better decisions?
2. **Explainability Test:** Can the radiologist understand why this is happening?
3. **Safety Test:** Could this contribute to missed findings or wrong diagnoses?
4. **Simplicity Test:** Is this the simplest way to show this clinical information?
5. **Conflict Test:** Does this contradict any core principle?

If any gate is failed, the feature is redesigned or deleted.

---

## ANTI-PATTERNS

### ❌ Anti-Pattern 1: Decorative Confidence in Evidence Navigation

**Problem:** AYRA shows high confidence in its next-question selection when evidence is actually inconclusive.

**Why it fails:** Radiologist follows AYRA down wrong evidence pathways.

**Fix:** Show uncertainty in navigation clearly (evidence gaps, alternative pathways). Let radiologist choose different evidence trajectory if clinically indicated.

---

### ❌ Anti-Pattern 2: Checklist Enforcement

**Problem:** AYRA asks questions like a form, regardless of clinical relevance.

**Why it fails:** Radiologist feels controlled, not guided.

**Fix:** Every question must distinguish between active diagnoses.

---

### ❌ Anti-Pattern 3: Guardian As Judge

**Problem:** Guardian shames or criticizes radiologist for gaps.

**Why it fails:** Radiologist distrusts Guardian instead of using it as a tool.

**Fix:** Guardian is neutral. "This finding has not been evaluated" not "You missed this."

---

### ❌ Anti-Pattern 4: Technical Jargon In Clinical Mode

**Problem:** UI shows node IDs, graph structure, activation functions.

**Why it fails:** Radiologist cannot trust what they don't understand.

**Fix:** Clinical language only. "Ground glass supports viral pneumonia" not "node_gg → node_viral (+0.47)"

---

### ❌ Anti-Pattern 5: Information Overload

**Problem:** Every possible piece of reasoning data is visible.

**Why it fails:** Radiologist cannot find the clinically relevant signal.

**Fix:** Show only what is clinically actionable. Hide intermediate reasoning.

---

### ❌ Anti-Pattern 6: Fake Certainty

**Problem:** AYRA makes a diagnosis sound certain when alternatives remain plausible.

**Why it fails:** Radiologist gets overconfident and misses alternatives.

**Fix:** Always show active differential diagnoses. Always explain why some are less likely.

---

## PRINCIPLES IN PRACTICE

### Example 1: UNKNOWN Finding

**Scenario:** Radiologist has not assessed hilar lymphadenopathy.

**Guardian Response (Correct):**
"Hilar/mediastinal lymphadenopathy: not yet evaluated. This could distinguish sarcoidosis from other diagnoses."

**Not This (Incorrect):**
"ALERT: You forgot to look at the hilar region!"

"ALERT" implies criticism. "Not yet evaluated" is factual and leaves decision to radiologist.

---

### Example 2: Conflicting Hypotheses

**Scenario:** Evidence supports both organizing pneumonia and viral pneumonia.

**AYRA Response (Correct):**
Shows both diagnoses with supporting evidence:
- OP (0.68): consolidation + peribronchovascular + ground glass
- Viral (0.52): acute presentation + ground glass + bilateral

Next question: "Is there air bronchogram?" (distinguishes OP)

**Not This (Incorrect):**
"OP is the answer. Viral is wrong."

**Not This (Incomplete):**
"Could be several things. Need more info."

---

### Example 3: Clinical Certainty

**Scenario:** UIP diagnosis is strongly supported (honeycombing + reticulation + traction bronchiectasis + subpleural).

**AYRA Response (Correct):**
"UIP with high confidence. All mandatory findings present. Remaining evaluation: assess extent and screen for complications."

**Not This (Overconfident):**
"This is definitely UIP. No other option."

"High confidence" is honest. Leaving room for other evaluation steps respects radiologist judgment.

---

## IMPLEMENTATION GUARDRAILS

### Do NOT

- Add features without clinical justification
- Change visual language without discussing impact on clinical understanding
- Hide uncertainty to make AYRA seem smarter
- Ask questions that don't discriminate diagnoses
- Create features that pressure radiologist toward any diagnosis
- Use alarms or urgent tones without clinical emergency
- Show technical information in clinical view
- Clone UI patterns from non-medical software

### Do

- Document why every visual element exists
- Test features with radiologists first
- Explain limitations clearly
- Build on evidence-based medicine
- Preserve radiologist authority
- Make silence and stillness meaningful
- Keep the knowledge graph as the source of truth
- Version all decisions

---

## CORE COMMITMENT

Every principle serves one mission:

**Help radiologists make better decisions with confidence and clarity.**

If a principle conflicts with this mission, it must be revisited.

If a feature conflicts with a principle, it must be removed.

Patient safety is non-negotiable.

Radiologist trust is non-negotiable.

Clinical coherence is non-negotiable.
