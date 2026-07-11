#!/usr/bin/env python3
"""
Test API integration of Observation Frame Builder.

Verifies that:
1. closed_frames are created correctly
2. findings are generated from frames
3. findings are isolated by zone (no contamination)
4. API response structure is correct
"""

import requests
import json
import sys
from pathlib import Path

# Test phrase with 3 zones (Clinical Isolation Test)
TEST_PHRASE = (
    "В верхней доле справа определяется участок матового стекла. "
    "В нижних долях обоих лёгких субплеврально определяется ретикуляция с сотовой перестройкой и тракционными бронхоэктазами. "
    "В S6 слева определяется солидный узел размером 12 мм."
)

API_URL = "http://localhost:8000/analyze"


def test_api_response():
    """Test API response structure and findings isolation"""

    print("=" * 100)
    print("TEST: API FINDINGS ISOLATION")
    print("=" * 100)

    print(f"\nTest phrase:\n{TEST_PHRASE}\n")

    print("Sending request to API...")
    try:
        response = requests.post(
            API_URL,
            json={"input_text": TEST_PHRASE},
            timeout=10
        )
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Cannot connect to API at", API_URL)
        print("   Make sure backend is running: python3 backend_server.py")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

    data = response.json()

    print("=" * 100)
    print("RESPONSE STRUCTURE")
    print("=" * 100)

    # Check response structure
    required_keys = ["success", "speech_map", "closed_frames", "findings", "clinical_thought_units"]
    for key in required_keys:
        if key in data:
            print(f"✅ {key}: present")
        else:
            print(f"❌ {key}: MISSING")
            return False

    # Check findings count
    findings = data.get("findings", [])
    closed_frames = data.get("closed_frames", [])
    speech_map = data.get("speech_map", [])

    print(f"\n📊 Counts:")
    print(f"   Speech Map markers: {len(speech_map)}")
    print(f"   Closed Frames: {len(closed_frames)}")
    print(f"   Findings: {len(findings)}")

    if len(findings) != 3:
        print(f"\n❌ ERROR: Expected 3 findings, got {len(findings)}")
        return False
    else:
        print(f"\n✅ Correct number of findings: {len(findings)}")

    print("\n" + "=" * 100)
    print("FINDINGS ISOLATION ANALYSIS")
    print("=" * 100)

    # Check each finding for isolation
    test_passed = True

    # Finding 1: Upper right, ground glass
    print("\nFinding 1 (Upper Right, Ground Glass)")
    print("-" * 100)
    finding1 = findings[0]
    print(f"Display name: {finding1.get('display_name')}")
    print(f"Source text: \"{finding1.get('source_text')}\"")
    locations1 = finding1.get('locations', [])
    findings1 = finding1.get('findings', [])
    print(f"Locations: {locations1}")
    print(f"Findings: {findings1}")

    # Verify isolation
    checks1 = []
    if any('верхн' in loc.lower() for loc in locations1):
        checks1.append("✅ Contains upper lobe")
    else:
        checks1.append("❌ Missing upper lobe")

    if any('справа' in loc.lower() or 'право' in loc.lower() for loc in locations1):
        checks1.append("✅ Contains right side")
    else:
        checks1.append("❌ Missing right side")

    if any('матов' in f.lower() for f in findings1):
        checks1.append("✅ Contains ground glass")
    else:
        checks1.append("❌ Missing ground glass")

    # Check for unexpected findings
    bad_finds = ['ретикул', 'сотов', 'тракцион', 'узел']
    unexpected = [f for f in findings1 for bad in bad_finds if bad in f.lower()]
    if unexpected:
        checks1.append(f"❌ ISOLATION BROKEN: Found {unexpected}")
        test_passed = False
    else:
        checks1.append("✅ No contamination from other zones")

    for check in checks1:
        print(f"  {check}")

    # Finding 2: Lower bilateral subpleural
    print("\nFinding 2 (Lower Bilateral Subpleural, Reticulation + Honeycombing + Traction Bronchiectasis)")
    print("-" * 100)
    finding2 = findings[1]
    print(f"Display name: {finding2.get('display_name')}")
    print(f"Source text: \"{finding2.get('source_text')}\"")
    locations2 = finding2.get('locations', [])
    findings2 = finding2.get('findings', [])
    print(f"Locations: {locations2}")
    print(f"Findings: {findings2}")

    # Verify isolation
    checks2 = []
    if any('нижн' in loc.lower() for loc in locations2):
        checks2.append("✅ Contains lower lobe")
    else:
        checks2.append("❌ Missing lower lobe")

    if any('двусторон' in loc.lower() or 'обоих' in loc.lower() for loc in locations2):
        checks2.append("✅ Contains bilateral")
    else:
        checks2.append("❌ Missing bilateral")

    if any('субплевр' in loc.lower() for loc in locations2):
        checks2.append("✅ Contains subpleural")
    else:
        checks2.append("❌ Missing subpleural")

    expected_findings2 = ['ретикул', 'сотов', 'тракцион']
    for exp in expected_findings2:
        if any(exp in f.lower() for f in findings2):
            checks2.append(f"✅ Contains {exp}")
        else:
            checks2.append(f"❌ Missing {exp}")

    # Check for unexpected findings
    bad_finds = ['матовое', 'участок', 'узел']
    unexpected = [f for f in findings2 for bad in bad_finds if bad in f.lower()]
    if unexpected:
        checks2.append(f"❌ ISOLATION BROKEN: Found {unexpected}")
        test_passed = False
    else:
        checks2.append("✅ No contamination from other zones")

    for check in checks2:
        print(f"  {check}")

    # Finding 3: S6 left, nodule
    print("\nFinding 3 (S6 Left, Solid Nodule 12mm)")
    print("-" * 100)
    finding3 = findings[2]
    print(f"Display name: {finding3.get('display_name')}")
    print(f"Source text: \"{finding3.get('source_text')}\"")
    locations3 = finding3.get('locations', [])
    findings3 = finding3.get('findings', [])
    modifiers3 = finding3.get('modifiers', [])
    print(f"Locations: {locations3}")
    print(f"Findings: {findings3}")
    print(f"Modifiers: {modifiers3}")

    # Verify isolation
    checks3 = []
    if any('S6' in loc for loc in locations3):
        checks3.append("✅ Contains S6")
    else:
        checks3.append("❌ Missing S6")

    if any('слева' in loc.lower() for loc in locations3):
        checks3.append("✅ Contains left side")
    else:
        checks3.append("❌ Missing left side")

    if any('солидн' in f.lower() or 'узел' in f.lower() for f in findings3):
        checks3.append("✅ Contains solid nodule")
    else:
        checks3.append("❌ Missing solid nodule")

    if any('12' in m or 'мм' in m for m in modifiers3):
        checks3.append("✅ Contains size modifier 12 мм")
    else:
        checks3.append("⚠️  Size modifier not in modifiers list")

    # Check for unexpected findings
    bad_finds = ['матовое', 'ретикул', 'сотов', 'тракцион']
    unexpected = [f for f in findings3 for bad in bad_finds if bad in f.lower()]
    if unexpected:
        checks3.append(f"❌ ISOLATION BROKEN: Found {unexpected}")
        test_passed = False
    else:
        checks3.append("✅ No contamination from other zones")

    for check in checks3:
        print(f"  {check}")

    print("\n" + "=" * 100)
    print("PARSER/CORE INTEGRITY CHECK")
    print("=" * 100)

    # Check that clinical_thought_units still work
    clinical_units = data.get("clinical_thought_units", [])
    print(f"\nClinical Thought Units: {len(clinical_units)} units")
    if clinical_units:
        print("✅ Parser still generating clinical_thought_units (no regression)")
    else:
        print("⚠️  No clinical_thought_units (expected if parser not triggered)")

    # Check that coreState exists
    core_state = data.get("coreState", {})
    if core_state:
        print(f"✅ CoreState exists with {len(core_state.get('activeEntityIds', []))} entities")
    else:
        print("⚠️  CoreState missing")

    print("\n" + "=" * 100)
    if test_passed:
        print("✅ API FINDINGS ISOLATION TEST PASSED")
    else:
        print("❌ API FINDINGS ISOLATION TEST FAILED")
    print("=" * 100)

    # Pretty print the findings section of response
    print("\n" + "=" * 100)
    print("API RESPONSE: findings section")
    print("=" * 100)
    print(json.dumps({"findings": findings}, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_api_response()
    sys.exit(0 if success else 1)
