# Ayra Radiology Core

**Pure clinical diagnostic engine for lung CT analysis.**

Independent extraction of clinical logic from OGK CT Expert Navigator.

## What is Ayra Core?

Ayra Radiology Core is a standalone diagnostic engine that:

- ✅ Analyzes lung CT findings
- ✅ Detects radiological syndromes (UIP, NSIP, HP, OP, etc.)
- ✅ Ranks differential diagnoses with confidence scores
- ✅ Generates clinical reports in Russian
- ✅ Works without UI, browser, or HTTP layer

## What Ayra Core does NOT include

- ❌ Web UI / Frontend
- ❌ SVG diagrams or graphics
- ❌ Browser automation (Playwright)
- ❌ HTTP API layer (use pure Python instead)
- ❌ Database or persistence

## Quick Start

### Installation

```bash
cd AYRA-RADIOLOGY-CORE
pip install -r requirements.txt
```

### Interactive CLI

```bash
python cli.py
```

This starts an interactive diagnostic workflow:

```
1. Select pattern (reticulation, honeycombing, ground_glass, etc.)
2. Define location context (laterality, distribution, extent)
3. Enter characteristics from radiological findings
4. View syndromes, differential diagnosis, and report
```

### Automated Test

```bash
python cli.py test
```

Runs a test case (bilateral reticulation in lower lobes).

### Python API

```python
from ayra.core.ayra_core import diagnose

response = diagnose(
    pattern="reticulation",
    location_context={
        "laterality": "bilateral",
        "distribution": "lower",
        "extent": "extensive"
    },
    characteristics={
        "reticulation_distribution": "lower",
        "reticulation_symmetry": "bilateral_symmetric"
    }
)

print(response.impression)
# Output: КТ-картина наиболее соответствует типичному UIP-паттерну...

print(response.differential)
# Output: [
#   {"diagnosis": "probable_uip", "confidence": 0.92},
#   {"diagnosis": "fibrotic_nsip", "confidence": 0.65}
# ]
```

## Architecture

### Core Modules

| Module | Purpose |
|--------|---------|
| `question_engine.py` | Question selection for diagnostic workflow |
| `syndrome_engine.py` | Syndrome detection (UIP, NSIP, HP, OP, etc.) |
| `differential_engine.py` | Differential diagnosis ranking |
| `report_engine.py` | Clinical report generation |
| `workflow_engine.py` | Integration orchestration |

### Data

| Directory | Contents |
|-----------|----------|
| `data/patterns/` | 30 pattern definitions (JSON) |
| `data/rules/` | 9 syndrome/diagnosis rules (JSON) |

### Example Pattern

```json
{
  "pattern_id": "reticulation",
  "display_name": "Ретикулярные изменения",
  "characteristic_questions": [
    { "id": "reticulation_localization", "priority": 1 },
    { "id": "reticulation_distribution", "priority": 2 },
    { "id": "reticulation_severity", "priority": 3 }
  ]
}
```

### Example Rule

```json
{
  "syndrome_id": "uip",
  "mandatory_findings": [
    "honeycombing",
    "traction_bronchiectasis",
    "architectural_distortion",
    "basal_predominance",
    "subpleural_distribution"
  ]
}
```

## Workflow

### Input

```json
{
  "pattern": "reticulation",
  "location_context": {
    "laterality": "bilateral",
    "distribution": "lower",
    "extent": "extensive",
    "axial_distribution": "subpleural"
  },
  "characteristics": {
    "reticulation_distribution": "lower",
    "reticulation_symmetry": "bilateral_symmetric"
  }
}
```

### Processing

1. Convert location context to clinical evidence
2. Detect radiological syndromes
3. Rank differential diagnoses
4. Generate clinical report
5. Select next question (if needed)

### Output

```json
{
  "description": "В обоих лёгких преимущественно в нижних долях...",
  "impression": "КТ-картина наиболее соответствует типичному UIP-паттерну...",
  "differential": [
    { "diagnosis": "probable_uip", "confidence": 0.92 },
    { "diagnosis": "fibrotic_nsip", "confidence": 0.65 }
  ],
  "reasoning": "Сотовая перестройка лёгочной ткани в сочетании...",
  "syndrome_detected": ["uip"]
}
```

## Supported Patterns

- Reticulation (ретикулярные изменения)
- Honeycombing (сотовая перестройка)
- Ground Glass (матовое стекло)
- Consolidation (консолидация)
- Traction Bronchiectasis (тракционные бронхоэктазы)
- Air Trapping (воздушная ловушка)
- Pleural Effusion (плевральный выпот)
- Cavity (полость)
- [26 additional patterns]

## Supported Diagnoses

- UIP (типичный UIP-паттерн)
- NSIP (неспецифическая интерстициальная пневмония)
- HP (гиперсенситивный пневмонит)
- OP (организующаяся пневмония)
- Infection (инфекция)
- Sarcoidosis (саркоидоз)
- TB (туберкулёз)
- Lymphoma (лимфома)
- Lung Cancer (рак лёгкого)
- Metastases (метастазы)
- [8 additional diagnoses]

## Dependencies

- Python 3.8+
- pydantic
- [See requirements.txt]

## File Structure

```
AYRA-RADIOLOGY-CORE/
├── ayra/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── ayra_core.py              ← Main API entry point
│   │   ├── question_engine.py
│   │   ├── syndrome_engine.py
│   │   ├── differential_engine.py
│   │   ├── report_engine.py
│   │   ├── workflow_engine.py
│   │   └── [26 supporting modules]
│   └── data/
│       ├── patterns/                  ← 30 pattern definitions
│       └── rules/                     ← 9 syndrome/diagnosis rules
├── cli.py                             ← Interactive workflow CLI
├── README.md                          ← This file
└── requirements.txt                   ← Python dependencies
```

## Integration

### In Your Application

```python
from ayra import diagnose

# Single function call
response = diagnose(
    pattern="reticulation",
    location_context={...},
    characteristics={...}
)

# Use response fields
print(response.impression)
print(response.differential)
print(response.reasoning)
```

### Via Command Line

```bash
python cli.py          # Interactive workflow
python cli.py test     # Run test case
```

### As Library

```python
import json
from ayra.core.ayra_core import DiagnosticRequest, diagnose

# Use Pydantic models for type safety
request = DiagnosticRequest(
    pattern="honeycombing",
    location_context={"laterality": "bilateral"},
    characteristics={}
)

response = diagnose(
    pattern=request.pattern,
    location_context=request.location_context,
    characteristics=request.characteristics
)

print(json.dumps({
    "impression": response.impression,
    "differential": response.differential
}, ensure_ascii=False, indent=2))
```

## Clinical Safety

Ayra Core includes safety gates:

- ✅ Mandatory findings validation
- ✅ Diagnostic contraindication checks
- ✅ Report text validation (no forbidden phrases)
- ✅ Hallucination detection (findings not in evidence)
- ✅ Clinical utility verification

All clinical logic extracted from peer-reviewed OGK CT Navigator.

## License

Internal use only (Radiology Team).

## Status

**Version:** 0.1.0  
**Stage:** Clinical Core MVP  
**Date:** 2026-07-05  
**Source:** OGK CT Expert Navigator commit 98b86ec

## Next Steps

- [ ] Add unit tests for clinical logic
- [ ] Create diagnostic accuracy validation suite
- [ ] Document clinical decision trees
- [ ] Add performance benchmarks
- [ ] Create Docker container
- [ ] Add REST API wrapper (optional, for web integration)

---

**Ayra Radiology Core — Pure Diagnostic Logic**
