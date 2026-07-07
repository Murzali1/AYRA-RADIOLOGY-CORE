# AYRA Motion Language

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** Animation and motion principles for AYRA's clinical mind

---

## CORE PRINCIPLE

Motion is clinical data.

Every animation must convey information, not decoration.

The radiologist learns to read motion like any other clinical signal.

---

## MOTION TYPES AND MEANINGS

### 1. Crystallization (Node Appearance)

**What Happens:**

When a node becomes active, it does not appear instantly.

Instead, it crystallizes: it gradually becomes visible over 200-400ms.

The node grows from a point into full size.
The color saturates from dim to bright.

**Timing:** 200-400ms (fast enough to feel responsive, slow enough to see the motion)

**Clinical Meaning:**

The radiologist's hypothesis emerges gradually as evidence accumulates.

This motion matches the cognitive experience: "I am thinking of OP now..."

**Forbidden:**

❌ Instant appearance of nodes (feels like a surprise, not a thought)
❌ Teleportation (nodes should not jump positions)
❌ Blinking or strobing

---

### 2. Evidence Wave (Edge Activation)

**What Happens:**

When evidence propagates from a finding to connected diagnoses, a wave travels along the edge.

The wave is bright and colored according to the edge type (blue for support, gold for require, red for safety).

The wave moves at a speed proportional to the edge weight:
- Strong edges (0.8+): Fast waves (0.5s travel time)
- Weak edges (0.3-0.5): Slow waves (1.0-1.5s travel time)

**Visual Detail:**

The wave is not a solid line. It is a bright glow that moves along the edge, illuminating it briefly as it passes.

The trail fades behind the wavefront.

Multiple waves can travel simultaneously on different edges, creating a complex pattern of evidence propagation.

**Timing:** Variable, based on edge weight

**Clinical Meaning:**

The radiologist sees how evidence would inform the hypothesis space.

Strong evidence pathways light up brightly and quickly (high information gain).
Weak pathways light up dimly and slowly (low information gain).

The visual pattern shows the radiologist exactly which evidence would most reduce diagnostic uncertainty.

**Forbidden:**

❌ Equal wave speed regardless of evidence strength (misleading)
❌ Waves that stop or disappear before reaching their target (confusing)
❌ Overlapping waves that create visual noise

---

### 3. Activation Pulsing (Steady State)

**What Happens:**

When a node is active but stable (not changing), it pulses gently.

The pulse is a slow brightness variation: 1.0-1.5 second cycles.

The brightness represents the steady presence of the hypothesis in the clinical mind.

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

**Forbidden:**

❌ Strobing (too much like alarms)
❌ Irregular rhythms (should be predictable)
❌ Pulses that are too fast (distract the eye)

---

### 4. Conflict Oscillation

**What Happens:**

When two nodes represent incompatible diagnoses or contradictory findings, they oscillate.

The oscillation is visible but not alarming:
- Nodes shift slightly in position (±5-10 pixels)
- Node color flickers slightly (saturation variation, not hue change)
- Connecting edge pulses irregularly

**Timing:** 0.5-0.8 second cycles

**Visual Pattern:**

The oscillation is discordant, not smooth. It should feel like tension, not harmony.

**Clinical Meaning:**

"There is something unusual here. Pay attention."

The radiologist sees conflict as a visual signal and examines why the conflict exists.

**Forbidden:**

❌ Alarming visual patterns (no red flashing)
❌ Rapid oscillations (too stressful)
❌ Disappearance of conflicting nodes (hide the problem)

---

### 5. Insight Cascade (Brief Moment of Recognition)

**What Happens:**

When multiple pieces of evidence align and diagnosis becomes clear, an Insight Cascade occurs.

This happens automatically when:
- A primary diagnosis reaches high confidence (0.75+)
- All required findings are present
- No major conflicts remain

**Visual Animation:**

A ripple of bright light emanates from the primary diagnosis node, expanding outward to all supporting evidence nodes.

