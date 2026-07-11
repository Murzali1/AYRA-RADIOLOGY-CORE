# Clinical Validation — Parser Error Accumulation System

**Purpose:** Collect real parser errors from clinical protocols without AI interference or auto-correction. Pure error logging for continuous parser improvement.

**Status:** ✅ READY FOR USE

---

## Access

**URL:** `http://localhost:8080/clinical-validation.html`

Requires:
- Backend running on `http://localhost:8000`
- Frontend serving on `http://localhost:8080`

---

## Workflow

### 1. Input CT Protocol

1. Copy real CT scan report text
2. Paste into "CT Protocol Input" textarea
3. Click **Parse Protocol**

**Example:**
```
На серии томограмм пневматизация легких снижена. 
В верхней доле левого легкого определяется участок матового стекла. 
Плевральной жидкости не выявлено.
```

### 2. Review Parser Output

The system displays:

**Positive Findings**
- Finding name
- Locations (if extracted)
- Distributions (if extracted)
- Bindings (relationships)

**Negated Findings**
- Negated findings with ✗ marker

**Clause Debug** (technical)
- Clause-by-clause parsing details
- Extracted entities per clause

### 3. Validate Extraction

**Option A: Correct**
- Mark **✓ Correct (correct extraction)** if parser output is accurate
- System records validation
- Page ready for next protocol

**Option B: Error**
- Mark **✗ Error (incorrect extraction)** if parser missed or misidentified something
- Select error type:
  - **Finding** — Missed finding or false positive finding
  - **Location** — Wrong lobe, hemisphere, or segment
  - **Distribution** — Wrong pattern (basal/subpleural/etc)
  - **Negation** — Missed negation or incorrect negation
  - **Binding** — Wrong relationship between finding and location/distribution
  - **Other** — Miscellaneous error

- Add **Doctor's Comment** explaining the error
- Click **Save Error**

### 4. Error Logging

Each error is saved to `validation.json` with:
- Timestamp (when protocol was parsed)
- CT protocol text
- Full parser output (findings, locations, distributions, negations)
- Error type
- Doctor's comment
- Save timestamp

**File location:** `/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/validation.json`

### 5. Validation History

- **Total Errors** — Cumulative count
- **Error Type Breakdown** — Errors by category (Finding/Location/Distribution/etc)
- Updates automatically after each save

---

## Error Categories

### Finding Errors
- **Missed finding:** Parser didn't detect a clear clinical finding
  - Example: "матовое стекло в верхней доле" but parser missed ground_glass
- **False positive:** Parser detected finding not in text
  - Example: "плевра не уплотнена" but parser marked consolidation as present

### Location Errors
- **Wrong lobe:** Parser extracted wrong lobe (upper vs lower, right vs left)
  - Example: Text says "upper lobe" but parser returned "lower_lobe"
- **Wrong laterality:** Parser got hemisphere wrong
  - Example: Text says "right" but parser returned "left"
- **Missing segment:** Parser didn't extract segment information
  - Example: "S1-S2" mentioned but parser returned generic location

### Distribution Errors
- **Wrong pattern:** Parser assigned wrong distribution characteristic
  - Example: "basal predominance" but parser returned "subpleural_distribution"
- **Missed pattern:** Parser didn't detect distribution mentioned
  - Example: "bilateral process" in text but parser marked unilateral

### Negation Errors
- **Missed negation:** Parser marked finding as present when negated
  - Example: "жидкость не выявлена" but parser showed pleural_effusion as positive
- **Wrong negation:** Parser negated finding that should be positive
  - Example: Text says "консолидация выявлена" but parser marked as negated
- **Partial negation:** Parser applied negation to wrong scope
  - Example: "в левом легком узелки не выявлены" but parser negated both lungs

### Binding Errors
- **Wrong relationship:** Finding bound to wrong location/distribution
  - Example: "GGO in left upper lobe" but parser bound it to right
- **Missing binding:** Parser didn't bind related entities
  - Example: "honeycombing in basal regions" but no basal_predominance binding
- **Extra binding:** Parser created invalid relationship
  - Example: Finding bound to unmentioned location

---

## Data Structure: validation.json

```json
[
  {
    "timestamp": "2026-07-08T14:32:15.123456",
    "protocol": "На серии томограмм...",
    "parserOutput": {
      "findingBindings": [
        {
          "finding": "ground_glass",
          "locations": ["left_upper_lobe"],
          "distributions": [],
          "sourceClause": "..."
        }
      ],
      "negatedBindings": [],
      "clauseDebug": [...]
    },
    "errorType": "finding",
    "doctorComment": "Parser missed consolidation in basal regions",
    "savedAt": "2026-07-08T14:32:20.654321"
  }
]
```

---

## Analysis & Improvement

Periodically review `validation.json` to identify:

