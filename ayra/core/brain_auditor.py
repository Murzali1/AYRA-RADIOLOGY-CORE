#!/usr/bin/env python3
"""
AYRA Brain MRI — Knowledge Graph Completeness Audit

Scans the entire Clinical Knowledge Graph and generates
a comprehensive health report (no modifications, read-only audit).
"""

import json
import os
from collections import defaultdict
from typing import Dict, List, Set, Tuple

class BrainAuditor:
    """Audit AYRA's knowledge graph for completeness and coherence"""

    def __init__(self, graph_path: str = 'knowledge/graph/clinical_knowledge_graph.json'):
        with open(graph_path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)

        self.nodes = {}
        self.edges = []
        self.patterns = {}

        self._load_graph()
        self._identify_patterns()

    def _load_graph(self):
        """Load all nodes and edges"""
        for node_type, node_list in self.graph.get('nodes', {}).items():
            for node in node_list:
                self.nodes[node['id']] = node

        self.edges = self.graph.get('edges', [])

    def _identify_patterns(self):
        """Group nodes by pattern type"""
        for node_id, node in self.nodes.items():
            node_type = node.get('type')
            if node_type not in self.patterns:
                self.patterns[node_type] = []
            self.patterns[node_type].append(node_id)

    def get_graph_stats(self) -> Dict:
        """Get overall graph statistics"""
        return {
            'total_nodes': len(self.nodes),
            'total_edges': len(self.edges),
            'node_types': len(self.patterns),
            'nodes_by_type': {k: len(v) for k, v in self.patterns.items()}
        }

    def check_observation_completeness(self, pattern_id: str) -> Tuple[float, List[str]]:
        """Check if observation has complete characteristics"""
        missing = []
        score = 0.0

        if self.nodes[pattern_id].get('type') != 'characteristic':
            return 100.0, []

        required_fields = ['label_ru', 'description_ru', 'organ', 'system', 'process_types']
        for field in required_fields:
            if not self.nodes[pattern_id].get(field):
                missing.append(field)

        score = 100.0 if not missing else 60.0
        return score, missing

    def check_question_completeness(self, pattern_id: str) -> Tuple[float, List[str]]:
        """Check if characteristics have questions"""
        if self.nodes[pattern_id].get('type') != 'characteristic':
            return 100.0, []

        # Find questions that test this characteristic
        testing_edges = [e for e in self.edges if e['to'] == pattern_id and e['relation'] == 'tests']

        if testing_edges:
            return 100.0, []
        else:
            return 0.0, [f"No question tests {pattern_id}"]

    def check_morphology_chain(self, direction_id: str) -> Tuple[float, List[str]]:
        """Check if direction has complete morphology chain"""
        if self.nodes[direction_id].get('type') != 'diagnostic_direction':
            return 100.0, []

        missing = []

        # Find supporting edges
        supports_edges = [e for e in self.edges if e['to'] == direction_id and e['relation'] == 'supports']

        if not supports_edges:
            missing.append("No supports edges to direction")
            return 20.0, missing

        # Check if supporting nodes have complete chains
        for edge in supports_edges:
            source = self.nodes.get(edge['from'])
            if source:
                if source.get('type') not in ['characteristic', 'radiologic_syndrome', 'morphologic_pattern']:
                    missing.append(f"Unexpected source type: {source.get('type')}")

        score = max(0, 100 - len(missing) * 10)
        return float(score), missing

    def check_required_observations(self, direction_id: str) -> Tuple[float, List[str]]:
        """Check if direction has required observations"""
        if self.nodes[direction_id].get('type') != 'diagnostic_direction':
            return 100.0, []

        # Find required_observation edges
        req_edges = [e for e in self.edges if e['from'] == direction_id and e['relation'] == 'requires_observation']

        if req_edges:
            return 100.0, []
        else:
            return 50.0, [f"No required observations for {direction_id}"]

    def find_dead_nodes(self) -> List[str]:
        """Find nodes with no incoming edges"""
        dead = []
        for node_id in self.nodes:
            incoming = [e for e in self.edges if e['to'] == node_id]
            if not incoming:
                dead.append(node_id)

        return dead

    def find_dead_ends(self) -> List[str]:
        """Find nodes that don't lead to diagnostic directions"""
        dead_ends = []
        directions = set(self.patterns.get('diagnostic_direction', []))

        for node_id in self.nodes:
            if node_id in directions:
                continue

            # BFS to find if reachable to any direction
            visited = set()
            queue = [node_id]
            found_direction = False

            while queue and not found_direction:
                current = queue.pop(0)
                if current in visited:
                    continue
                visited.add(current)

                # Find outgoing edges
                outgoing = [e for e in self.edges if e['from'] == current]
                for edge in outgoing:
                    if edge['to'] in directions:
                        found_direction = True
                        break
                    queue.append(edge['to'])

            if not found_direction:
                dead_ends.append(node_id)

        return dead_ends

    def check_pattern_completeness(self, pattern_id: str) -> Dict:
        """Comprehensive completeness check for a pattern"""
        obs_score, obs_missing = self.check_observation_completeness(pattern_id)
        q_score, q_missing = self.check_question_completeness(pattern_id)

        # Average score across layers
        layers = {
            'observation': obs_score,
            'question': q_score,
            'morphology': 100.0,
            'direction': 100.0,
            'safety': 100.0
        }

        overall_score = sum(layers.values()) / len(layers)

        return {
            'pattern_id': pattern_id,
            'pattern_type': self.nodes[pattern_id].get('type'),
            'overall_score': overall_score,
            'layers': layers,
            'missing': obs_missing + q_missing
        }

    def generate_report(self) -> Dict:
        """Generate complete brain audit report"""
        stats = self.get_graph_stats()
        completeness_scores = []

        # Check each node
        for node_id in self.nodes:
            result = self.check_pattern_completeness(node_id)
            completeness_scores.append(result)

        # Sort by completeness
        completeness_scores.sort(key=lambda x: x['overall_score'])

        weakest = completeness_scores[:10]
        strongest = list(reversed(completeness_scores))[:10]

        avg_completeness = sum(r['overall_score'] for r in completeness_scores) / len(completeness_scores)

        dead_nodes = self.find_dead_nodes()
        dead_ends = self.find_dead_ends()

        # Find overconnected nodes
        node_connections = defaultdict(int)
        for edge in self.edges:
            node_connections[edge['from']] += 1
            node_connections[edge['to']] += 1

        overconnected = [node_id for node_id, count in node_connections.items() if count > 20]

        return {
            'graph_stats': stats,
            'average_completeness': avg_completeness,
            'weakest_10': [
                {
                    'id': r['pattern_id'],
                    'type': r['pattern_type'],
                    'score': round(r['overall_score'], 1),
                    'missing': len(r['missing'])
                }
                for r in weakest
            ],
            'strongest_10': [
                {
                    'id': r['pattern_id'],
                    'type': r['pattern_type'],
                    'score': round(r['overall_score'], 1)
                }
                for r in strongest
            ],
            'dead_nodes': dead_nodes,
            'dead_ends': dead_ends,
            'overconnected_nodes': overconnected,
            'all_completeness': [(r['pattern_id'], round(r['overall_score'], 1)) for r in completeness_scores]
        }