The ripple lasts 1.0-1.5 seconds.
All nodes involved glow brightly as the ripple passes.
The ripple is white or gold, not alarming.

After the cascade, the nodes settle into steady pulsing.

**Timing:** 1.0-1.5 seconds total

**Clinical Meaning:**

This is AYRA celebrating clarity without false triumph.

The radiologist sees the moment of diagnostic recognition visualized.

**Forbidden:**

❌ Multiple cascades for the same diagnosis (should be rare)
❌ Cascade when diagnosis is uncertain (only for high confidence)
❌ Celebration effects (cascades should be calm, not celebratory)
❌ Cascade that includes contradictions (resolve conflicts first)

---

### 6. Guardian Appearance (Attention Direction)

**What Happens:**

When the Anti-Miss Guardian detects a critical gap, it becomes visible.

The Guardian starts as a faint glow in the corner (subtle presence).

As the radiologist's focus approaches the incomplete evaluation, the Guardian brightens.

The Guardian provides a soft pulse: "Check this."

**Timing:**
- Initial appearance: Fade-in over 300-500ms
- Steady state: Slow pulse (1.5-2.0 second cycles)
- Brightening on focus: 200ms transition

**Visual Appearance:**

The Guardian is a soft amber glow (#f59e0b) with gentle rays.

Not a warning light. More like a spotlight directing attention.

**Clinical Meaning:**

"This finding or region has not been fully evaluated. You might want to look here."

The Guardian is calm, respectful, and deferrable.

**Forbidden:**

❌ Alarming visual patterns
❌ Blinking or strobing
❌ Urgent language in accompanying text
❌ Forced attention (if radiologist ignores Guardian, it remains quiet)

---

### 7. Hypothesis Competition (Relative Position and Size)

**What Happens:**

When multiple diagnoses are active with different confidence levels, they appear at different sizes and distances from center.

The most likely diagnosis is largest and most central.

Alternative diagnoses are progressively smaller and farther from center.

As evidence changes, diagnoses move smoothly to new positions:
- If OP confidence increases, OP node moves toward center
- If viral confidence decreases, viral node moves toward periphery

**Timing:** Smooth transitions (300-500ms) as positions change

**Spatial Arrangement:**

Diagnoses are not placed on a radial grid. Instead, they float in a force-field where:
- Strong evidence pushes toward center
- Weak evidence pulls toward periphery
- Competing diagnoses repel each other slightly

**Clinical Meaning:**

The radiologist sees the differential diagnosis as a spatial relationship:
"OP is primary (center, large). Viral is secondary (periphery, smaller)."

As the radiologist adds evidence, the spatial relationship updates, showing how reasoning changes.

**Forbidden:**

❌ Instant position changes
❌ Diagnoses jumping in and out of visibility
❌ Circular orbiting (no unnecessary motion)

---

### 8. Evidence Timeout and Fade

**What Happens:**

When evidence is removed or becomes irrelevant (e.g., radiologist says "Actually, I was wrong about that finding"), the affected nodes fade.

Nodes do not disappear instantly. They fade over 300-500ms.

Supporting edges also fade.

If a diagnosis becomes unsupported, it slowly dims rather than vanishing.

**Timing:** 300-500ms fade

**Meaning:**

The radiologist sees the clinical mind adjusting to new information.

The gradual fade shows that reasoning is updating, not crashing.

**Forbidden:**

❌ Instant disappearance
❌ Errors or error messages
❌ Suggestion that the radiologist made a mistake

---

### 9. Edge Breathing (Sustained Evidence)

**What Happens:**

When evidence is actively propagating along an edge (after a finding is reported but before evidence fully propagates), the edge "breathes."

The edge brightens and dims in sync with evidence propagation.

Bright = evidence traveling
Dim = waiting for propagation

This is distinct from the evidence wave. The breathing continues while the wave is in transit.

**Timing:** 0.5-1.0 second cycles, synchronized with wave motion

**Clinical Meaning:**

"Evidence is still propagating. The reasoning is not yet settled."

**Forbidden:**

❌ Breathing that continues after propagation is complete
❌ Breathing on inactive edges

---

### 10. Silence (Absence of Motion)

**What Happens:**

When reasoning is clear and diagnosis is confident, motion stops.

Nodes glow but do not pulse.
Edges are stable.
No waves.
No oscillation.
No Guardian.

The interface is still but not dead. The glowing nodes show active reasoning that has reached stable conclusion.

**Clinical Meaning:**

"The diagnostic reasoning is complete and confident. There is no uncertainty to animate."

Silence is not failure. It is clarity.

**Forbidden:**

❌ Motion just to keep interface "alive"
❌ Decorative animations during silence
❌ Pressure to keep asking questions

---

## MOTION DESIGN PRINCIPLES

### 1. Smooth Transitions, Not Instant Changes

**Principle:** Every state change is visible. Nothing jumps.

**Implementation:**
- Node appearance/disappearance: 200-400ms
- Position changes: 300-500ms
- Brightness changes: 200-300ms
- Size changes: 300-500ms

**Exception:** Waves travel at variable speeds (fast for strong evidence, slow for weak evidence).

---

### 2. Meaningful Speed

**Principle:** Speed conveys information.

**Implementation:**
- Fast waves = strong evidence
- Slow waves = weak evidence
- Immediate pulsing = high confidence
- Slow pulsing = uncertainty
- No wave at all = edge not activated

---

### 3. Visual Clarity Over Smoothness

**Principle:** An animation that clarifies reasoning is better than a smooth animation that obscures it.

**Implementation:**
- Pulses are visible (not subtle to the point of invisibility)
- Waves travel clearly (not fading into background)
- Conflicts are obvious (not hidden)
- Evidence paths are traceable (not obscured by other motion)

---

### 4. No Continuous Animation

**Principle:** Motion should have start and end points. Not continuous loops.

**Implementation:**
- Pulsing has a clear rhythm (start, peak, end)
- Waves have a clear trajectory (source, path, arrival)
- Cascades have a clear duration (1-2 seconds)
- Guardian appearance has a clear trigger (evaluation gap)

**Exception:** Steady-state pulsing of active diagnoses (represents ongoing presence of hypothesis).

---

### 5. Respect Radiologist Attention

**Principle:** Motion should guide attention, not distract it.

**Implementation:**
- Animations are in the clinical sphere (not in UI chrome)
- Animations do not occur outside the radiologist's immediate focus area
- Multiple simultaneous animations are layered (clear priority)
- Animations do not prevent interaction

---

## TEMPORAL PRINCIPLES

### Fast Events (0-500ms)

Node appearance, disappearance, immediate responses to radiologist input.

Should feel snappy and responsive.

### Medium Events (500ms-2s)

Evidence waves, insight cascades, hypothesis position changes.

Long enough to see the motion clearly.

Short enough to not feel sluggish.

### Slow Events (2s+)

Guardian appearance/disappearance, major reasoning restructuring.

Long enough to feel deliberate and important.

### Simultaneous Events

When multiple events happen at once (e.g., radiologist reports a complex finding), they are coordinated:

1. Immediately: Node activates and reports itself (200-300ms)
2. Then: Edges glow and become visible (300-500ms)
3. Then: Evidence waves begin their journey
4. Meanwhile: Other nodes fade if unsupported
5. Finally: Diagnosis positioning updates if needed

The temporal sequence is choreographed so the radiologist can follow the reasoning.

---

## SUMMARY

Motion in AYRA is not decorative. It is clinical.

The radiologist learns to read motion as readily as they read text.

Over time, AYRA's motion becomes a language: a way of communicating clinical reasoning through animation.

The best motion is invisible: the radiologist sees the clinical thinking, not the animation.

That is the goal of AYRA's Motion Language.
