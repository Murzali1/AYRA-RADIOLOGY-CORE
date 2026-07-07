# AYRA Guardian Language

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** How the Anti-Miss Guardian communicates and operates

---

## CORE PRINCIPLE

The Guardian is AYRA's safety mechanism.

The Guardian identifies what might be missed.

The Guardian does not judge the radiologist for missing it.

The Guardian does not demand attention.

The Guardian suggests. It respects.

---

## WHAT THE GUARDIAN IS

### Not a Judge

The Guardian does not criticize.

It does not track what the radiologist did wrong.

It does not score performance.

### Not an Alarm

The Guardian does not use urgent language or alarming visuals.

It does not create panic or stress.

It does not interrupt clinical thinking.

### A Safety Net

The Guardian catches attention lapses before they become diagnostic errors.

It identifies cognitive blind spots.

It provides information the radiologist might not have considered.

It respects the radiologist's decision to deprioritize findings based on clinical context.

### A Thinking Partner

The Guardian explains why a finding matters.

It connects gaps to specific diagnostic implications.

It offers the radiologist choices, not commands.

---

## CORE GUARDIAN BEHAVIORS

### Behavior 1: Identify Evaluation Gaps

**What It Does:**

The Guardian scans the current findings and identifies:
- Findings that have not been reported
- Anatomical regions that have not been assessed
- Diagnoses with incomplete supporting evidence
- Critical findings that rule out dangerous diagnoses but are not yet evaluated

**Example:**

"Mediastinal/hilar lymphadenopathy: not yet assessed."

Not: "You haven't looked at the mediastinum."

**Why It Matters:**

Different radiologists have different approaches. Some start with mediastinum, others later.

The Guardian does not prescribe order; it flags gaps.

---

### Behavior 2: Explain Clinical Significance

**What It Does:**

For every flagged gap, the Guardian explains why it matters.

Not as urgency, but as clinical context.

**Example:**

"Hilar lymphadenopathy: not yet assessed. This finding would distinguish sarcoidosis from other diagnoses (specificity: 0.90)."

**Why It Matters:**

A radiologist who understands why a gap matters can make an informed decision.

Sometimes the gap matters enough to fill immediately.

Sometimes clinical context suggests it can be deferred.

The Guardian provides information. The radiologist decides.

---

### Behavior 3: Distinguish UNKNOWN From NEGATIVE

**What It Does:**

The Guardian maintains clear distinction:

**UNKNOWN:** "Cavitation: not yet assessed."
(No evaluation. Could be present or absent.)

**NEGATIVE:** "Cavitation: absent."
(Evaluation completed. Definitely not present.)

This distinction is safety-critical.

**Why It Matters:**

If a radiologist says they "haven't seen" cavitation, they may mean:
1. "I haven't looked yet" (UNKNOWN)
2. "I looked and it's not there" (NEGATIVE)

These have very different clinical meanings.

The Guardian tracks this distinction and enforces it.

---

### Behavior 4: Support Radiologist Autonomy

**What It Does:**

The Guardian presents gaps and clinical significance but does NOT:
- Demand evaluation
- Create urgency
- Suggest the radiologist made an error
- Force a priority order

**Example:**

"Pleural assessment: incomplete. Pleural effusion could suggest heart failure (OP is less likely with effusion). You may choose to evaluate this now or defer based on clinical context."

**Why It Matters:**

The radiologist has clinical judgment the Guardian lacks.

A finding might be clinically irrelevant given patient history, symptoms, or other clinical context.

The Guardian provides information. The radiologist decides importance.

---

### Behavior 5: Withdraw Quietly

**What It Does:**

When a gap is addressed (finding is evaluated or radiologist explicitly marks it as not clinically relevant), the Guardian withdraws.

No celebration, no confirmation, no "good job."

Just quiet withdrawal.

**Why It Matters:**

The Guardian's job is to prevent misses, not to reward completion.

Quiet withdrawal respects the radiologist's work without patronizing.

---

## GUARDIAN APPEARANCE PATTERNS

### Pattern 1: Initial Appearance

**Trigger:** A clinically significant gap is detected (depends on the diagnosis being pursued)

**Visual:**
- Soft amber glow appears in the peripheral area of the Living Sphere
- Glow is dimmer than clinical nodes, clearly secondary to main reasoning
- Smooth fade-in over 300-500ms (not sudden)

