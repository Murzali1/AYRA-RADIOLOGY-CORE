#!/usr/bin/env python3
"""
Speech Map Test — Linguistic markup demonstration
Shows speech map WITHOUT clinical decisions
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.speech_map import create_speech_map


def main():
    """Демонстрирует Speech Map"""

    phrase = (
        "В нижних долях обоих лёгких субплеврально определяется ретикуляция с сотовой перестройкой. "
        "И еще в верхней доле справа участок матового стекла."
    )

    print("=" * 100)
    print("SPEECH MAP — LINGUISTIC MARKUP LAYER")
    print("=" * 100)

    print(f"\nINPUT PHRASE:\n\"{phrase}\"\n")

    # Create speech map
    speech_map = create_speech_map(phrase)

    if not speech_map:
        print("❌ ERROR: Speech map is empty")
        return False

    print("=" * 100)
    print("MARKERS")
    print("=" * 100)
    print()

    # Display markers
    current_pos = 0
    for marker in speech_map:
        gap = marker['position'] - current_pos
        if gap > 0:
            print(f"[gap: {gap}]")

        type_str = marker['type'].ljust(12)
        text_str = f"\"{marker['text']}\"".ljust(40)
        pos_str = f"@ {marker['position']}".ljust(10)

        print(f"{type_str} {text_str} {pos_str}")

        current_pos = marker['position'] + len(marker['text'])

    print("\n" + "=" * 100)
    print("STATISTICS")
    print("=" * 100)

    # Group by type
    markers_by_type = {}
    for marker in speech_map:
        marker_type = marker['type']
        if marker_type not in markers_by_type:
            markers_by_type[marker_type] = []
        markers_by_type[marker_type].append(marker['text'])

    print(f"\nTotal markers: {len(speech_map)}")
    print(f"Marker types: {len(markers_by_type)}\n")

    for marker_type in sorted(markers_by_type.keys()):
        count = len(markers_by_type[marker_type])
        examples = ', '.join(f'"{t}"' for t in markers_by_type[marker_type][:2])
        print(f"{marker_type.ljust(12)}: {count:3d}  ({examples})")

    print("\n" + "=" * 100)
    print("WHAT SPEECH MAP DOES")
    print("=" * 100)
    print("""
✓ Marks LOCATION:     where doctor is looking
✓ Marks ACTION:       what doctor does (определяет, видит)
✓ Marks FINDING:      what is found (without priority)
✓ Marks MODIFIER:     how it looks
✓ Marks CONNECTOR:    linking words (NOT deciding connections)
✓ Marks NEGATION:     absence
✓ Marks SEPARATOR:    transition words (NOT deciding blocks)
✓ Marks END:          sentence boundaries
✓ Marks UNKNOWN:      unclassified fragments
    """)

    print("=" * 100)
    print("WHAT SPEECH MAP DOES NOT DO")
    print("=" * 100)
    print("""
✗ Does NOT divide findings into primary/secondary
✗ Does NOT group findings by connection
✗ Does NOT create field blocks
✗ Does NOT make clinical decisions
✗ Does NOT analyze medical meaning
✗ Does NOT assume SEPARATOR means new block
✗ Does NOT assume CONNECTOR means linked findings
✗ Does NOT infer diagnostic direction
    """)

    print("=" * 100)
    print("JSON OUTPUT")
    print("=" * 100)
    print(json.dumps({
        "input": phrase,
        "speech_map": speech_map,
        "statistics": {
            "total_markers": len(speech_map),
            "marker_types": len(markers_by_type)
        }
    }, indent=2, ensure_ascii=False))

    print("\n" + "=" * 100)
    print("✅ SPEECH MAP TEST COMPLETE")
    print("=" * 100)

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
