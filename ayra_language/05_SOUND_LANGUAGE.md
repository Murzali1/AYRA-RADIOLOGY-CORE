# AYRA Sound Language

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Foundation Document  
**Purpose:** Sound design principles for AYRA

---

## CORE PRINCIPLE

Silence is the default. Sound is the exception.

Sound should be optional and customizable.

When sound is used, it must be clinical in nature and non-alarming.

---

## SOUND DESIGN PHILOSOPHY

### Why Sound Matters

The radiologist works in a quiet environment (typically).

Sound can support or disrupt this environment.

Good sound design:
- Reinforces clinical meaning
- Supports focus
- Provides confirmation without distraction
- Fades into background naturally

Bad sound design:
- Alarming (sirens, harsh beeps)
- Distracting (loud or sudden)
- Decorative (background music)
- Mandatory (cannot be disabled)

---

## SOUND PRINCIPLES

### 1. Minimal Sound

**Principle:** Use sound only when it adds clinical value.

**Allowed Sounds:**
- Soft confirmation (finding reported, diagnosis updated)
- Gentle attention direction (Guardian appearance)
- Rhythm of clinical thinking (pulse tone)
- Explicit radiologist request (asking for microphone feedback)

**Forbidden Sounds:**
- Decorative background music
- Notifications for UI events (button clicks, window changes)
- Alarms or urgent tones
- Continuous sounds
- Looping audio

---

### 2. No Alarm-Like Sounds

**Principle:** AYRA never sounds like a medical alert system.

AYRA is a clinical partner, not an alarm.

**Forbidden:**
❌ High-pitched beeps
❌ Repetitive alerts
❌ Urgent tones
❌ Harsh transitions
❌ Loud volumes

**Allowed:**
✅ Soft tones
✅ Low frequencies
✅ Natural decay
✅ Gentle volume (adjustable)
✅ Brief duration

---

### 3. Soft Confirmation

**When Used:**

After a radiologist action (reporting a finding, confirming diagnosis), AYRA provides soft acoustic feedback.

**Sound Character:**

A brief, soft tone (300-500ms duration).
Low to mid frequency (200-400 Hz).
Warm quality (not clinical/electronic).
Gentle attack and decay (not sudden).

**Example:** A soft "ding" like a bell, not a beep like an alert.

**Customization:**

- Radiologist can disable confirmation sounds
- Volume adjustable (default: low)
- Tone adjustable (default: warm bell)
- Optional toggle in settings

---

### 4. Subtle Reasoning Pulse

**When Used:**

When evidence waves are propagating through the graph (active reasoning), AYRA emits a gentle pulse tone.

**Sound Character:**

Very soft tones (barely audible) that pulse in sync with evidence wave motion.
Low frequency (100-150 Hz), like a heartbeat.
Volume very low by default (can be increased by radiologist).
Rhythm synchronized with wave speed (fast waves = faster pulses, slow waves = slower pulses).

**Clinical Meaning:**

The pulse represents the clinical mind thinking.

The rhythm shows the speed of evidence propagation.

A fast, regular pulse = strong evidence moving through reasoning.
A slow, irregular pulse = weak evidence being considered.

**Customization:**

- Disabled by default (must be explicitly enabled)
- Volume very low (but adjustable)
- Rhythm option (can change from heartbeat to other rhythms)
- Option to link to visual pulsing only (visual without sound)

---

### 5. Guardian Attention Tone

**When Used:**

When the Guardian flags a critical evaluation gap, a brief, soft tone alerts the radiologist.

**Sound Character:**

A gentle ascending tone (not sudden).
Low to mid frequency (250-350 Hz).
Very brief (200-300ms).
Gentle, not jarring.

**Clinical Meaning:**

"Please check this region/finding."

Not alarming, but noticeable.

**Distinction from Confirmation:**

- Confirmation tone is steady
- Guardian tone is ascending

This distinction helps the radiologist immediately recognize the tone's meaning.

**Customization:**

- Disabled by default
- Optional in settings
- Volume adjustable
- Can be replaced with visual-only alert (Guardian glow, no sound)

---

### 6. Clinical Insight Recognition

**When Used:**

