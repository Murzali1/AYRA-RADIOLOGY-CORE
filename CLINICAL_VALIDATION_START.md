# Clinical Validation — Quick Start

## Launch Clinical Validation System

### Prerequisites
- Backend running: `python3 backend_server.py` (port 8000)
- Frontend serving: `python3 -m http.server 8080 --directory frontend` (port 8080)

### Access
**URL:** `http://localhost:8080/clinical-validation.html`

---

## Quick Workflow

### 1. Paste CT Protocol
```
На серии томограмм органов грудной клетки.
В верхней доле левого легкого матовое стекло.
Консолидация в нижней доле справа.
Плевральной жидкости не выявлено.
```

### 2. Click "Parse Protocol"

### 3. Review Parser Output
- Positive findings with locations/distributions
- Negated findings
- Clause-by-clause debug info

### 4. Validate

**If correct:**
- Select ✓ "Correct (correct extraction)"
- Click "Load Another Protocol"

**If error:**
- Select ✗ "Error (incorrect extraction)"
- Choose error type: Finding / Location / Distribution / Negation / Binding / Other
- Add doctor comment
- Click "Save Error"

### 5. Errors Saved to
```
/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/validation.json
```

---

## Example: Spot an Error

**Input:**
```
Матовое стекло в нижних отделах обоих легких.
Тракционные бронхоэктазы в S8-10.
Жидкость не выявлена.
```

**Parser Output:**
- ✓ ground_glass
- ✓ traction_bronchiectasis
- ✓ bilateral_process
- ✓ negated: pleural_effusion
- ✗ MISSING: basal_predominance

**Your Validation:**
- ✗ Error
- Type: **Distribution**
- Comment: "Parser should detect basal_predominance from 'нижних отделах' and 'S8-10' but didn't"
- Save Error ✓

**Result:** Error logged for analysis

---

## View Error History

Scroll down to "Validation History & Statistics"
- Click "Load History"
- See total errors
- See breakdown by error type

---

## Files

| File | Purpose |
|------|---------|
| `frontend/clinical-validation.html` | UI for error validation |
| `backend_server.py` | API endpoints for parsing & saving |
| `validation.json` | Accumulated error log |
| `CLINICAL_VALIDATION_GUIDE.md` | Full documentation |

---

## Endpoints

```bash
# Parse protocol (returns raw parser output)
curl -X POST http://localhost:8000/validate-parser \
  -H "Content-Type: application/json" \
  -d '{"input_text": "матовое стекло в верхней доле"}'

# Get validation history
curl http://localhost:8000/get-validation-history

# Status
curl http://localhost:8000/health
```

---

## Remember

✅ **Goal:** Accumulate real parser errors for improvement
✅ **No AI:** Pure parser output only
✅ **No Correction:** Errors logged as-is
✅ **Doctor is Source of Truth:** Your validation is the ground truth
✅ **Clinical Context:** Comment field explains the error

---

**Ready?** Open `http://localhost:8080/clinical-validation.html`