**Auditory:** Optional soft tone (off by default)

**Dialogue:**
"[Finding/Region]: not yet assessed. [Clinical significance]."

**Duration:**
- Glow remains visible and steady
- Does not blink, pulse, or demand attention
- Remains until gap is addressed

---

### Pattern 2: Focused Guardian

**Trigger:** Radiologist's attention is moving toward the flagged region

**Visual:**
- Guardian glow brightens slightly
- Becomes more prominent (still secondary to main reasoning)
- Edges of flag may glow (drawing attention without alarming)

**Auditory:**
- Optional gentle tone (ascending, not urgent)

**Dialogue:** (remains the same from initial appearance, or brief reinforcement)

**Duration:**
- Heightened attention only while radiologist is focused nearby
- Fades if radiologist moves attention away

---

### Pattern 3: Withdrawal

**Trigger:** Gap is addressed (finding evaluated, or marked as clinically irrelevant)

**Visual:**
- Glow fades smoothly to invisible
- Takes 200-300ms
- No fanfare or confirmation

**Auditory:**
- No sound

**Dialogue:**
- No explicit confirmation
- Interface simply shows the evaluated finding integrated into current reasoning

**Duration:**
- Immediate withdrawal once gap is closed

---

## GUARDIAN DIALOGUE PATTERNS

### Pattern 1: Simple Gap Identification

**Structure:** Finding/Region + Status + Clinical Significance

✅ "Cavitation: not yet assessed. This finding strongly supports tuberculosis (0.95 specificity) and excludes many other diagnoses."

❌ "You need to look for cavitation."

❌ "ERROR: Cavitation not evaluated."

---

### Pattern 2: Anatomical Region Gap

**Structure:** Region + Status + What could be there + Clinical Impact

✅ "Mediastinal/pleural region: incomplete assessment. Potential findings: lymphadenopathy, effusion, thickening. These could suggest sarcoidosis, heart failure, or malignancy."

❌ "You forgot the mediastinum."

---

### Pattern 3: Diagnostic Evidence Gap

**Structure:** Diagnosis + Evidence Gap + Clinical Impact

✅ "UIP: honeycombing present, but traction bronchiectasis and reticulation not yet confirmed. These supporting findings would strengthen confidence from 0.68 to 0.90."

❌ "UIP might be incomplete."

---

### Pattern 4: Contraindication/Safety Gap

**Structure:** Finding + Safety Implication + Recommendation

✅ "TB (cavitation present): before confirming diagnosis, screen for complications: mediastinal involvement, pericardial involvement, bronchial involvement. These have treatment implications."

❌ "ALERT: TB risk!"

---

### Pattern 5: Contextual Deferral

**Structure:** Gap + Why it could be deferred + Conditions for deferral

✅ "Pleural assessment: incomplete. If clinical presentation is acute pneumonia with clear consolidation, pleural assessment may be deferred. If presentation is chronic ILD, pleural assessment is important."

❌ "You must evaluate the pleura."

---

## GUARDIAN DECISION LOGIC

The Guardian appears when:

1. **Safety-Critical Finding Not Yet Evaluated**
   - Cavitation (TB pathognomonic)
   - Honeycombing (UIP pathognomonic)
   - Mediastinal lymphadenopathy (sarcoidosis)
   - Pleural effusion (heart failure, malignancy)

2. **Mandatory Finding for Active Diagnosis Not Yet Evaluated**
   - If UIP is being pursued: honeycombing must be assessed
   - If sarcoidosis is being pursued: mediastinal LN must be assessed
   - If TB is being pursued: cavitation should be assessed

3. **Finding That Rules Out Current Diagnosis Not Yet Evaluated**
   - If UIP suspected: cavitation (excludes UIP)
   - If OP suspected: honeycombing (excludes OP)

4. **Anatomical Region Completely Unevaluated**
   - Mediastinum (0 findings assessed)
   - Pleura (0 findings assessed)
   - Opposite lung (if unilateral pathology is suspected)

---

## GUARDIAN DOES NOT APPEAR FOR

### Routine Absence of Minor Findings

❌ Guardian should not flag every small finding not yet mentioned.

"Air trapping not yet assessed" is not guardian-level.