1. **High-frequency error patterns** — If same error type appears 5+ times, parser needs fix
2. **False positive clusters** — If specific keywords repeatedly cause false matches
3. **Negation gaps** — If particular negation patterns consistently missed
4. **Location extraction issues** — If specific segment/lobe keywords fail

### Example Analysis

```
Total errors: 47
- Finding errors: 12 (GGO, honeycombing missed)
- Location errors: 8 (segments not parsed)
- Distribution errors: 18 (basal predominance patterns)
- Negation errors: 7 ("не выявлено" variants)
- Binding errors: 2 (rare)

Top priority: Improve basal_predominance detection (18 errors)
Secondary: Add segment parsing (8 errors)
```

---

## API Reference

### POST /validate-parser

Parse CT protocol and return parser output.

**Request:**
```json
{
  "input_text": "CT protocol text here"
}
```

**Response:**
```json
{
  "protocol": "CT protocol text",
  "findingBindings": [
    {
      "finding": "string",
      "locations": ["string"],
      "distributions": ["string"],
      "sourceClause": "string"
    }
  ],
  "negatedBindings": [
    {
      "finding": "string",
      "sourceClause": "string"
    }
  ],
  "clauseDebug": [
    {
      "clause_num": 1,
      "text": "string",
      "findings": [],
      "negated_findings": [],
      "location": {},
      "distribution": [],
      "negated": false
    }
  ]
}
```

### POST /save-validation-error

Save doctor-identified error.

**Request:**
```json
{
  "protocol": "CT text",
  "parserOutput": { ... },
  "errorType": "finding|location|distribution|negation|binding|other",
  "doctorComment": "Error explanation",
  "timestamp": "ISO timestamp"
}
```

**Response:**
```json
{
  "status": "saved",
  "totalErrors": 15,
  "errorFile": "/path/to/validation.json"
}
```

### GET /get-validation-history

Retrieve all logged errors with statistics.

**Response:**
```json
{
  "errors": [ { ... }, { ... } ],
  "totalCount": 15,
  "validationFile": "/path/to/validation.json"
}
```

---

## Important Notes

### No AI Interference
- Parser output is PURE parser extraction
- No language model inference
- No semantic inference
- No diagnostic logic

### No Auto-Correction
- Errors are logged AS IS
- No automatic parser fixes
- Doctor comment is clinical judgment only
- Data collected for human analysis

### Doctor As Validator
- Doctor is the source of truth
- Doctor determines what "correct" means
- Error classification is doctor's choice
- Comment field is for doctor context

### Data Privacy
- All protocols stored locally
- No transmission to external services
- No cloud storage
- File-based accumulation

---

## Example Usage Session

```
STEP 1: Input Protocol
  "На серии томограмм органов грудной клетки. 
   Кровоток в легких сохранен. 
   Матовое стекло в базальных отделах обоих легких.
   Плевральной жидкости не выявлено."

STEP 2: Parse
  ✅ Parser extracts:
    - ground_glass, bilateral_process, basal_predominance
    - negated: pleural_effusion

STEP 3: Validate
  Doctor checks: "Correct, parser output matches clinical findings"
  ✓ Correct (correct extraction)

STEP 4: Next Protocol
  Page ready for new input
  Validation history: +1 correct parsing session


---

STEP 1: Input Protocol (Error Case)
  "Консолидация в нижней доле левого легкого, 
   тракционные бронхоэктазы в S8-10. 
   Данные за UIP."

STEP 2: Parse
  Parser extracts:
    - consolidation, traction_bronchiectasis
    - locations: left_lower_lobe, basal_predominance
    - NO UIP detection (good - parser not inferring)

STEP 3: Validate
  Doctor checks: "Parser missed basal_predominance for consolidation"
  ✗ Error (incorrect extraction)
  
  Error Type: Distribution
  Comment: "Consolidation + traction_bronchiectasis combo in S8-10 should activate basal_predominance, but didn't"
  
  Save Error ✓
  
STEP 4: History Updated
  Validation history: +1 error (distribution category)
```

---

## Troubleshooting

**Issue:** "Parse failed" error
- Check backend is running: `curl http://localhost:8000/health`
- Check frontend can reach backend (CORS)

**Issue:** Parser output empty
- Check protocol text is valid Russian/medical text
- Try simpler test: "матовое стекло в верхней доле"

**Issue:** Errors not saving
- Check file permissions on validation.json
- Check backend logs for errors
- Verify POST request to /save-validation-error succeeds

**Issue:** History not loading
- Refresh page
- Check validation.json exists
- Check JSON format is valid (use `jq` to validate)

---

## Next Steps

After collecting 20+ errors:
1. Analyze validation.json for patterns
2. Identify top 3 error categories
3. Create targeted parser fixes
4. Re-test with new protocols
5. Track improvement in error rates

---

**Status:** ✅ Clinical Validation System READY
**Launch:** `http://localhost:8080/clinical-validation.html`
**Backend:** `http://localhost:8000`
**Data Storage:** `/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/validation.json`
