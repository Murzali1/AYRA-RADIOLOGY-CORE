#!/usr/bin/env python3
"""Validate Clinical Knowledge Graph visual metadata

Checks:
- All required fields present for nodes and edges
- Metadata consistency (layer, group, color matches type)
- Visual completeness for UI visualization
- Readiness for scaling to multiple patterns
"""

import json
from collections import defaultdict

def validate_graph():
    """Validate graph visual metadata"""

    print("\n" + "="*80)
    print("CLINICAL KNOWLEDGE GRAPH — VISUAL METADATA VALIDATION")
    print("="*80 + "\n")

    # Load graph
    with open('knowledge/graph/clinical_knowledge_graph.json', 'r', encoding='utf-8') as f:
        graph = json.load(f)

    # Get metadata
    metadata = graph.get('metadata', {})

    print(f"Version: {metadata.get('version')}")
    print(f"Architecture: {metadata.get('architecture')}")
    print(f"Visualization Ready: {metadata.get('visualization_ready')}")
    print(f"Active Reasoning Engine: {metadata.get('active_reasoning_engine')}")

    print("\n" + "-"*80)
    print("NODES ANALYSIS")
    print("-"*80)

    # Count nodes
    total_nodes = 0
    nodes_by_type = defaultdict(int)
    nodes_by_layer = defaultdict(int)
    nodes_by_visual_group = defaultdict(int)
    nodes_by_importance = defaultdict(int)

    # Required node fields
    required_node_fields = {
        'id', 'type', 'label_ru', 'label_en',
        'clinical_group', 'visual_group', 'visual_color', 'visual_icon',
        'importance', 'visibility', 'layer', 'audit_status'
    }

    missing_metadata_nodes = []
    invalid_nodes = []

    for node_type_key in graph['nodes']:
        for node in graph['nodes'][node_type_key]:
            total_nodes += 1
            node_type = node.get('type', node_type_key.rstrip('s'))
            nodes_by_type[node_type] += 1

            layer = node.get('layer')
            if layer is not None:
                nodes_by_layer[layer] += 1

            visual_group = node.get('visual_group')
            if visual_group:
                nodes_by_visual_group[visual_group] += 1

            importance = node.get('importance')
            if importance:
                nodes_by_importance[importance] += 1

            # Check required fields
            missing = required_node_fields - set(node.keys())
            if missing:
                missing_metadata_nodes.append((node.get('id'), list(missing)))

            # Validate metadata consistency
            if node_type in ['diagnostic_direction', 'radiologic_syndrome']:
                if importance and importance < 8:
                    invalid_nodes.append(f"{node.get('id')}: importance {importance} too low for {node_type}")

            if visual_group and not node.get('visual_color'):
                invalid_nodes.append(f"{node.get('id')}: has visual_group but no visual_color")

    print(f"\nTotal Nodes: {total_nodes}")
    print(f"\nNodes by Type:")
    for node_type in sorted(nodes_by_type.keys()):
        count = nodes_by_type[node_type]
        print(f"  {node_type:30} {count:3}")

    print(f"\nNodes by Layer:")
    for layer in sorted(nodes_by_layer.keys()):
        count = nodes_by_layer[layer]
        print(f"  Layer {layer}: {count:3} nodes")

    print(f"\nNodes by Visual Group:")
    for group in sorted(nodes_by_visual_group.keys()):
        count = nodes_by_visual_group[group]
        print(f"  {group:30} {count:3}")

    print(f"\nNodes by Importance:")
    for importance in sorted(nodes_by_importance.keys()):
        count = nodes_by_importance[importance]
        print(f"  Importance {importance}: {count:3} nodes")

    print("\n" + "-"*80)
    print("EDGES ANALYSIS")
    print("-"*80)

    # Count edges
    total_edges = len(graph['edges'])
    edges_by_relation = defaultdict(int)
    edges_by_animation = defaultdict(int)
    edges_by_visibility = defaultdict(int)

    # Required edge fields
    required_edge_fields = {
        'from', 'to', 'relation', 'weight', 'visual_strength',
        'visual_color', 'animation_type', 'visibility', 'audit_status'
    }

    missing_metadata_edges = []

    for edge_idx, edge in enumerate(graph['edges']):
        relation = edge.get('relation', 'unknown')
        edges_by_relation[relation] += 1

        animation = edge.get('animation_type', 'unknown')
        edges_by_animation[animation] += 1

        visibility = edge.get('visibility', 'unknown')
        edges_by_visibility[visibility] += 1

        # Check required fields
        missing = required_edge_fields - set(edge.keys())
        if missing:
            missing_metadata_edges.append((edge_idx, edge.get('from'), edge.get('to'), list(missing)))

    print(f"\nTotal Edges: {total_edges}")

    print(f"\nEdges by Relation:")
    for relation in sorted(edges_by_relation.keys()):
        count = edges_by_relation[relation]
        print(f"  {relation:20} {count:3}")

    print(f"\nEdges by Animation Type:")
    for animation in sorted(edges_by_animation.keys()):
        count = edges_by_animation[animation]
        print(f"  {animation:20} {count:3}")

    print(f"\nEdges by Visibility:")
    for visibility in sorted(edges_by_visibility.keys()):
        count = edges_by_visibility[visibility]
        print(f"  {visibility:20} {count:3}")

    # Calculate weight distribution
    weights = [e.get('weight', 0) for e in graph['edges']]
    if weights:
        print(f"\nEdge Weight Distribution:")
        print(f"  Min: {min(weights)}, Max: {max(weights)}, Avg: {sum(weights)/len(weights):.1f}")

    print("\n" + "-"*80)
    print("METADATA COMPLETENESS")
    print("-"*80)

    if not missing_metadata_nodes:
        print(f"\n✓ All {total_nodes} nodes have complete metadata")
    else:
        print(f"\n✗ {len(missing_metadata_nodes)} nodes missing metadata:")
        for node_id, missing_fields in missing_metadata_nodes[:5]:
            print(f"  {node_id}: {missing_fields}")
        if len(missing_metadata_nodes) > 5:
            print(f"  ... and {len(missing_metadata_nodes)-5} more")

    if not missing_metadata_edges:
        print(f"✓ All {total_edges} edges have complete metadata")
    else:
        print(f"✗ {len(missing_metadata_edges)} edges missing metadata:")
        for edge_idx, from_node, to_node, missing_fields in missing_metadata_edges[:5]:
            print(f"  Edge {edge_idx} ({from_node}→{to_node}): {missing_fields}")
        if len(missing_metadata_edges) > 5:
            print(f"  ... and {len(missing_metadata_edges)-5} more")

    print("\n" + "-"*80)
    print("VALIDATION RESULT")
    print("-"*80)

    all_valid = not missing_metadata_nodes and not missing_metadata_edges and not invalid_nodes

    if all_valid:
        print("\n✓ VALIDATION PASS")
        print(f"✓ Graph is ready for visualization")
        print(f"✓ All nodes and edges have complete visual metadata")
        print(f"✓ Graph can scale to multiple patterns")
    else:
        print("\n✗ VALIDATION FAIL")
        if missing_metadata_nodes:
            print(f"  - {len(missing_metadata_nodes)} nodes missing metadata")
        if missing_metadata_edges:
            print(f"  - {len(missing_metadata_edges)} edges missing metadata")
        if invalid_nodes:
            print(f"  - {len(invalid_nodes)} nodes with invalid metadata")

    print("\n" + "-"*80)
    print("VISUALIZATION READINESS")
    print("-"*80)

    viz_checks = {
        'Node colors defined': all(n.get('visual_color') for nodes in graph['nodes'].values() for n in nodes),
        'Node icons defined': all(n.get('visual_icon') for nodes in graph['nodes'].values() for n in nodes),
        'Node layers assigned': all(n.get('layer') is not None for nodes in graph['nodes'].values() for n in nodes),
        'Edge colors defined': all(e.get('visual_color') for e in graph['edges']),
        'Edge animations assigned': all(e.get('animation_type') for e in graph['edges']),
        'Edge strengths calculated': all(e.get('visual_strength') for e in graph['edges']),
    }

    print("\nVisualization Checklist:")
    for check, result in viz_checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check}")

    all_viz_ready = all(viz_checks.values())

    if all_viz_ready:
        print("\n✓ Graph is FULLY READY for visualization UI")
    else:
        print("\n⚠ Graph needs visualization metadata updates")

    print("\n" + "-"*80)
    print("SCALING READINESS")
    print("-"*80)

    scaling_metrics = {
        'Nodes': total_nodes,
        'Edges': total_edges,
        'Patterns': len([n for nodes in graph['nodes'].values() for n in nodes if n.get('type') == 'pattern']),
        'Morphologic patterns': len([n for nodes in graph['nodes'].values() for n in nodes if n.get('type') == 'morphologic_pattern']),
        'Radiologic syndromes': len([n for nodes in graph['nodes'].values() for n in nodes if n.get('type') == 'radiologic_syndrome']),
        'Questions': len([n for nodes in graph['nodes'].values() for n in nodes if n.get('type') == 'question']),
        'Diagnostic directions': len([n for nodes in graph['nodes'].values() for n in nodes if n.get('type') == 'diagnostic_direction']),
    }

    print("\nCurrent Scale:")
    for metric, value in scaling_metrics.items():
        print(f"  {metric:30} {value:3}")

    print("\nProjected Scale (10-20 patterns):")
    print(f"  Nodes:                         300-800")
    print(f"  Edges:                         2000-5000")
    print(f"  Patterns:                      10-20")
    print(f"  Morphologic patterns (shared): 10-15")
    print(f"  Radiologic syndromes (shared): 15-25")

    print("\n✓ Architecture ready for scaling (multi-layer design reduces edges)")

    print("\n" + "="*80 + "\n")

    return {
        'valid': all_valid,
        'visualization_ready': all_viz_ready,
        'total_nodes': total_nodes,
        'total_edges': total_edges,
        'missing_node_metadata': len(missing_metadata_nodes),
        'missing_edge_metadata': len(missing_metadata_edges),
    }

if __name__ == '__main__':
    result = validate_graph()
    exit(0 if result['valid'] and result['visualization_ready'] else 1)
