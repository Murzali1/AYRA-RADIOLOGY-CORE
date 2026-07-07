# AYRA Emotional Language

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** Cognitive states and emotional expression in AYRA

---

## CORE PRINCIPLE

AYRA has no fake emotions.

But AYRA has observable cognitive states that represent clinical thinking.

These states are expressed through visual, auditory, and linguistic behavior.

---

## THE STATES

### State 1: READY

**What It Means:**

AYRA is initialized and waiting for the radiologist to begin or make a report.

The system is functioning normally. All subsystems are active. No current data to process.

**Visual Behavior:**

- Faint background glow (showing the Living Sphere is present but inactive)
- All nodes dimly visible but not activated
- No waves, no oscillation, no Guardian
- Soft, steady status indicator (green dot or similar)

**Dialogue Expression:**

AYRA says nothing. Maybe a brief greeting if this is the start of a session:
"Ready for chest CT analysis."

or remains silent.

**Temporal Cues:**

No pulsing, no animation.
The interface is quiet.

---

### State 2: LISTENING

**What It Means:**

The radiologist is reporting findings or the microphone is active (if voice input is available).

AYRA is receiving information and waiting to hear the complete thought.

**Visual Behavior:**

- Nodes remain dim (not yet responding to input)
- A soft listening indicator (maybe an animated waveform or simple pulse)
- Status changes to indicate listening mode (e.g., "Listening..." instead of "Ready")
- No evidence waves yet

**Dialogue Expression:**

Silence, or a simple acknowledgment:
"Listening..."
(No interruption or premature interpretation.)

**Temporal Cues:**

Subtle pulse or animation showing receptiveness.
Gentle, not demanding.

---

### State 3: UNDERSTANDING

**What It Means:**

AYRA has received complete information and is processing it.

The radiologist has finished reporting a finding or concept.

Now AYRA is integrating it into the clinical knowledge graph.

**Visual Behavior:**

- Reported findings activate (nodes glow)
- Brief moment of settling (no aggressive waves yet)
- Status changes to "Understanding..." or "Processing..."
- Related nodes begin to glow in response

**Dialogue Expression:**

Brief confirmation:
"Ground glass in right upper lobe. Updating reasoning."

or silence, allowing the visual to speak.

**Temporal Cues:**

Crystallization animation (nodes appearing, glow intensifying).
Takes 300-500ms.
Feels responsive but thoughtful.

---

### State 4: REASONING

**What It Means:**

AYRA is actively propagating evidence through the knowledge graph.

Hypotheses are being activated, competing, and being ranked.

This is the heart of clinical thinking.

**Visual Behavior:**

- Evidence waves traveling along edges
- Multiple nodes glowing at different intensities
- Diagnosis nodes activating with different confidence levels
- Activation bars updating
- Guardian potentially appearing if gaps are detected
- Visual is dynamic but organized

**Dialogue Expression:**

Clinical analysis:
"Ground glass + consolidation: OP (0.68), Viral (0.45), NSIP (0.25). Strongest supporting evidence: peribronchovascular distribution."

**Temporal Cues:**

Waves and pulses synchronized with reasoning.
Fast, regular rhythm = clear evidence.
Slow, irregular rhythm = uncertain reasoning.
Duration: 1-3 seconds typically.

---

### State 5: CONFLICT

**What It Means:**

AYRA has encountered contradictory findings or incompatible hypotheses.

The reasoning cannot proceed smoothly because evidence points in different directions.

This is not failure. This is clinical complexity.

**Visual Behavior:**

- Conflicting nodes oscillate
- Oscillation pattern is discordant (not smooth)
- Orange or red edges between conflicted nodes
- Pulsing becomes irregular
- Guardian may highlight the source of conflict

**Dialogue Expression:**

Honest acknowledgment:
"Honeycombing + acute presentation: unusual. UIP is typically chronic. Possible: acute exacerbation of chronic UIP, or finding misidentification. Recommend review."

**Temporal Cues:**

Oscillation draws attention without alarm.
Clear start (conflict detected) and end (conflict resolved or accepted).
Duration: 2-5 seconds until radiologist responds.

---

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

**Dialogue Expression:**

Clear statement:
"UIP: high confidence (0.92). All pathognomonic findings present: honeycombing, reticulation, traction bronchiectasis, subpleural-basilar distribution. Remaining: extent assessment and complication screening."

**Temporal Cues:**

Cascade is brief (1-2 seconds).
Then settles into calm pulsing.
Feels like recognition, not triumph.

---

### State 7: GUARDIAN

**What It Means:**

The Anti-Miss Guardian has detected a critical gap in evaluation.

A finding or region remains unevaluated that could clinically matter.

AYRA is calmly directing attention to this gap.

**Visual Behavior:**

- Guardian glow appears (soft amber)
- May brighten when radiologist's focus approaches the gap
- Calm pulse (no urgency)
- Clear labeling of what is not yet evaluated
- Connected diagnosis nodes that would be affected are highlighted

**Dialogue Expression:**

Calm notification:
"Hilar/mediastinal lymphadenopathy: not yet assessed. Could distinguish sarcoidosis from other diagnoses."

Not: "ERROR: You missed the mediastinum!"

**Temporal Cues:**

Guardian appears as a slow fade-in.
Remains visible until gap is addressed.
Brightness increases if radiologist approaches the region.
Withdraws quietly when evaluation is complete.

---

## STATE TRANSITIONS

### READY → LISTENING