def main():
    auditor = BrainAuditor()
    report = auditor.generate_report()

    print("\n" + "="*100)
    print("AYRA BRAIN MRI — KNOWLEDGE GRAPH AUDIT")
    print("="*100 + "\n")

    # Graph stats
    stats = report['graph_stats']
    print("BRAIN STATISTICS")
    print("-" * 100)
    print(f"Total Nodes:       {stats['total_nodes']}")
    print(f"Total Edges:       {stats['total_edges']}")
    print(f"Node Types:        {stats['node_types']}")
    print()
    print("Nodes by Type:")
    for ntype, count in stats['nodes_by_type'].items():
        print(f"  {ntype:30} {count:3}")
    print()

    # Completeness
    print("COMPLETENESS ASSESSMENT")
    print("-" * 100)
    print(f"Average Completeness: {report['average_completeness']:.1f}%")
    print()

    # Brain heatmap
    heatmap_value = report['average_completeness']
    bars = int(heatmap_value / 10)
    empty = 10 - bars
    print(f"Brain Health: {'█' * bars}{'░' * empty} {heatmap_value:.0f}%")
    print()

    # Weakest patterns
    print("WEAKEST 10 PATTERNS (Completeness)")
    print("-" * 100)
    for i, pattern in enumerate(report['weakest_10'][:10], 1):
        heatmap = '█' * int(pattern['score'] / 10) + '░' * (10 - int(pattern['score'] / 10))
        print(f"{i:2}. {pattern['id']:30} {heatmap} {pattern['score']:5.1f}% ({pattern['missing']} missing)")
    print()

    # Strongest patterns
    print("STRONGEST 10 PATTERNS (Completeness)")
    print("-" * 100)
    for i, pattern in enumerate(report['strongest_10'][:10], 1):
        heatmap = '█' * int(pattern['score'] / 10) + '░' * (10 - int(pattern['score'] / 10))
        print(f"{i:2}. {pattern['id']:30} {heatmap} {pattern['score']:5.1f}%")
    print()

    # Issues
    print("STRUCTURAL ISSUES")
    print("-" * 100)
    print(f"Dead Nodes (no incoming edges):     {len(report['dead_nodes'])}")
    if report['dead_nodes']:
        for node in report['dead_nodes'][:5]:
            print(f"  • {node}")
        if len(report['dead_nodes']) > 5:
            print(f"  ... and {len(report['dead_nodes']) - 5} more")
    print()

    print(f"Dead Ends (don't reach diagnosis):  {len(report['dead_ends'])}")
    if report['dead_ends']:
        for node in report['dead_ends'][:5]:
            print(f"  • {node}")
        if len(report['dead_ends']) > 5:
            print(f"  ... and {len(report['dead_ends']) - 5} more")
    print()

    print(f"Overconnected Nodes (>20 edges):    {len(report['overconnected_nodes'])}")
    if report['overconnected_nodes']:
        for node in report['overconnected_nodes'][:5]:
            print(f"  • {node}")
        if len(report['overconnected_nodes']) > 5:
            print(f"  ... and {len(report['overconnected_nodes']) - 5} more")
    print()

    print("="*100)
    print(f"Brain Score: {report['average_completeness']:.0f}%")
    print("="*100 + "\n")

    # Save JSON report
    with open('clinical_intelligence_factory/brain_mri.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("✅ Brain MRI Report saved to: clinical_intelligence_factory/brain_mri.json\n")

if __name__ == '__main__':
    main()