When Insight Cascade occurs (diagnosis becomes clear), AYRA provides optional acoustic celebration.

**Sound Character:**

A brief, pleasant ascending tone (800-1200ms).
Mid to high frequency (400-600 Hz).
Warm, not harsh.
Multiple notes (not a single tone).

**Clinical Meaning:**

A moment of diagnostic clarity recognized.

**Customization:**

- Disabled by default
- Very short duration (should not disrupt workflow)
- Adjustable tone pattern
- Can be replaced with silence (Insight Cascade visual only)

---

### 7. Radiologist Microphone Feedback

**When Used:**

If AYRA includes voice input, the radiologist needs audio feedback that the microphone is active.

**Sound Character:**

Brief, soft tone indicating recording start.
Another brief tone indicating recording stop.
Mid frequency (300-400 Hz).
Clear but not startling.

**Example:** "Ready to listen" tone + "Heard you" tone

**Customization:**

- Always available when voice input is active
- Volume matched to expected use (quiet clinical environment)
- Clear, unambiguous tones

---

## EXCLUDED SOUNDS

### ❌ Background Music

AYRA does not play background music. Clinical reasoning needs silence.

### ❌ Notification Sounds for UI Events

No sounds for:
- Button clicks
- Window opening/closing
- Menu selection
- Settings changes

These are UI events, not clinical events.

### ❌ Continuous Sounds

No looping tones, sustained notes, or continuous feedback.

AYRA sound is event-triggered, not continuous.

### ❌ Ambient Soundscapes

No ocean waves, forest sounds, or other ambient audio.

AYRA is clinical, not ambient.

### ❌ Voice Output (Default)

AYRA does not speak by default.

Text is clear. Voice would be redundant and potentially distracting.

(Optional voice output might be added in future phases with explicit radiologist request.)

---

## SOUND CUSTOMIZATION

All radiologists should be able to customize or disable sound.

### Default Settings

- Confirmation sounds: Off
- Reasoning pulse: Off
- Guardian alerts: Visual only (no sound)
- Insight tones: Off
- Microphone feedback: On (if voice input enabled)

### Available Settings

Each sound type has:
- Enable/disable toggle
- Volume slider
- Tone/style selector (where applicable)
- Test button (hear sample)

### Radiologist Profiles

Different radiologists may prefer different settings:
- Quiet clinic: Most sounds disabled
- Teaching mode: All sounds enabled
- Private office: Confirmation sounds only
- Preference: Allow saving custom profiles

---

## TECHNICAL IMPLEMENTATION

### Audio Format

- Web Audio API for real-time synthesis
- Simple tone generation (not audio files)
- Low CPU impact
- Works on all platforms

### Accessibility

- All audio feedback has visual equivalent
- No information conveyed exclusively through sound
- Volume levels appropriate for clinical environments
- Works with hearing aids and assistive devices

### Customization

- Settings persist across sessions
- Reset to defaults available
- No DRM or licensing issues (generated tones, not licensed audio)

---

## SOUND IN CONTEXT

### The Quiet Clinic

Most clinical environments are quiet. AYRA respects this.

Sound is minimal and low-volume by default.

If the radiologist wants confirmation, they enable it.

Otherwise, the visual interface carries all information.

### The Teaching Environment

In a teaching setting, sound might be enabled:
- Confirmation tones help students learn
- Guardian tones draw attention to missed findings
- Insight tones celebrate diagnostic clarity

Teachers can customize these settings for pedagogical purposes.

### The Research Setting

In research/validation, sound is typically disabled.

All feedback is visual and logged for analysis.

---

## SUMMARY

AYRA's Sound Language is:

- **Minimal:** Sound is exception, not rule
- **Optional:** All sound can be disabled
- **Non-alarming:** Never mimics medical alerts
- **Clinical:** Every sound has clinical meaning
- **Customizable:** Radiologist controls all settings
- **Accessible:** Works with hearing aids and assistive devices
- **Respectful:** Does not interrupt clinical thinking

Sound should enhance the clinical experience, not distract from it.

The best sound design is invisible: the radiologist forgets it is there and focuses on the clinical task.

That is the goal of AYRA's Sound Language.