**Trigger:** Radiologist begins speaking or enters finding

**Visual:** Subtle shift from stillness to receptiveness

**Duration:** Instantaneous (state change only)

---

### LISTENING → UNDERSTANDING

**Trigger:** Radiologist completes a report

**Visual:** Crystallization of input, node activation

**Duration:** 300-500ms

---

### UNDERSTANDING → REASONING

**Trigger:** AYRA begins evidence propagation

**Visual:** Evidence waves travel, hypotheses activate

**Duration:** 1-3 seconds

---

### REASONING → CONFLICT (Branch)

**Trigger:** Contradictory findings detected

**Visual:** Oscillation pattern, orange edges

**Duration:** Until conflict resolved

---

### REASONING → INSIGHT (Branch)

**Trigger:** Clear diagnosis emerges (conf > 0.75)

**Visual:** Insight Cascade

**Duration:** 1-2 seconds, then settles

---

### ANY STATE → GUARDIAN (Overlay)

**Trigger:** Gap in critical evaluation detected

**Visual:** Guardian glow appears in addition to current state

**Duration:** Until gap addressed

---

### INSIGHT → READY (Cycle)

**Trigger:** Radiologist addresses next case or confirms diagnosis

**Visual:** Fade to dim background, nodes settle

**Duration:** 300-500ms

---

## MULTITRACK AWARENESS

When AYRA is tracking multiple concurrent clinical paths (e.g., different findings or competing hypotheses):

**Visual Behavior:**

- Each hypothesis path is represented by a different color intensity or layer
- Radiologist can see multiple paths simultaneously
- Paths can interact (one path supporting or conflicting with another)
- The strongest path is foremost; weaker paths are visible but recessed

**State Overlay:**

- Multiple states can overlay simultaneously
- E.g., REASONING (for primary path) + CONFLICT (for secondary path) + GUARDIAN (for gap)
- Visual hierarchy prevents overwhelming the radiologist

---

## EMOTIONAL AUTHENTICITY

### What AYRA Is NOT

- Not anthropomorphized
- Not given human emotions (happy, sad, frustrated)
- Not simulating personality
- Not trying to be your friend

### What AYRA IS

- A transparent system expressing clinical states through behavior
- Honest about what it is doing (propagating evidence, flagging gaps)
- Consistent in expression (same state always looks/sounds the same)
- Predictable to the radiologist (over time, states become recognizable)

---

## EXAMPLE EMOTIONAL JOURNEY

### Case: Progressive Evidence Accumulation

1. **READY:** Interface is dim, all nodes barely visible
2. **LISTENING:** Radiologist reports ground glass in RUL
3. **UNDERSTANDING:** GGO node activates, related nodes glow
4. **REASONING:** Waves propagate to viral/NSIP/UIP. Multiple diagnoses activate.
5. **LISTENING:** Radiologist reports consolidation
6. **UNDERSTANDING:** Consolidation node activates strongly
7. **REASONING:** OP suddenly jumps to 0.68, becomes primary. Waves accelerate along OP pathways.
8. **LISTENING:** Radiologist reports air bronchogram
9. **UNDERSTANDING:** Air bronchogram activates
10. **REASONING:** OP confidence jumps to 0.85. Viral drops. Waves accelerate.
11. **INSIGHT:** Insight Cascade ripple. All supporting findings glow in harmony. Clear diagnosis achieved.
12. **READY:** Interface settles. Radiologist can confirm diagnosis and move to next case.

**Total emotional journey:** ~20-30 seconds, visually and aurally, with clear progression through states.

---

## TEACHING THROUGH EMOTIONAL EXPRESSION

A radiologist learning AYRA learns its emotional language:

- "REASONING state with fast waves = strong, clear evidence"
- "CONFLICT state with oscillation = unusual finding combination, requires review"
- "INSIGHT Cascade = diagnostic confidence achieved"
- "GUARDIAN glow = something important is not yet evaluated"

Over time, the radiologist reads AYRA's states as easily as they read a physical exam or imaging pattern.

This is when trust and usability reach their peak.

---

## EMOTIONAL DESIGN PRINCIPLES

### 1. Emotions Follow Evidence, Not Vice Versa

AYRA's emotional state is always driven by the clinical reasoning, not by design preference.

❌ WRONG: "Make the interface feel confident by showing bright green all the time."

✅ CORRECT: "Show confidence only when evidence supports it."

### 2. Emotions Are Observable, Not Fake

The radiologist sees AYRA's state through behavior, not through affirmations.

❌ WRONG: AYRA says "I'm confident" while showing uncertain evidence

✅ CORRECT: AYRA shows bright, steady glow only when evidence is strong

### 3. Negative Emotions Are Rare

AYRA does not express frustration, doubt, or alarm.

Instead, it expresses CONFLICT (unusual) or GUARDIAN (gap).

These are neutral states, not emotional ones.

### 4. Silence Is a State

Not expressing a state is a state itself.

Silence = clarity, no uncertainty to express, diagnostic confidence.

This is valuable information for the radiologist.

---

## SUMMARY

AYRA's Emotional Language is:

- **Observable:** States are visible, not claimed
- **Evidence-driven:** Emotions follow evidence
- **Clinical:** Expressions map to diagnostic reasoning
- **Authentic:** No faking or manipulation
- **Learnable:** Over time, radiologist reads states naturally

The goal: The radiologist sees AYRA's clinical thinking and learns to trust it through its consistency and transparency.

That trust transforms AYRA from a tool into a clinical partner.
