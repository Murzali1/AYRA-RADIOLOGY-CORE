#!/usr/bin/env python3
"""AYRA Radiology Core — Interactive CLI for Conversation Engine

Simple terminal interface for dialogue-based clinical reasoning.
Text input → Question-answer loop → Diagnostic output.
"""

import sys
from typing import Optional, List, Dict, Any
from ayra.core.conversation_engine import ConversationEngine


def print_banner():
    """Print welcome banner"""
    print("\n" + "="*80)
    print("AYRA RADIOLOGY CORE — Interactive Clinical Diagnostic Engine")
    print("="*80)
    print("Russian free-text clinical description → Guided questioning → Diagnosis")
    print("="*80 + "\n")


def print_section(title: str):
    """Print section header"""
    print(f"\n{'─' * 80}")
    print(f"┃ {title}")
    print(f"{'─' * 80}")


def format_known_facts(facts: Dict[str, Any]) -> str:
    """Format known facts for display"""
    lines = []
    for key, value in facts.items():
        if value is not None:
            lines.append(f"  • {key}: {value}")
    return "\n".join(lines) if lines else "  (no facts recorded)"


def format_question(question: Dict[str, Any]) -> tuple:
    """Format question for display

    Returns:
        (question_text, options_list)
    """
    text = question.get('text', 'Unknown question')
    options = question.get('options', [])
    return text, options


def interactive_workflow():
    """Run interactive diagnostic workflow"""
    print_banner()

    engine = ConversationEngine()

    # Step 1: Get initial description
    print_section("STEP 1: Clinical Description")
    print("Enter radiologist's free-text description (Russian):")
    print("Example: Вижу локальный очаг матового стекла в средней доле правого легкого")
    print()

    description = input("Description: ").strip()
    if not description:
        print("Error: Empty description")
        return

    # Step 2: Start conversation
    print_section("STEP 2: Initial Finding")
    print(f"Processing: {description}\n")

    result = engine.start(description)

    print("Known facts:")
    print(format_known_facts(result['known_facts']))

    # Step 3: Question loop
    question_count = 0
    while True:
        if not result.get('next_question'):
            print_section("Conversation Complete")
            print("✓ No more questions needed\n")
            break

        question_count += 1
        next_q = result['next_question']

        print_section(f"Question {question_count}")
        print(f"\n{next_q['text']}\n")

        # Get user's natural language answer
        user_answer = input("Your answer: ").strip()
        if not user_answer:
            print("Error: Empty answer")
            continue

        print()

        # Record answer using natural language understanding
        result = engine.answer_text(user_answer)

        if 'error' in result:
            print(f"Error: {result['error']}")
            continue

        print("Known facts:")
        print(format_known_facts(result['known_facts']))

    # Step 4: Offer diagnostic trigger
    print_section("STEP 3: Trigger Diagnostics")
    print("Ready to generate diagnosis?")
    response = input("Run diagnosis? (y/n): ").strip().lower()

    if response != 'y':
        print("✓ Cancelled")
        return

    # Step 5: Run diagnostics
    print("\nGenerating diagnosis...")
    diagnostic_result = engine.diagnose()

    if 'error' in diagnostic_result:
        print(f"Error: {diagnostic_result['error']}")
        return

    # Step 6: Display results
    print_section("STEP 4: Diagnostic Results")

    # Known facts
    print("\nKnown Facts:")
    print(format_known_facts(diagnostic_result['known_facts']))

    # Diagnostic payload
    print("\nDiagnostic Payload:")
    payload = diagnostic_result['diagnostic_payload']
    print(f"  • Pattern: {payload.get('pattern')}")
    if payload.get('location_context'):
        ctx = payload['location_context']
        for key, val in ctx.items():
            print(f"  • Location.{key}: {val}")
    if payload.get('characteristics'):
        chars = payload['characteristics']
        for key, val in chars.items():
            print(f"  • Characteristic.{key}: {val}")

    # Diagnosis
    diagnosis = diagnostic_result['diagnosis']

    if diagnosis.get('description'):
        print_section("DESCRIPTION")
        print(f"\n{diagnosis['description']}")

    if diagnosis.get('impression'):
        print_section("IMPRESSION")
        print(f"\n{diagnosis['impression']}")

    if diagnosis.get('differential'):
        print_section("DIFFERENTIAL DIAGNOSIS")
        print()
        for i, diff in enumerate(diagnosis['differential'], 1):
            diag = diff.get('diagnosis', 'Unknown')
            conf = diff.get('confidence', 0)
            print(f"  {i}. {diag} ({conf*100:.1f}%)")

    if diagnosis.get('syndrome_detected'):
        print_section("SYNDROMES DETECTED")
        print()
        syndromes = diagnosis['syndrome_detected']
        if isinstance(syndromes, list):
            for syndrome in syndromes:
                print(f"  • {syndrome}")
        else:
            print(f"  • {syndromes}")

    if diagnosis.get('reasoning'):
        print_section("REASONING")
        print(f"\n{diagnosis['reasoning']}")

    print("\n" + "="*80)
    print("Diagnostic session complete")
    print("="*80 + "\n")


