"""Clinical Knowledge Graph Engine

Represents clinical reasoning as a directed, weighted knowledge network:
- Nodes: clinical entities (patterns, characteristics, questions, diagnoses)
- Edges: weighted relationships (supports, weakens, tests, conflicts_with, etc.)
- Queries: activate nodes, score directions, select next question

Replaces hardcoded diagnostic matrices with scalable graph-based reasoning.
"""

import json
import os
from typing import Dict, List, Set, Optional, Tuple
from collections import defaultdict


class ClinicalGraphEngine:
    """Query and reason over clinical knowledge graph"""

    def __init__(self, graph_path: Optional[str] = None):
        """Initialize engine and load graph

        Args:
            graph_path: Path to clinical_knowledge_graph.json
                       If None, loads default ground_glass graph
        """
        self.graph = {}
        self.nodes = {}
        self.edges = []
        self.question_bank = {}

        if graph_path is None:
            # Load default ground glass graph
            base_dir = os.path.dirname(os.path.abspath(__file__))
            graph_path = os.path.join(base_dir, '..', '..', 'knowledge', 'graph', 'clinical_knowledge_graph.json')

        self.load_graph(graph_path)
        self.load_question_bank()

    def load_graph(self, path: str) -> None:
        """Load clinical knowledge graph from JSON

        Args:
            path: Path to clinical_knowledge_graph.json
        """
        with open(path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)

        # Flatten nodes from structure into searchable dict
        self.nodes = {}
        for node_type in self.graph['nodes'].keys():
            if node_type in self.graph['nodes']:
                for node in self.graph['nodes'][node_type]:
                    self.nodes[node['id']] = node

        # Store edges
        self.edges = self.graph.get('edges', [])

    def load_question_bank(self) -> None:
        """Load question bank for question rendering"""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        qb_path = os.path.join(base_dir, '..', '..', 'knowledge', 'graph', 'question_bank.json')

        try:
            with open(qb_path, 'r', encoding='utf-8') as f:
                qb_data = json.load(f)
                for q in qb_data.get('questions', []):
                    self.question_bank[q['id']] = q
        except FileNotFoundError:
            pass  # Question bank optional

    def validate_graph(self) -> Dict[str, any]:
        """Validate graph consistency and visual metadata

        Returns:
            Dict with validation results
        """
        report = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'nodes_count': len(self.nodes),
            'edges_count': len(self.edges),
            'metadata_completeness': 0,
            'metadata_errors': [],
        }

        # Required node fields for visual metadata
        required_node_fields = ['id', 'type', 'label_ru', 'label_en', 'clinical_group',
                               'visual_group', 'visual_color', 'visual_icon',
                               'importance', 'visibility', 'layer', 'audit_status']

        # Required edge fields for visual metadata
        required_edge_fields = ['from', 'to', 'relation', 'weight', 'visual_strength',
                               'visual_color', 'animation_type', 'visibility', 'audit_status']

        # Check: All node references in edges exist
        for edge in self.edges:
            if edge['from'] not in self.nodes:
                report['errors'].append(f"Edge references non-existent node: {edge['from']}")
                report['valid'] = False

            if edge['to'] not in self.nodes:
                report['errors'].append(f"Edge references non-existent node: {edge['to']}")
                report['valid'] = False

        # Check: All test edges have corresponding questions and targets
        for edge in self.edges:
            if edge['relation'] == 'tests':
                from_type = self.nodes.get(edge['from'], {}).get('type')
                to_type = self.nodes.get(edge['to'], {}).get('type')
                if from_type != 'question':
                    report['warnings'].append(f"Test edge source {edge['from']} (type={from_type}) is not a question")
                if to_type != 'characteristic':
                    report['warnings'].append(f"Test edge target {edge['to']} (type={to_type}) is not a characteristic")

        # Check: Conflict edges are symmetric
        conflict_edges = [e for e in self.edges if e['relation'] == 'conflicts_with']
        for edge in conflict_edges:
            reverse = next((e for e in conflict_edges if e['from'] == edge['to'] and e['to'] == edge['from']), None)
            if not reverse:
                report['warnings'].append(f"Conflict edge {edge['from']}↔{edge['to']} not symmetric")

        # Check: Node layer corresponds to type
        type_layer_map = {
            'pattern': 0, 'characteristic': 0, 'location': 0,
            'morphologic_pattern': 1, 'radiologic_syndrome': 2,
            'diagnostic_direction': 3, 'question': 4,
        }

        for node_id, node in self.nodes.items():
            node_type = node.get('type')
            node_layer = node.get('layer')
            expected_layer = type_layer_map.get(node_type)
            if expected_layer is not None and node_layer != expected_layer:
                report['warnings'].append(f"Node {node_id} layer {node_layer} != expected {expected_layer} for type {node_type}")

        # Check: Visual metadata completeness
        metadata_complete = 0
        for node_id, node in self.nodes.items():
            missing = [f for f in required_node_fields if f not in node]
            if missing:
                report['metadata_errors'].append(f"Node {node_id} missing: {missing}")
            else:
                metadata_complete += 1

        for edge_idx, edge in enumerate(self.edges):
            missing = [f for f in required_edge_fields if f not in edge]
            if missing:
                report['metadata_errors'].append(f"Edge {edge_idx} ({edge.get('from')}→{edge.get('to')}) missing: {missing}")

        report['metadata_completeness'] = f"{metadata_complete}/{len(self.nodes)} nodes have complete metadata"

        if report['metadata_errors']:
            report['warnings'].extend(report['metadata_errors'][:5])  # Show first 5 errors

        return report

    def activate_nodes(self, known_observations: Set[str]) -> Dict[str, Set[str]]:
        """Activate nodes based on known observations

        Args:
            known_observations: Set of known characteristic/finding nodes

        Returns:
            Dict with:
            - 'known': nodes explicitly known
            - 'negated': conflicting nodes implicitly negated
        """
        activated = {
            'known': set(known_observations),
            'negated': set(),
        }

        # Mark conflicting nodes as negated
        for known_node in known_observations:
            for edge in self.edges:
                if edge['relation'] == 'conflicts_with' and edge['from'] == known_node:
                    activated['negated'].add(edge['to'])
                elif edge['relation'] == 'conflicts_with' and edge['to'] == known_node:
                    activated['negated'].add(edge['from'])

        return activated

    def score_diagnostic_directions(self, activated_nodes: Dict[str, Set[str]]) -> Dict[str, float]:
        """Score each diagnostic direction based on activated nodes

        Architecture: observations → morphologic patterns → radiologic syndromes → diagnostic directions
        Supports multi-layer reasoning paths (direct + intermediate)

        Args:
            activated_nodes: Dict from activate_nodes() with 'known' and 'negated' sets

        Returns:
            Dict mapping direction_id → score (float, -30 to 30)
        """
        scores = defaultdict(float)

        known = activated_nodes['known']
        negated = activated_nodes['negated']

        # Activate intermediate nodes (morphologic patterns, radiologic syndromes)
        intermediate_known = set()
        intermediate_negated = set()

        # Forward activation: observations → patterns → syndromes
        for node_id in known:
            node = self.nodes.get(node_id)
            if node and node.get('type') in ['characteristic', 'pattern']:
                # Find edges from this node to intermediate layers
                for edge in self.edges:
                    if edge['from'] == node_id:
                        target = self.nodes.get(edge['to'])
                        if target and target['type'] in ['morphologic_pattern', 'radiologic_syndrome']:
                            if edge['weight'] > 0:
                                intermediate_known.add(edge['to'])

        # Score directions from all active nodes (known + intermediate)
        all_active = known | intermediate_known
        all_negated = negated | intermediate_negated

        # Direct scoring paths
        for edge in self.edges:
            if edge['from'] in all_active and edge['to'] in self.nodes:
                target = self.nodes[edge['to']]
                if target['type'] == 'diagnostic_direction':
                    scores[edge['to']] += edge['weight']

            if edge['from'] in all_negated and edge['to'] in self.nodes:
                target = self.nodes[edge['to']]
                if target['type'] == 'diagnostic_direction':
                    scores[edge['to']] -= edge['weight']

        return dict(scores)

    def get_unknown_testable_nodes(self, activated_nodes: Dict[str, Set[str]]) -> List[str]:
        """Get characteristics that can be tested (not yet known)

        Args:
            activated_nodes: Dict from activate_nodes() with 'known' and 'negated' sets

        Returns:
            List of characteristic node IDs available for testing
        """
        known = activated_nodes['known']
        negated = activated_nodes['negated']

        testable = []

        for node_id, node in self.nodes.items():
            if node['type'] != 'characteristic':
                continue

            # Skip if already known
            if node_id in known or node_id in negated:
                continue

            # Skip if no question tests this characteristic
            has_question = any(e['relation'] == 'tests' and e['to'] == node_id for e in self.edges)
            if not has_question:
                continue

            testable.append(node_id)

        return testable

    def calculate_node_value(self, candidate_node: str, activated_nodes: Dict[str, Set[str]],
                            direction_scores: Dict[str, float]) -> float:
        """Calculate diagnostic value of testing a candidate node

        Value depends on:
        1. How strongly it supports/weakens active directions
        2. How much it separates competing directions
        3. Clinical weight of edges
        4. Rarity of the finding

        Args:
            candidate_node: Node ID to evaluate
            activated_nodes: Current activated nodes
            direction_scores: Current direction scores

        Returns:
            Value score (float, 0-100)
        """
        if candidate_node not in self.nodes:
            return 0.0

        value = 0.0

        # Find all edges from candidate to directions
        supporting_edges = [e for e in self.edges if e['from'] == candidate_node
                           and self.nodes.get(e['to'], {}).get('type') == 'diagnostic_direction']

        for edge in supporting_edges:
            direction_id = edge['to']
            direction_score = direction_scores.get(direction_id, 0.0)

            # Edge weight importance (how much this finding impacts the direction)
            edge_impact = abs(edge['weight'])

            # Direction activity (how much the direction is still open)
            # More ambiguous directions (score closer to 0) get higher discriminative value
            direction_uncertainty = 10.0 - abs(direction_score)

            # Contribution: edge impact * direction uncertainty
            value += edge_impact * direction_uncertainty

        # Add clinical priority of the node itself
        node = self.nodes[candidate_node]
        value += node.get('clinical_weight', 0.5) * 10.0

        return value

    def choose_next_question(self, known_observations: Set[str]) -> Optional[Dict[str, any]]:
        """Select best next question given current state

        Args:
            known_observations: Set of known characteristic/finding nodes

        Returns:
            Dict with:
            - 'question_id': Question to ask
            - 'question_ru': Question text in Russian
            - 'target_node': Characteristic this question tests
            - 'value_score': Diagnostic value (0-100)
            - 'active_directions': Diagnostic directions currently open
            - 'reason': Why this question was selected
            Or None if no good question available
        """
        # Activate nodes and score directions
        activated = self.activate_nodes(known_observations)
        direction_scores = self.score_diagnostic_directions(activated)

        # Get candidate nodes
        testable = self.get_unknown_testable_nodes(activated)

        if not testable:
            return None

        # Score each candidate
        best_node = None
        best_value = 0.0

        for candidate in testable:
            value = self.calculate_node_value(candidate, activated, direction_scores)

            if value > best_value:
                best_value = value
                best_node = candidate

        if best_node is None:
            return None

        # Find question that tests this node
        test_edge = next((e for e in self.edges if e['relation'] == 'tests' and e['to'] == best_node), None)
        if not test_edge:
            return None

        question_id = test_edge['from']
        question_data = self.question_bank.get(question_id, {})

        # Get active diagnostic directions
        active_directions = [d_id for d_id, score in direction_scores.items() if score > 0]

        return {
            'question_id': question_id,
            'question_ru': question_data.get('question_ru', f"Какова статус {best_node}?"),
            'target_node': best_node,
            'value_score': best_value,
            'active_directions': active_directions,
            'direction_scores': direction_scores,
            'reason': f"Discriminates between {', '.join(active_directions[:3])}"
        }

    def explain_question_choice(self, question_id: str, target_node: str,
                               known_observations: Set[str], direction_scores: Dict[str, float]) -> str:
        """Generate clinical explanation for why this question was chosen

        Args:
            question_id: ID of selected question
            target_node: Target characteristic node
            known_observations: Known findings
            direction_scores: Scores of diagnostic directions

        Returns:
            Clinical explanation string in Russian
        """
        # Find supporting edges to active directions
        supporting = [e for e in self.edges if e['from'] == target_node
                     and e['to'] in direction_scores and direction_scores.get(e['to'], 0) > 0]

        if not supporting:
            return "Уточнить статус этого признака"

        direction_impacts = []
        for edge in supporting:
            direction_name = self.nodes.get(edge['to'], {}).get('label_ru', edge['to'])
            impact = "поддержит" if edge['weight'] > 0 else "исключит"
            direction_impacts.append(f"{impact} {direction_name}")

        return f"Ответ на этот вопрос {'или '.join(direction_impacts[:2])}"


