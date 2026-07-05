#!/usr/bin/env python3
"""Ayra Radiology Core — Text-based CLI

Interactive diagnostic workflow without UI or browser.
"""

import json
import sys
from typing import Dict, Any, List
from ayra.core.ayra_core import diagnose


def print_banner():
    print("\n" + "="*70)
    print("AYRA RADIOLOGY CORE — Clinical Diagnostic Engine")
    print("="*70)
    print("Independent diagnostic logic extracted from OGK CT Navigator")
    print("="*70 + "\n")


def print_section(title: str):
    print(f"\n[{title}]")
    print("-" * 70)


def interactive_workflow():
    """Run interactive diagnostic workflow"""

    print_banner()

    # Step 1: Pattern selection
    print_section("STEP 1: Select Pattern")
    print("Available patterns:")
    patterns = [
        "reticulation",
        "honeycombing",
        "ground_glass",
        "consolidation",
        "air_trapping",
        "cavity",
        "pleural_effusion",
        "traction_bronchiectasis"
    ]
    for i, p in enumerate(patterns, 1):
        print(f"  {i}. {p}")

    pattern_choice = input("\nSelect pattern (1-8 or name): ").strip()

    if pattern_choice.isdigit():
        pattern = patterns[int(pattern_choice) - 1]
    else:
        pattern = pattern_choice

    print(f"✓ Selected: {pattern}")

    # Step 2: Location context
    print_section("STEP 2: Define Location Context")

    location_context = {}

    # Laterality
    print("Laterality options: bilateral, unilateral, left, right")
    location_context["laterality"] = input("Laterality: ").strip() or "bilateral"

    # Distribution
    print("Distribution options: lower, upper, upper_mid, diffuse")
    location_context["distribution"] = input("Distribution: ").strip() or "lower"

    # Extent
    print("Extent options: focal, multifocal, extensive")
    location_context["extent"] = input("Extent: ").strip() or "extensive"

    # Axial distribution
    print("Axial distribution options: subpleural, centrilobular, peribronchovascular, diffuse")
    location_context["axial_distribution"] = input("Axial distribution: ").strip() or "subpleural"

    print(f"✓ Location context: {location_context}")

    # Step 3: Characteristics
    print_section("STEP 3: Characteristics (Optional)")
    print("Enter characteristics as key=value (or press Enter to skip):")

    characteristics = {}
    while True:
        char_input = input("Characteristic (or 'done'): ").strip()
        if char_input.lower() == "done" or not char_input:
            break

        if "=" in char_input:
            key, value = char_input.split("=", 1)
            characteristics[key.strip()] = value.strip()
        else:
            print("Format: key=value")

    print(f"✓ Characteristics: {characteristics}")

    # Step 4: Run diagnostic engine
    print_section("DIAGNOSTIC ENGINE EXECUTING")

    response = diagnose(
        pattern=pattern,
        location_context=location_context,
        characteristics=characteristics
    )

    # Display results
    print_section("SYNDROME DETECTION")
    if response.syndrome_detected:
        for i, syndrome in enumerate(response.syndrome_detected, 1):
            print(f"  {i}. {syndrome}")
    else:
        print("  (No syndromes detected)")

    print_section("DIFFERENTIAL DIAGNOSIS")
    if response.differential:
        for i, diag in enumerate(response.differential, 1):
            diagnosis = diag.get("diagnosis", "unknown")
            confidence = diag.get("confidence", 0)
            print(f"  {i}. {diagnosis}: {confidence*100:.1f}%")
    else:
        print("  (No differential generated)")

    print_section("DESCRIPTION")
    if response.description:
        print(response.description)
    else:
        print("  (No description)")

    print_section("IMPRESSION")
    if response.impression:
        print(response.impression)
    else:
        print("  (No impression)")

    print_section("REASONING")
    if response.reasoning:
        print(response.reasoning)
    else:
        print("  (No reasoning)")

    print_section("NEXT QUESTION")
    if response.next_question:
        q = response.next_question
        print(f"Question: {q.get('question_ru', q.get('question', 'N/A'))}")
        if "allowed_answers" in q:
            print(f"Options: {q['allowed_answers']}")
    else:
        print("  (Workflow complete)")

    print("\n" + "="*70)
    print("Diagnostic session complete")
    print("="*70 + "\n")


def test_workflow():
    """Run automated test case"""

    print_banner()
    print_section("AUTOMATED TEST: Bilateral Reticulation")

    response = diagnose(
        pattern="reticulation",
        location_context={
            "laterality": "bilateral",
            "distribution": "lower",
            "extent": "extensive",
            "axial_distribution": "subpleural"
        },
        characteristics={
            "reticulation_distribution": "lower",
            "reticulation_symmetry": "bilateral_symmetric",
            "reticulation_severity": "moderate"
        }
    )

    print(f"\n✓ Status: {response.status}")
    print(f"✓ Syndromes: {response.syndrome_detected}")
    print(f"✓ Differentials: {len(response.differential)} diagnoses ranked")
    print(f"✓ Description: {len(response.description or '')} characters")
    print(f"✓ Impression: {len(response.impression or '')} characters")
    print(f"✓ Next question: {'Yes' if response.next_question else 'No'}")

    if response.differential:
        top_diag = response.differential[0]
        print(f"\n✓ Top diagnosis: {top_diag.get('diagnosis')} ({top_diag.get('confidence')*100:.1f}%)")

    print("\n" + "="*70)
    print("Test completed successfully")
    print("="*70 + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_workflow()
    else:
        interactive_workflow()