def test_workflow():
    """Run automated test workflow"""
    print_banner()

    print_section("AUTOMATED TEST: Ground Glass Case with Natural Language")

    engine = ConversationEngine()

    # Test case: Ground glass in middle lobe, right side
    test_text = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Description: {test_text}\n")

    # Step 1: Start conversation
    print("STEP 1: start()")
    result1 = engine.start(test_text)

    print(f"  pattern: {result1['known_facts'].get('pattern')}")
    print(f"  side: {result1['known_facts'].get('side')}")
    print(f"  lobe: {result1['known_facts'].get('lobe')}")
    print(f"  extent: {result1['known_facts'].get('extent')}")

    assert result1['known_facts'].get('pattern') == 'ground_glass', "Pattern mismatch"
    assert result1['known_facts'].get('side') == 'right', "Side mismatch"
    assert result1['known_facts'].get('lobe') == 'middle', "Lobe mismatch"
    print("  ✓ Parsing correct")

    # Step 2: Check first question
    print("\nSTEP 2: next_question")
    question = result1.get('next_question')
    assert question is not None, "No question generated"
    print(f"  Question: {question['text']}")
    print("  ✓ Question generated")

    # Step 3: Answer with natural language
    print("\nSTEP 3: answer_text() with natural language")
    natural_answer = "Нет, консолидации не вижу"
    print(f"  Answer: {natural_answer}")

    result2 = engine.answer_text(natural_answer)

    print(f"  known_facts.associated_findings: {result2['known_facts'].get('associated_findings')}")
    print(f"  conversation_status: {result2['conversation_status']}")
    assert result2['known_facts'].get('associated_findings') == ['no_consolidation'], "Should extract no_consolidation"
    assert result2['conversation_status'] == 'complete', "Should be complete"
    assert result2.get('next_question') is None, "Should have no more questions"
    print("  ✓ Natural language answer processed correctly")

    # Step 4: Run diagnostics
    print("\nSTEP 4: diagnose()")
    result3 = engine.diagnose()

    assert result3['diagnosis']['status'] == 'ok', "Diagnosis failed"
    assert result3['diagnostic_payload']['pattern'] == 'ground_glass', "Pattern mismatch"
    assert result3['diagnostic_payload']['location_context']['laterality'] == 'right', "Laterality mismatch"
    assert result3['diagnostic_payload']['location_context']['distribution'] == 'middle', "Distribution mismatch"
    assert result3['diagnostic_payload']['characteristics']['has_consolidation'] == False, "Consolidation mismatch"
    print(f"  Status: {result3['diagnosis']['status']}")
    print(f"  Pattern: {result3['diagnostic_payload']['pattern']}")
    print(f"  Laterality: {result3['diagnostic_payload']['location_context']['laterality']}")
    print(f"  Distribution: {result3['diagnostic_payload']['location_context']['distribution']}")
    print(f"  Consolidation: {result3['diagnostic_payload']['characteristics']['has_consolidation']}")
    print("  ✓ Diagnostic payload correct")

    # Summary
    print("\n" + "="*80)
    print("TEST: ✓ PASS (All assertions passed)")
    print("="*80 + "\n")


def main():
    """Main entry point"""
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        test_workflow()
    else:
        interactive_workflow()


if __name__ == "__main__":
    main()