def self_test():
    """Test ClinicalGraphEngine with ground glass scenarios"""

    print("\n" + "="*80)
    print("CLINICAL GRAPH ENGINE — SELF TEST")
    print("="*80 + "\n")

    engine = ClinicalGraphEngine()

    # Validate graph
    validation = engine.validate_graph()
    print(f"Graph validation: {'✓ PASS' if validation['valid'] else '✗ FAIL'}")
    print(f"  Nodes: {validation['nodes_count']}, Edges: {validation['edges_count']}")
    if validation['errors']:
        for error in validation['errors']:
            print(f"  ERROR: {error}")

    print("\n" + "="*80)
    print("[TEST 1] known = {'ground_glass'}")
    print("Expected: Consolidation or reticulation")

    known = {'ground_glass'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Active directions: {list(direction_scores.keys())}")
    print(f"Direction scores: {direction_scores}")
    if question:
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {question['target_node']}")
        print(f"  Value: {question['value_score']:.1f}")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("[TEST 2] known = {'ground_glass', 'consolidation'}")
    print("Expected: NOT consolidation again. Ask air_bronchogram or tree_in_bud")

    known = {'ground_glass', 'consolidation'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Known: {known}")
    print(f"Negated: {activated['negated']}")
    if question:
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {question['target_node']}")
        if question['target_node'] == 'consolidation':
            print("✗ ERROR: Asked about consolidation again!")
        else:
            print(f"  ✓ Correctly avoided re-asking consolidation")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("[TEST 3] known = {'ground_glass', 'reticulation', 'traction_bronchiectasis'}")
    print("Expected: Honeycombing")

    known = {'ground_glass', 'reticulation', 'traction_bronchiectasis'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Known: {known}")
    if question:
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {question['target_node']}")
        if question['target_node'] == 'honeycombing':
            print("  ✓ Correct: UIP diagnostic chain (reticulation → traction → honeycombing)")
        else:
            print(f"  ⚠ Expected honeycombing, got {question['target_node']}")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("[TEST 4] known = {'ground_glass', 'air_trapping'}")
    print("Expected: centrilobular_nodules (HP path)")

    known = {'ground_glass', 'air_trapping'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Known: {known}")
    print(f"Direction scores: {direction_scores}")
    if question:
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {question['target_node']}")
        if question['target_node'] == 'centrilobular_nodules':
            print("  ✓ Correct: HP diagnostic chain confirmed")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("[TEST 5] known = {'ground_glass', 'tree_in_bud'}")
    print("Expected: infection direction active, ask consolidation or pleural_effusion")

    known = {'ground_glass', 'tree_in_bud'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Known: {known}")
    print(f"Direction scores: {direction_scores}")
    if 'infection_acute' in direction_scores and direction_scores['infection_acute'] > 0:
        print("  ✓ Infection direction active")
    if question:
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {question['target_node']}")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("SELF-TEST COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
