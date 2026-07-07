# AYRA Visual Language

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** Visual design system for AYRA's clinical mind

---

## THE LIVING SPHERE

### Core Concept

The Living Sphere is not a static knowledge graph.

It is a pulsing, breathing representation of AYRA's clinical thinking.

At its center: hundreds of nodes (findings, syndromes, diagnoses) connected by weighted edges representing clinical evidence pathways.

The Sphere is alive because:
- It responds to new evidence (nodes glow)
- It propagates reasoning (waves travel)
- It balances competing hypotheses (nodes orbit)
- It resolves conflicts (oscillations settle)
- It shows gaps (Guardian appears)

### Visual Properties

The Sphere is viewed from outside, as if the radiologist is observing the clinical mind's internal activity.

It is not a 3D sphere requiring navigation. It is a 2D representation with layered depth cues.

The Sphere's "surface" is where active reasoning happens. Inactive regions dim into the background.

---

## NODE TYPES AND VISUALIZATION

### Finding Nodes

**Color:** Cyan (#06b6d4)

**Size:** Medium (proportional to clinical importance)

**Glow:** Proportional to activation level

**Examples:**
- Ground glass
- Consolidation
- Honeycombing
- Cavitation
- Air bronchograms

**Behavior:**
- Inactive: Dim cyan, barely visible
- Reported: Bright cyan, clear presence
- Well-supported: Cyan with bright white glow
- Contradicted: Cyan with red tint overlay

---

### Syndrome Nodes

**Color:** Purple (#a855f7)

**Size:** Slightly larger than findings (representing aggregations of findings)

**Glow:** Shows integrated activation of contained findings

**Examples:**
- Inflammatory Syndrome
- Infectious Syndrome
- Fibrotic Syndrome

**Behavior:**
- Inactive: Dim purple, barely visible
- Weakly activated by one finding: Soft purple glow
- Strongly activated by multiple findings: Bright purple glow
- Conflicted findings: Purple with oscillating white edges

---

### Diagnosis Nodes

**Color:** Green (#10b981)

**Size:** Largest (these are the final clinical conclusions)

**Glow:** Reflects diagnostic confidence based on evidence

**Examples:**
- UIP
- Organizing Pneumonia
- Viral Pneumonia
- Sarcoidosis
- Lung Cancer

**Behavior:**
- Inactive: Dim green, barely visible
- Weakly supported (0.0-0.3): Soft glow
- Moderately supported (0.3-0.7): Clear glow with visible pulsing
- Well supported (0.7-0.95): Bright glow, stable
- Highly confident (0.95+): Bright glow, surrounded by gentle ripple

---

## EDGE TYPES AND VISUALIZATION

### Support Edges (Finding → Diagnosis)

**Weight:** 0.0 to 1.0

**Color:** Blue gradient (darker = stronger evidence)
- 0.0-0.3: Light blue, very thin
- 0.3-0.6: Medium blue, medium thickness
- 0.6-0.85: Deep blue, thick
- 0.85-1.0: Bright cyan, very thick

**Behavior:**
- Inactive: Barely visible, thin line
- Activated: Glows with intensity proportional to weight
- Evidence traveling: Wave animation moves along edge

---

### Require Edges (Diagnosis → Finding)

**Weight:** 1.0 (mandatory)

**Color:** Gold (#f59e0b)

**Behavior:**
- Inactive: Thin gold line, dim
- Active: Thick gold line, glowing steadily
- Missing evidence: Gold edge pulses (finding is not reported)
- Present: Gold edge glows steadily

---

### Safety Edges (Finding → Diagnosis as Exclusion)

**Weight:** 1.0 (mandatory, but opposite direction)

**Color:** Red (#ef4444)

**Behavior:**
- Inactive: Not visible
- Active: Red glow around both nodes
- Meaning: This finding rules out this diagnosis
- Visual signal: Clear, cannot be missed

---

### Conflict Edges (Node ↔ Node incompatibility)

**Weight:** 1.0

**Color:** Orange (#f97316)

**Behavior:**
- Inactive: Not visible
- Active: Both nodes oscillate, orange edge pulses discordantly
- Signal: Clinical attention needed
- Not an error: Just unusual combination that requires reasoning

---

## COLOR PHILOSOPHY

### Color Meanings

- **Cyan (#06b6d4):** Observations. What the radiologist sees.
- **Purple (#a855f7):** Intermediate reasoning. Pattern aggregation.
- **Green (#10b981):** Clinical conclusions. Diagnoses.
- **Blue (gradient):** Evidence pathways. Strength of support.
- **Gold (#f59e0b):** Requirements. Mandatory findings.
- **Red (#ef4444):** Safety. Exclusions. Contradictions.
- **Orange (#f97316):** Conflict. Attention needed.
- **White:** Glow and activation. Emphasis.

### Anti-Colors

No warm reds for diagnostic conclusions (red is reserved for safety/exclusion).

No green for uncertain diagnoses (green intensity must match evidence confidence).

No flashing or strobing (too much like alarms).

No color combinations that are hard for color-blind radiologists.

---

## GLOW AND EMPHASIS

### Glow Intensity Mapping

**Glow = Evidence Strength + Activation Level**

Inactive node with weak edge: Dim glow
Active node with strong edge: Bright glow

The brightest nodes are those that are:
1. Activated by reported findings
2. Supported by strong evidence
3. Central to current reasoning

### Glow Animation

Glow is not a strobe. It is a slow pulse (0.5-1.0 second cycles).

The pulse represents the ongoing presence of the hypothesis in the clinical mind.

When confidence is high, the pulse becomes subtle (almost a steady glow).

When uncertainty is high, the pulse is more pronounced (indicating active reasoning).

---

## DEPTH AND LAYERING

### Foreground (Active Reasoning)

Nodes and edges that are currently activated by reported findings.

Bright, clear, prominent.

The radiologist's immediate attention is here.

### Middle Ground (Related Reasoning)

Nodes connected to active nodes but not directly activated.

Dimmer, still visible, showing possible extensions of reasoning.

The radiologist's peripheral attention can explore here.

### Background (Inactive)

Nodes and edges that are not connected to active reasoning.

Faintly visible but clearly inactive.

These are diagnostic possibilities that are not currently plausible.

### Crystallized Knowledge (Periphery)

Previous diagnoses and confirmed findings that are no longer the focus.

Still visible as a reference frame but clearly in the past.

Shows the diagnostic journey without cluttering current reasoning.

---

## HIERARCHY AND FOCUS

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

### Quaternary Visual: Inactive Regions

All other nodes and edges are present but visually deprioritized.

They can be explored if needed but do not distract from main reasoning.

---

## ANTI-CLUTTER RULE

The interface shows only the local active subgraph.

**Definition:** The nodes directly involved in current reasoning and their immediate neighbors.

**Not shown:** Nodes that are 3+ edges away from active reasoning.

**Result:** The interface is clean and focused.

The radiologist is not overwhelmed by the full complexity of the knowledge graph.

**Implementation:**

When a finding is reported:
1. That finding node activates
2. All connected diagnosis nodes become visible
3. All connected syndrome nodes become visible
4. All edges between these nodes are visible
5. Everything else (nodes 3+ edges away) is hidden

As new findings are reported, the active subgraph expands.

---

## LOCAL ACTIVE SUBGRAPH VISUALIZATION

### Example

Radiologist reports: "Consolidation in left lower lobe"

**Active subgraph shows:**
- Finding: Consolidation (bright cyan)
- Syndromes: Inflammatory Syndrome, Infectious Syndrome (purple)
- Diagnoses: OP (0.72), Viral (0.45), Bacterial (0.65), Aspergillosis (0.35)
- All edges connecting these nodes
- Guardian flag (if pleural/mediastinal evaluation is incomplete)

**Hidden:**
- UIP node (not directly connected to consolidation)
- Sarcoidosis node (not directly connected)
- Findings unrelated to consolidation
- Edges to inactive nodes

**Result:** Clean, focused, understandable.

As the radiologist adds findings, the subgraph expands naturally.

---

## SPATIAL ARRANGEMENT

### Radial Arrangement

Finding nodes are arranged around the perimeter of the sphere (incoming information).

Syndrome nodes are in the middle layer (reasoning integration).

Diagnosis nodes are at the center (conclusions).

This arrangement is natural: evidence → synthesis → decision.

### No Fixed Positions

Nodes do not have fixed X,Y coordinates.

Instead, they are attracted and repelled based on:
- Activation levels
- Edge weights
- Active conflicts
- Current reasoning state

This creates organic motion that reflects clinical thinking.

---

## MOTION AND ANIMATION

### Prohibited Animations

❌ Flashing or strobing
❌ Spinning or orbiting without meaning
❌ Random jitter or instability
❌ Decorative transitions with no clinical significance
❌ Sudden changes (always fade or transition visibly)

### Allowed Animations

✅ Evidence waves traveling along edges
✅ Nodes glowing proportionally to activation
✅ Conflict oscillation (subtle, 0.5-1.0 second periods)
✅ Insight Cascade ripple (brief, ~1 second)
✅ Guardian appearance/fade (smooth, not jarring)
✅ Hypothesis competition (relative sizes/positions change smoothly)

---

## VISUAL CONTRAST AND ACCESSIBILITY

### Dark Mode Foundation

All backgrounds are dark (navy, deep blue, or black).

This allows text and clinical information to be light and high-contrast.

Dark backgrounds also reduce eye strain during extended clinical use.

### High Contrast

All text is light (white, light gray, or light cyan).

All clinical nodes are bright and clearly colored.

No color combinations that are hard to distinguish.

### Color Blindness

All important distinctions use shape + color, not color alone.

- Node type indicated by both color AND size
- Edge weight indicated by both color AND thickness
- Activation indicated by both glow AND position/size

### Readability

Fonts are sans-serif and large (16px+) for clinical reporting.

Labels appear on hover to avoid clutter.

Numbers (activation levels) are always clearly visible.

---

## SUMMARY

The Visual Language creates a unified aesthetic where:

1. **Form follows function:** Every visual choice has clinical meaning
2. **Clarity over prettiness:** Beautiful interfaces are less important than understandable ones
3. **Active focus:** The interface shows what matters; hides what doesn't
4. **Motion as meaning:** Every animation represents clinical reasoning
5. **Accessibility first:** Every radiologist, regardless of vision, can use AYRA
6. **The sphere is alive:** Clinical thinking is dynamic and visual

The Living Sphere is not a knowledge graph diagram.

It is a window into AYRA's clinical mind.

The radiologist learns to read this mind like they read a chest X-ray.

Over time, AYRA's visual language becomes second nature.

That is the goal: not a beautiful interface, but an invisible one.
