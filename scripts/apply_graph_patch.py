#!/usr/bin/env python3
"""PHASE 17: Manual Graph Patch Application Script

Safe script to apply validated patches to clinical knowledge graph.

Usage:
    python scripts/apply_graph_patch.py <patch_file>

Where patch_file is:
- JSONL with one patch per line, OR
- JSON with single patch object

Workflow:
1. Load patch(es)
2. Validate each patch
3. Create backup of clinical_knowledge_graph.json
4. Apply patches to graph
5. Validate resulting graph is valid JSON
6. Report results

Never applies invalid patches.
Always creates backup before modification.
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Add parent to path to import ayra modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.graph_patch_generator import GraphPatch, PatchAction, PatchStatus
from ayra.core.graph_patch_validator import GraphPatchValidator, ValidationResult


GRAPH_PATH = Path(__file__).parent.parent / "knowledge" / "graph" / "clinical_knowledge_graph.json"
BACKUP_DIR = GRAPH_PATH.parent / "backups"


def load_patches(patch_file: str) -> List[GraphPatch]:
    """Load patches from file.

    Supports:
    - JSONL (one patch per line)
    - JSON (single patch or array of patches)

    Args:
        patch_file: Path to patch file

    Returns:
        List of loaded GraphPatch objects
    """
    path = Path(patch_file)

    if not path.exists():
        print(f"❌ Patch file not found: {patch_file}")
        sys.exit(1)

    patches = []

    try:
        with open(path) as f:
            content = f.read().strip()

            # Try JSONL format first
            if "\n" in content:
                for line in content.split("\n"):
                    if line.strip():
                        data = json.loads(line)
                        patch = dict_to_patch(data)
                        if patch:
                            patches.append(patch)
            else:
                # Single JSON object or array
                data = json.loads(content)

                if isinstance(data, list):
                    for item in data:
                        patch = dict_to_patch(item)
                        if patch:
                            patches.append(patch)
                else:
                    patch = dict_to_patch(data)
                    if patch:
                        patches.append(patch)

    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse patch file: {e}")
        sys.exit(1)

    if not patches:
        print("❌ No valid patches found in file")
        sys.exit(1)

    return patches


def dict_to_patch(data: Dict) -> Optional[GraphPatch]:
    """Convert dict to GraphPatch.

    Args:
        data: Dict representation of patch

    Returns:
        GraphPatch object, or None if invalid
    """
    try:
        patch = GraphPatch(
            patch_id=data.get("patch_id", ""),
            proposal_id=data.get("proposal_id", ""),
            action=PatchAction(data.get("action", "add_edge")),
            from_node=data.get("from_node", ""),
            to_node=data.get("to_node", ""),
            relation=data.get("relation", "supports"),
            weight=float(data.get("weight", 0.7)),
            node_id=data.get("node_id", ""),
            reason=data.get("reason", ""),
            evidence_count=data.get("evidence_count", 0),
            supporting_cases=data.get("supporting_cases", []),
            created_from_proposal_at=data.get("created_from_proposal_at", ""),
        )
        return patch
    except (KeyError, ValueError) as e:
        print(f"⚠️  Failed to convert dict to patch: {e}")
        return None


def create_backup(graph_path: Path) -> Optional[Path]:
    """Create backup of current graph.

    Args:
        graph_path: Path to graph file

    Returns:
        Path to backup file, or None if failed
    """
    if not BACKUP_DIR.exists():
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"clinical_knowledge_graph.backup.{timestamp}.json"

    try:
        if graph_path.exists():
            with open(graph_path) as f:
                graph = json.load(f)
            with open(backup_path, "w") as f:
                json.dump(graph, f, indent=2)
            print(f"✅ Backup created: {backup_path}")
            return backup_path
        else:
            print(f"⚠️  Graph file not found, creating new: {graph_path}")
            return None

    except Exception as e:
        print(f"❌ Failed to create backup: {e}")
        return None


def load_graph(graph_path: Path) -> Dict:
    """Load clinical knowledge graph.

    Args:
        graph_path: Path to graph file

    Returns:
        Graph dict
    """
    if graph_path.exists():
        with open(graph_path) as f:
            return json.load(f)
    else:
        # Create empty graph structure
        return {"metadata": {}, "nodes": {}, "edges": []}


def apply_patch(graph: Dict, patch: GraphPatch) -> bool:
    """Apply single patch to graph.

    Args:
        graph: Graph dict to modify
        patch: Patch to apply

    Returns:
        True if applied, False if failed
    """
    try:
        if patch.action == PatchAction.ADD_EDGE:
            # Add edge to edges list
            edge = {
                "from": patch.from_node,
                "to": patch.to_node,
                "relation": patch.relation,
                "weight": patch.weight,
                "clinical_note": patch.reason,
                "confidence": patch.weight,
                "visual_strength": max(1, int(patch.weight * 5)),
                "visual_color": "green",
                "animation_type": "flow",
                "visibility": "visible",
                "audit_status": "pending_clinical_review",
            }

            # Check for duplicate
            for existing_edge in graph.get("edges", []):
                if (existing_edge.get("from") == patch.from_node and
                    existing_edge.get("to") == patch.to_node):
                    print(f"⚠️  Edge {patch.from_node} → {patch.to_node} already exists, skipping")
                    return False

            graph["edges"].append(edge)
            print(f"  ✅ Added edge: {patch.from_node} → {patch.to_node} (weight={patch.weight})")

        elif patch.action == PatchAction.UPDATE_EDGE_WEIGHT:
            # Update weight of existing edge
            found = False
            for edge in graph.get("edges", []):
                if (edge.get("from") == patch.from_node and
                    edge.get("to") == patch.to_node):
                    old_weight = edge.get("weight", 1.0)
                    edge["weight"] = patch.weight
                    edge["confidence"] = patch.weight
                    edge["visual_strength"] = max(1, int(patch.weight * 5))
                    found = True
                    print(f"  ✅ Updated weight: {patch.from_node} → {patch.to_node} ({old_weight} → {patch.weight})")
                    break

            if not found:
                print(f"  ❌ Edge not found: {patch.from_node} → {patch.to_node}")
                return False

        elif patch.action == PatchAction.ADD_NODE:
            # Add node to appropriate category
            # For now, add to generic "other_nodes" category
            if "other_nodes" not in graph["nodes"]:
                graph["nodes"]["other_nodes"] = []

            if patch.node_id not in graph["nodes"]["other_nodes"]:
                graph["nodes"]["other_nodes"].append(patch.node_id)
                print(f"  ✅ Added node: {patch.node_id}")
            else:
                print(f"  ⚠️  Node already exists: {patch.node_id}")

        return True

    except Exception as e:
        print(f"  ❌ Error applying patch: {e}")
        return False


def validate_graph_json(graph: Dict) -> bool:
    """Validate graph structure is valid.

    Args:
        graph: Graph dict to validate

    Returns:
        True if valid JSON structure
    """
    try:
        # Try to serialize and deserialize
        json_str = json.dumps(graph)
        json.loads(json_str)
        return True
    except Exception as e:
        print(f"❌ Graph validation failed: {e}")
        return False


def save_graph(graph_path: Path, graph: Dict) -> bool:
    """Save graph to file.

    Args:
        graph_path: Where to save
        graph: Graph dict to save

    Returns:
        True if saved successfully
    """
    try:
        # Create directory if needed
        graph_path.parent.mkdir(parents=True, exist_ok=True)

        with open(graph_path, "w") as f:
            json.dump(graph, f, indent=2)

        print(f"✅ Graph saved: {graph_path}")
        return True

    except Exception as e:
        print(f"❌ Failed to save graph: {e}")
        return False


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/apply_graph_patch.py <patch_file>")
        print()
        print("Arguments:")
        print("  patch_file: Path to patch file (JSONL or JSON)")
        print()
        print("Example:")
        print("  python scripts/apply_graph_patch.py /tmp/patches.jsonl")
        sys.exit(1)

    patch_file = sys.argv[1]

    print()
    print("=" * 70)
    print("PHASE 17: Clinical Knowledge Graph Patch Application")
    print("=" * 70)
    print()

    # Load patches
    print(f"📋 Loading patches from: {patch_file}")
    patches = load_patches(patch_file)
    print(f"✅ Loaded {len(patches)} patch(es)")
    print()

    # Validate patches
    print("🔍 Validating patches...")
    validator = GraphPatchValidator(graph_path=GRAPH_PATH)
    validation_results = validator.validate_batch(patches)

    valid_count = sum(1 for r in validation_results if r.is_valid())
    invalid_count = len(validation_results) - valid_count

    print(f"✅ {valid_count} valid")
    if invalid_count > 0:
        print(f"❌ {invalid_count} invalid")
        for result in validation_results:
            if not result.is_valid():
                print(f"   Patch {result.patch_id}:")
                for error in result.errors:
                    print(f"     ❌ {error}")

    if invalid_count > 0:
        print()
        print("❌ Cannot apply patches with validation errors")
        sys.exit(1)

    print()

    # Create backup
    print("💾 Creating backup...")
    backup_path = create_backup(GRAPH_PATH)
    print()

    # Load graph
    print("📖 Loading clinical knowledge graph...")
    graph = load_graph(GRAPH_PATH)
    print(f"✅ Current graph: {len(graph.get('edges', []))} edges")
    print()

    # Apply patches
    print("🔧 Applying patches...")
    applied_count = 0
    for patch in patches:
        if apply_patch(graph, patch):
            applied_count += 1

    print()
    print(f"✅ Applied {applied_count}/{len(patches)} patches")
    print()

    # Validate resulting graph
    print("✔️  Validating resulting graph...")
    if not validate_graph_json(graph):
        print("❌ Resulting graph is invalid!")
        if backup_path:
            print(f"✅ Backup available at: {backup_path}")
        sys.exit(1)

    print("✅ Graph is valid JSON")
    print()

    # Save graph
    print("💾 Saving updated graph...")
    if not save_graph(GRAPH_PATH, graph):
        print("❌ Failed to save graph!")
        if backup_path:
            print(f"✅ Backup available at: {backup_path}")
        sys.exit(1)

    print()
    print("=" * 70)
    print("✅ PATCH APPLICATION COMPLETE")
    print("=" * 70)
    print()
    print(f"Graph: {GRAPH_PATH}")
    print(f"Edges: {len(graph.get('edges', []))}")
    print(f"Backup: {backup_path}")
    print()


if __name__ == "__main__":
    main()