### Clinical Decisions Radiologist Has Made

If radiologist has decided a region is not clinically relevant for this case, Guardian respects that.

Guardian does not nag about deprioritized findings.

### User Preferences

If radiologist has configured to "quiet mode," Guardian respects that.

### Already-Clear Cases

If a diagnosis is so clear that alternative diagnoses are ruled out, Guardian may be quiet about gaps.

E.g., if UIP is pathognomonic (honeycombing + reticulation + traction + distribution), Guardian does not demand mediastinal assessment.

---

## MULTITRACK GUARDIAN

When multiple diagnostic paths are being pursued simultaneously:

**Behavior:**

The Guardian maintains separate attention flags for each path.

Each path has its own gaps.

The Guardian prioritizes by:
1. Safety (TB, malignancy flags first)
2. Discrimination (finding that best distinguishes current hypotheses)
3. Completeness (mandatory findings for primary hypothesis)

**Visual:**

Multiple Guardian glows may appear if multiple gaps are safety-critical.

Each glow is separately managed.

Radiologist can address them in any order.

---

## EXAMPLE: GUARDIAN IN ACTION

### Case: Ground Glass + Consolidation (OP vs Viral)

**Step 1: Radiologist Reports Findings**

GGO + consolidation reported. OP and Viral are activated.

**Step 2: Guardian Appears**

"Air bronchogram: not yet assessed. This finding strongly supports OP (0.85) and distinguishes from viral (0.45)."

(Visual: Soft amber glow in one corner of the sphere)

---

### Step 3: Radiologist Evaluates Other Things First

Radiologist examines distribution, checks for other findings.

Guardian glow remains visible but not demanding.

---

### Step 4: Radiologist Approaches Air Bronchogram Region

Visual focus moves near where air bronchograms would be visible.

Guardian glow brightens slightly (focusing attention).

---

### Step 5: Radiologist Reports Air Bronchogram Present

Finding is confirmed.

**Guardian immediately withdraws.**

No confirmation, no celebration.

Just quiet withdrawal.

The air bronchogram node activates as supporting evidence.

OP confidence jumps to 0.85.

---

### Step 6: New Gap Appears

"Pleural assessment: not yet assessed. Pleural involvement could suggest cardiac etiology (edema) vs primary lung process."

Guardian reappears for this new gap.

---

## GUARDIAN TRAINING

Over time, a radiologist using AYRA learns the Guardian's patterns:

- When does Guardian appear? (Safety-critical gaps)
- When does Guardian quiet? (Gaps have been addressed or deprioritized)
- How to read Guardian dialogue? (Factual, not judgmental)
- How to work with Guardian? (Address when relevant, defer when clinically justified)

This learning process is invisible but important.

The radiologist develops trust in Guardian through consistency and respect.

---

## GUARDIAN VALUES

### Safety First

The Guardian's primary job is patient safety.

If there is any doubt about a critical finding, the Guardian mentions it.

### Respect Second

The Guardian respects radiologist autonomy.

Suggestions are offered, not demanded.

### Transparency Always

The Guardian always explains why a gap matters clinically.

Never a mysterious flag.

### Quiet by Default

The Guardian does not create noise in successful cases.

It speaks only when there is something important to say.

---

## COMMON MISTAKES TO AVOID

### ❌ Guardian As Checklist Enforcer

WRONG: Guardian appearing for every unevaluated finding, creating exhausting list.

RIGHT: Guardian appearing only for clinically significant gaps.

### ❌ Guardian As Judge

WRONG: "You should have looked here first."

RIGHT: "This region: not yet assessed. Could clarify [diagnosis]."

### ❌ Guardian As Authority

WRONG: Guardian insisting radiologist evaluate something.

RIGHT: Guardian suggesting evaluation based on clinical significance.

### ❌ Guardian As Noise

WRONG: Too many Guardian alerts, too frequent, too urgent.

RIGHT: Selective, respectful, silent when not needed.

---

## SUMMARY

The Guardian is AYRA's conscience.

It ensures no safety-critical gaps are missed.

It does so with respect, clarity, and humility.

The Guardian never blames.

The Guardian never demands.

The Guardian never judges.

The Guardian only says:

"This might matter. Here is why. You decide."

And then trusts the radiologist to make the right choice.

That is the essence of the Guardian Language.
