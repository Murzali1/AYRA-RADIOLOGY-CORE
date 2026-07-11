#!/usr/bin/env python3
"""
Clinical Isolation Test for Observation Frame Builder

Проверяет что разные зоны НЕ смешиваются в разные Frames.
Никакие характеристики не перетекают между Frames.
Каждая находка остаётся в своём Frame.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.speech_map import create_speech_map
from src.core.observation_frame import build_closed_frames


def check_frame_isolation(frames, frame_num, expected_locations, expected_findings, unexpected_findings):
    """
    Проверяет что Frame содержит ожидаемые находки и НЕ содержит неожиданные.

    Аргументы:
        frames: List Closed Frames
        frame_num: Номер Frame (0-based)
        expected_locations: List ожидаемых LOCATION маркеров
        expected_findings: List ожидаемых FINDING маркеров
        unexpected_findings: List неожиданных FINDING маркеров

    Возвращает:
        (passed: bool, issues: list)
    """
    if frame_num >= len(frames):
        return False, [f"Frame #{frame_num + 1} does not exist (total: {len(frames)})"]

    frame = frames[frame_num]
    markers = frame.get("markers", [])

    issues = []

    # Извлечь маркеры по типам
    locations = [m.get("text", "").lower() for m in markers if m.get("type") == "LOCATION"]
    findings = [m.get("text", "").lower() for m in markers if m.get("type") == "FINDING"]

    # Проверить ожидаемые LOCATION маркеры (по ключевым словам)
    for expected_loc in expected_locations:
        keywords = expected_loc.lower().split()
        found = any(any(kw in loc for kw in keywords) for loc in locations)
        if not found:
            issues.append(f"  ❌ Expected location '{expected_loc}' NOT found")
        else:
            issues.append(f"  ✅ Location '{expected_loc}' found")

    # Проверить ожидаемые FINDING маркеры (по ключевым словам, первые 4 буквы)
    for expected_find in expected_findings:
        # Для составных терминов, проверяем любое слово из фразы по первым буквам
        keywords = expected_find.lower().split()
        found = any(
            any(kw[:4] in find or find.startswith(kw[:4]) for kw in keywords)
            for find in findings
        )
        if not found:
            issues.append(f"  ❌ Expected finding '{expected_find}' NOT found")
        else:
            issues.append(f"  ✅ Finding '{expected_find}' found")

    # Проверить что неожиданные FINDING НЕ присутствуют (по ключевым словам)
    for unexpected_find in unexpected_findings:
        keywords = unexpected_find.lower().split()
        found = any(any(kw in find for kw in keywords) for find in findings)
        if found:
            issues.append(f"  ❌ ISOLATION BROKEN: Unexpected finding '{unexpected_find}' found")
        else:
            issues.append(f"  ✅ Isolation OK: Finding '{unexpected_find}' NOT found (correct)")

    passed = all("✅" in issue for issue in issues)
    return passed, issues


def main():
    """Запуск Clinical Isolation Test"""

    print("=" * 100)
    print("CLINICAL ISOLATION TEST — OBSERVATION FRAME BUILDER")
    print("=" * 100)

    # Тестовая фраза с 3 зонами
    phrase = (
        "В верхней доле справа определяется участок матового стекла. "
        "В нижних долях обоих лёгких субплеврально определяется ретикуляция с сотовой перестройкой и тракционными бронхоэктазами. "
        "В S6 слева определяется солидный узел размером 12 мм."
    )

    print(f"\nTEST PHRASE:\n\"{phrase}\"\n")

    print("=" * 100)
    print("STEP 1: CREATE SPEECH MAP")
    print("=" * 100)

    speech_map = create_speech_map(phrase)

    if not speech_map:
        print("❌ ERROR: Speech Map is empty")
        return False

    print(f"✅ Speech Map created: {len(speech_map)} markers\n")

    # Показать маркеры по типам
    markers_by_type = {}
    for marker in speech_map:
        mtype = marker.get("type")
        if mtype not in markers_by_type:
            markers_by_type[mtype] = []
        markers_by_type[mtype].append(marker.get("text", ""))

    print("Markers by type:")
    for mtype in sorted(markers_by_type.keys()):
        marker_samples = ', '.join(f'"{t}"' for t in markers_by_type[mtype][:3])
        print(f"  {mtype.ljust(12)}: {marker_samples}")

    print("\n" + "=" * 100)
    print("STEP 2: BUILD CLOSED FRAMES")
    print("=" * 100)

    frames = build_closed_frames(speech_map, phrase)

    print(f"\n✅ Closed Frames created: {len(frames)} frames\n")

    # Проверить количество Frames
    if len(frames) != 3:
        print(f"❌ ERROR: Expected 3 frames, got {len(frames)}")
        return False
    else:
        print(f"✅ Correct number of frames: {len(frames)}\n")

    print("=" * 100)
    print("STEP 3: CLINICAL ISOLATION ANALYSIS")
    print("=" * 100)

    test_passed = True

    # FRAME 1: Upper right, ground glass
    print("\n" + "─" * 100)
    print("FRAME 1 (Upper Right, Ground Glass)")
    print("─" * 100)
    print("Expected locations: верхняя доле, справа")
    print("Expected findings: участок матового стекла")
    print("Unexpected findings: ретикуляция, сотовая перестройка, тракционные бронхоэктазы, солидный узел\n")

    passed, issues = check_frame_isolation(
        frames, 0,
        expected_locations=["верхняя доле", "справа"],
        expected_findings=["матовое стекло", "участок матового"],
        unexpected_findings=["ретикуляция", "сотовая", "тракционн", "узел"]
    )

    for issue in issues:
        print(issue)

    if not passed:
        test_passed = False
        print("\n❌ Frame 1 FAILED")
    else:
        print("\n✅ Frame 1 PASSED")

    # FRAME 2: Lower bilateral subpleural, reticulation + honeycombing + traction bronchiectasis
    print("\n" + "─" * 100)
    print("FRAME 2 (Lower Bilateral Subpleural, Reticulation + Honeycombing + Traction Bronchiectasis)")
    print("─" * 100)
    print("Expected locations: нижн, долях, обоих, субплевр")
    print("Expected findings: ретикуляция, сотовая перестройка, тракционные бронхоэктазы")
    print("Unexpected findings: матовое стекло, участок матового, солидный узел\n")

    passed, issues = check_frame_isolation(
        frames, 1,
        expected_locations=["нижн", "долях", "обоих", "субплевр"],
        expected_findings=["ретикуляция", "сотовая", "тракционн"],
        unexpected_findings=["матовое стекло", "участок матового", "узел"]
    )

    for issue in issues:
        print(issue)

    if not passed:
        test_passed = False
        print("\n❌ Frame 2 FAILED")
    else:
        print("\n✅ Frame 2 PASSED")

    # FRAME 3: S6 left, solid nodule + size modifier
    print("\n" + "─" * 100)
    print("FRAME 3 (S6 Left, Solid Nodule 12mm)")
    print("─" * 100)
    print("Expected locations: S6, слева")
    print("Expected findings: солидный узел")
    print("Expected modifiers: 12 мм")
    print("Unexpected findings: матовое стекло, ретикуляция, сотовая перестройка, тракционные\n")

    passed, issues = check_frame_isolation(
        frames, 2,
        expected_locations=["S6", "слева"],
        expected_findings=["солидный", "узел"],
        unexpected_findings=["матовое стекло", "ретикуляция", "сотовая", "тракционн"]
    )

    for issue in issues:
        print(issue)

    # Проверить размер
    modifiers = [m.get("text", "").lower() for m in frames[2].get("markers", []) if m.get("type") == "MODIFIER"]
    if any("12 мм" in mod for mod in modifiers):
        print("  ✅ Size modifier '12 мм' found")
    else:
        print("  ⚠️  Size modifier '12 мм' not found in MODIFIER markers")

    if not passed:
        test_passed = False
        print("\n❌ Frame 3 FAILED")
    else:
        print("\n✅ Frame 3 PASSED")

    # Детальный вывод каждого Frame
    print("\n" + "=" * 100)
    print("STEP 4: FRAME CONTENTS DETAIL")
    print("=" * 100)

    for i, frame in enumerate(frames):
        print(f"\nFrame #{i + 1}:")
        print(f"  ID: {frame.get('id')}")
        print(f"  State: {frame.get('state')}")
        print(f"  Marker count: {frame.get('metadata', {}).get('marker_count')}")
        print(f"  Ready reason: {frame.get('metadata', {}).get('ready_reason')}")
        print(f"  Source text: \"{frame.get('source_text')}\"")
        print(f"  Markers:")

        for marker in frame.get("markers", []):
            mtype = marker.get("type", "UNKNOWN")
            text = marker.get("text", "")
            print(f"    • {mtype.ljust(12)} \"{text}\"")

    # Финальный результат
    print("\n" + "=" * 100)
    if test_passed:
        print("✅ CLINICAL ISOLATION TEST PASSED")
        print("=" * 100)
        print("\nCONCLUSION:")
        print("  • All 3 frames created successfully")
        print("  • Each frame contains correct findings for its zone")
        print("  • No finding contamination between zones")
        print("  • Isolation verified: Each zone is independent")
        print("\n✅ Observation Frame Builder works correctly")
        return True
    else:
        print("❌ CLINICAL ISOLATION TEST FAILED")
        print("=" * 100)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
