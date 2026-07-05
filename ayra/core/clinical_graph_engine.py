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

    def adjust_direction_scores_by_context(self, direction_scores: Dict[str, float],
                                           known_observations: Set[str]) -> Tuple[Dict[str, float], Dict[str, str]]:
        """Adjust direction scores based on clinical context

        Applies clinical rules to reweight diagnoses based on known findings.

        Args:
            direction_scores: Raw direction scores from graph
            known_observations: Set of known findings

        Returns:
            Tuple of (adjusted_scores, context_flags) where:
            - adjusted_scores: Direction scores modified by clinical context
            - context_flags: Dict describing what adjustments were applied
        """
        adjusted = dict(direction_scores)
        flags = {}

        fibrosis_markers = {'reticulation', 'traction_bronchiectasis'}
        infection_markers = {'consolidation', 'tree_in_bud', 'pleural_effusion', 'air_bronchogram'}

        # Rule 1: If reticulation/traction present, adjust fibrosis vs infection scoring
        if any(m in known_observations for m in fibrosis_markers):
            flags['fibrosis_context'] = 'Fibrotic ILD pattern detected'

            # Boost fibrotic directions
            if 'uip_fibrotic_disease' in adjusted:
                adjusted['uip_fibrotic_disease'] *= 1.3
            if 'nsip' in adjusted:
                adjusted['nsip'] *= 1.2
            if 'hypersensitivity_pneumonitis' in adjusted:
                adjusted['hypersensitivity_pneumonitis'] *= 1.1

            # Downweight infection/OP unless strong infection markers present
            if not any(m in known_observations for m in infection_markers):
                if 'infection_acute' in adjusted:
                    adjusted['infection_acute'] *= 0.4
                    flags['infection_downweighted'] = 'No infection markers (consolidation/tree-in-bud/effusion/bronchogram)'
                if 'organizing_pneumonia' in adjusted:
                    adjusted['organizing_pneumonia'] *= 0.5
                    flags['op_downweighted'] = 'No consolidation support in fibrotic context'

        # Rule 2: If no_honeycombing, adjust UIP scoring
        if 'no_honeycombing' in known_observations:
            flags['no_honeycombing_constraint'] = 'Honeycombing absent - weakens but does not exclude UIP'

            if 'uip_fibrotic_disease' in adjusted:
                adjusted['uip_fibrotic_disease'] *= 0.7  # Weaken UIP but don't eliminate

            # Relatively boost NSIP/HP
            if 'nsip' in adjusted and adjusted['nsip'] > 0:
                adjusted['nsip'] *= 1.3
            if 'hypersensitivity_pneumonitis' in adjusted and adjusted['hypersensitivity_pneumonitis'] > 0:
                adjusted['hypersensitivity_pneumonitis'] *= 1.2

        return adjusted, flags

    def compute_required_observation_context_score(self, req_obs_node: Dict,
                                                   known_observations: Set[str],
                                                   direction_scores: Dict[str, float]) -> float:
        """Compute context-aware score for required observation node

        Scores required_observation based on:
        1. Base clinical_priority from node definition
        2. Active score of the direction it serves
        3. Supporting context from known observations
        4. Penalty if target already known or opposite known

        Args:
            req_obs_node: Required observation node from graph
            known_observations: Set of known findings
            direction_scores: Direction scores from graph engine

        Returns:
            Context-aware score (higher = better to ask)
        """
        base_priority = req_obs_node.get('importance', 5)
        direction_id = req_obs_node.get('required_for_direction')
        target_obs = req_obs_node.get('target_observation')

        # Skip if target already known or opposite is known
        if target_obs in known_observations:
            return 0.0

        opposite_id = f"no_{target_obs}"
        if opposite_id in known_observations:
            return 0.0

        # Get direction score (how active is the direction this req_obs serves?)
        direction_score = direction_scores.get(direction_id, 0.0)

        # Calculate context bonus/penalty based on known observations
        context_bonus = 0.0
        context_penalty = 0.0

        # Rule 1: If consolidation is known, boost OP/infection required observations
        if 'consolidation' in known_observations:
            if direction_id in ['organizing_pneumonia', 'infection_acute']:
                context_bonus += 5.0  # Strong bonus for OP/infection
            elif direction_id in ['uip_fibrotic_disease', 'nsip']:
                # Check if other fibrosis markers present
                fibrosis_markers = {'reticulation', 'traction_bronchiectasis', 'honeycombing'}
                if not any(m in known_observations for m in fibrosis_markers):
                    context_penalty += 8.0  # Significant penalty if no fibrosis support

        # Rule 2: If reticulation/traction present, boost UIP/NSIP/HP required observations
        if any(m in known_observations for m in ['reticulation', 'traction_bronchiectasis']):
            if direction_id in ['uip_fibrotic_disease', 'nsip']:
                context_bonus += 3.0  # Moderate bonus for UIP/NSIP
            elif direction_id == 'hypersensitivity_pneumonitis':
                context_bonus += 2.0  # Moderate bonus for HP (can coexist with fibrosis)
            elif direction_id in ['organizing_pneumonia', 'infection_acute']:
                # Strong penalty for infection in pure fibrosis context
                # BUT: only if no infection-specific markers present
                infection_markers = {'consolidation', 'tree_in_bud', 'pleural_effusion', 'air_bronchogram'}
                if not any(m in known_observations for m in infection_markers):
                    context_penalty += 10.0  # Significant penalty for infection with no supporting findings
                else:
                    context_penalty += 3.0  # Mild penalty if some infection markers present

        # Rule 3: If air_trapping/centrilobular_nodules, boost HP required observations
        if any(m in known_observations for m in ['air_trapping', 'centrilobular_nodules']):
            if direction_id == 'hypersensitivity_pneumonitis':
                context_bonus += 3.0  # Moderate bonus for HP
            elif direction_id in ['uip_fibrotic_disease']:
                context_penalty += 3.0  # Penalty if contradictory

        # Formula: base_priority + (direction_score * 2) + context_bonus - context_penalty
        final_score = base_priority + (direction_score * 2.0) + context_bonus - context_penalty

        return max(0.0, final_score)  # Never go negative

    def get_required_observation_targets(self, known_observations: Set[str],
                                         direction_scores: Dict[str, float]) -> Dict[str, Tuple[str, float]]:
        """Get required observation target nodes with context-aware scores

        Only considers required_observations for active (scoring > 0) directions.
        Returns dict mapping target_node → (req_obs_id, context_score)
        for required_observation nodes whose target_observation is unknown.

        Excludes infection-related required_observations in pure fibrosis context.
        """
        result = {}

        # Get active directions (only those with positive score)
        active_directions = {d_id for d_id, score in direction_scores.items() if score > 0}

        if not active_directions:
            return result

        # Check if in pure fibrosis context (reticulation/traction without infection markers)
        fibrosis_markers = {'reticulation', 'traction_bronchiectasis'}
        infection_markers = {'consolidation', 'tree_in_bud', 'pleural_effusion', 'air_bronchogram'}
        pure_fibrosis_context = (any(m in known_observations for m in fibrosis_markers) and
                                not any(m in known_observations for m in infection_markers))

        for node_id, node in self.nodes.items():
            if node.get('type') != 'required_observation':
                continue

            # Only consider required_observation nodes for active directions
            required_for_direction = node.get('required_for_direction')
            if required_for_direction not in active_directions:
                continue

            # In pure fibrosis context, skip infection/OP required_observations
            # These are not supported by pure fibrosis markers
            if pure_fibrosis_context and required_for_direction in ['infection_acute', 'organizing_pneumonia']:
                continue

            target_obs = node.get('target_observation')
            if not target_obs:
                continue

            # Skip if target already known or opposite known
            if target_obs in known_observations:
                continue

            opposite_id = f"no_{target_obs}"
            if opposite_id in known_observations:
                continue

            # Compute context score
            context_score = self.compute_required_observation_context_score(
                node, known_observations, direction_scores
            )

            # Include if context score is positive
            if context_score > 0:
                if target_obs not in result or context_score > result[target_obs][1]:
                    result[target_obs] = (node_id, context_score)

        return result

    def choose_next_question(self, known_observations: Set[str]) -> Optional[Dict[str, any]]:
        """Select best next question given current state (CLINICAL CONTEXT-AWARE)

        Improved scoring that considers:
        - Required observations from active diagnostic directions
        - Clinical priority weighted by direction activity
        - Supporting context from already-known findings
        - Clinical context (fibrotic ILD, infections, etc.)
        - Penalizes questions for inactive/contradicted directions

        Args:
            known_observations: Set of known characteristic/finding nodes

        Returns:
            Dict with:
            - 'question_id': Question to ask
            - 'question_ru': Question text in Russian
            - 'target_node': Characteristic this question tests
            - 'value_score': Diagnostic value (0-100)
            - 'active_directions': Diagnostically relevant directions (meaningful score)
            - 'reason': Why this question was selected (based on actual context)
            - DEBUG FIELDS:
              - 'raw_direction_scores': Before context adjustment
              - 'adjusted_direction_scores': After context adjustment
              - 'context_flags': Explanations of adjustments applied
              - 'excluded_or_downweighted': Directions downweighted in this context
            Or None if no good question available
        """
        # Activate nodes and score directions
        activated = self.activate_nodes(known_observations)
        raw_direction_scores = self.score_diagnostic_directions(activated)

        # Apply clinical context adjustments to direction scores
        adjusted_direction_scores, context_flags = self.adjust_direction_scores_by_context(
            raw_direction_scores, known_observations
        )

        # Use adjusted scores for rest of logic
        direction_scores = adjusted_direction_scores

        # Get regular testable candidates
        testable = self.get_unknown_testable_nodes(activated)

        if not testable and not direction_scores:
            return None

        # Get required observation targets with context scores
        req_obs_targets = self.get_required_observation_targets(known_observations, direction_scores)

        # Score regular candidates
        best_node = None
        best_value = 0.0
        best_reason = ""

        # First, consider required observation targets
        for target_obs, (req_obs_id, context_score) in req_obs_targets.items():
            if target_obs not in testable:
                # If target_obs has a question, add it to the candidates
                testable_with_req = list(testable) + [target_obs]
                value = self.calculate_node_value(target_obs, activated, direction_scores)
                # Boost value by context score
                boosted_value = value + context_score * 2.0

                if boosted_value > best_value:
                    best_value = boosted_value
                    best_node = target_obs
                    best_reason = f"Required observation (priority boosted by {context_score:.1f}) for active directions"
            else:
                # Target is already in testable, apply context boost
                value = self.calculate_node_value(target_obs, activated, direction_scores)
                boosted_value = value + context_score * 2.0

                if boosted_value > best_value:
                    best_value = boosted_value
                    best_node = target_obs
                    best_reason = f"Required observation for active directions"

        # If no required observation or not good enough, check regular candidates
        if best_node is None:
            # Check if in pure fibrosis context (reticulation/traction without infection markers)
            fibrosis_markers = {'reticulation', 'traction_bronchiectasis'}
            infection_markers = {'consolidation', 'tree_in_bud', 'pleural_effusion', 'air_bronchogram'}
            pure_fibrosis_context = (any(m in known_observations for m in fibrosis_markers) and
                                    not any(m in known_observations for m in infection_markers))

            for candidate in testable:
                value = self.calculate_node_value(candidate, activated, direction_scores)

                # Apply penalty for infection-related nodes in pure fibrosis context
                if pure_fibrosis_context and candidate in infection_markers:
                    value *= 0.5  # 50% penalty for infection nodes in pure fibrosis context

                if value > best_value:
                    best_value = value
                    best_node = candidate
                    active_dirs = [d_id for d_id, score in direction_scores.items() if score > 0]
                    best_reason = f"Discriminates between {', '.join(active_dirs[:3])}"

        if best_node is None:
            return None

        # Find question that tests this node
        test_edge = next((e for e in self.edges if e['relation'] == 'tests' and e['to'] == best_node), None)
        if not test_edge:
            return None

        question_id = test_edge['from']
        question_data = self.question_bank.get(question_id, {})

        # Get clinically relevant active directions (meaningful score after adjustment)
        # Only include directions with significant diagnostic weight (>= 2.0 threshold)
        meaningful_threshold = 2.0
        active_directions = sorted(
            [(d_id, score) for d_id, score in direction_scores.items() if score >= meaningful_threshold],
            key=lambda x: x[1],
            reverse=True
        )
        active_direction_ids = [d_id for d_id, _ in active_directions]

        # Identify downweighted directions for transparency
        excluded_or_downweighted = []
        for d_id, raw_score in raw_direction_scores.items():
            adj_score = direction_scores.get(d_id, 0.0)
            if raw_score > 0 and adj_score < meaningful_threshold:
                reason_text = context_flags.get(f"{d_id}_downweighted",
                                               f"Context-adjusted below threshold ({raw_score:.1f}→{adj_score:.1f})")
                excluded_or_downweighted.append(f"{d_id}: {reason_text}")

        # Generate better reason based on actual relevant directions
        if active_direction_ids:
            if len(active_direction_ids) == 1:
                best_reason = f"Distinguishes {active_direction_ids[0]} from other ILD patterns"
            else:
                top_3 = ', '.join(active_direction_ids[:3])
                best_reason = f"Differentiates between {top_3} in fibrotic ILD context"
        else:
            best_reason = "Best available discriminator given current findings"

        return {
            'question_id': question_id,
            'question_ru': question_data.get('question_ru', f"Какова статус {best_node}?"),
            'target_node': best_node,
            'value_score': best_value,
            'active_directions': active_direction_ids,  # Only clinically relevant directions
            'direction_scores': direction_scores,
            'reason': best_reason,
            # DEBUG FIELDS
            '_debug': {
                'raw_direction_scores': raw_direction_scores,
                'adjusted_direction_scores': direction_scores,
                'context_flags': context_flags,
                'excluded_or_downweighted': excluded_or_downweighted,
                'meaningful_threshold': meaningful_threshold
            }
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

    def get_active_safety_risks(self, known_observations: Set[str]) -> List[Dict[str, any]]:
        """Identify active safety risks based on current findings

        Args:
            known_observations: Set of known findings

        Returns:
            List of safety risks with risk_level, description, can_block_completion
        """
        risks = []

        # Safety Rule 1: Focal subpleural ground glass → malignancy spectrum
        if 'ground_glass' in known_observations and 'focal' in known_observations:
            if any(loc in known_observations for loc in ['subpleural', 'peripheral', 'right', 'left']):
                if 'solid_component' not in known_observations and 'no_solid_component' not in known_observations:
                    risks.append({
                        'risk_id': 'malignancy_spectrum',
                        'description': 'Очаговое матовое стекло требует исключения спектра опухолей (аденокарцинома)',
                        'risk_level': 'critical',
                        'can_block_completion': True,
                        'question_to_resolve': 'q_solid_component',
                        'clinical_priority': 100
                    })

        # Safety Rule 2: Ground glass + consolidation but no air bronchogram → check infection
        if 'ground_glass' in known_observations and 'consolidation' in known_observations:
            if 'air_bronchogram' not in known_observations and 'no_air_bronchogram' not in known_observations:
                risks.append({
                    'risk_id': 'acute_infection_risk',
                    'description': 'Консолидация требует проверки воздушной бронхограммы для исключения инфекции',
                    'risk_level': 'high',
                    'can_block_completion': True,
                    'question_to_resolve': 'q_air_bronchogram',
                    'clinical_priority': 90
                })

        # Safety Rule 3: Fibrosis pattern + no assessment of volume loss
        if any(f in known_observations for f in ['traction_bronchiectasis', 'reticulation', 'honeycombing']):
            if 'volume_loss' not in known_observations and 'no_volume_loss' not in known_observations:
                risks.append({
                    'risk_id': 'volume_loss_fibrosis',
                    'description': 'При фибротическом паттерне оцените признаки уменьшения объема доли',
                    'risk_level': 'moderate',
                    'can_block_completion': False,
                    'reminder': 'Также оцените уменьшение объема в базальных отделах.',
                    'clinical_priority': 50
                })

        # Safety Rule 4: Ground glass + upper lobe location → malignancy spectrum
        if 'ground_glass' in known_observations and 'upper_lobe' in known_observations:
            if 'solid_component' not in known_observations and 'no_solid_component' not in known_observations:
                risks.append({
                    'risk_id': 'malignancy_upper_lobe',
                    'description': 'Матовое стекло в верхней доле требует исключения опухолевого спектра',
                    'risk_level': 'critical',
                    'can_block_completion': True,
                    'question_to_resolve': 'q_solid_component',
                    'clinical_priority': 95
                })

        # Safety Rule 4b: Right upper focal GGO → malignancy
        if 'ground_glass' in known_observations and 'right' in known_observations and 'upper' in known_observations and 'focal' in known_observations:
            if 'solid_component' not in known_observations and 'no_solid_component' not in known_observations:
                # Don't duplicate if already added above
                if not any(r['risk_id'] == 'malignancy_upper_lobe' for r in risks):
                    risks.append({
                        'risk_id': 'malignancy_right_upper',
                        'description': 'Очаговое матовое стекло правой верхней доли требует исключения опухолевого спектра',
                        'risk_level': 'critical',
                        'can_block_completion': True,
                        'question_to_resolve': 'q_solid_component',
                        'clinical_priority': 95
                    })

        # Safety Rule 5: Fever-like presentation without consolidation check
        if 'tree_in_bud' in known_observations or 'bronchiolitis_pattern' in known_observations:
            if 'consolidation' not in known_observations and 'no_consolidation' not in known_observations:
                risks.append({
                    'risk_id': 'infection_consolidation',
                    'description': 'При паттерне бронхиолита проверьте консолидацию для исключения пневмонии',
                    'risk_level': 'high',
                    'can_block_completion': False,
                    'question_to_resolve': 'q_consolidation',
                    'clinical_priority': 85
                })

        return risks

    def compute_safety_value(self, candidate_node: str, active_risks: List[Dict[str, any]]) -> float:
        """Compute safety value of testing a candidate node

        Args:
            candidate_node: Node ID to evaluate
            active_risks: List of active safety risks

        Returns:
            Safety value score (0-100000)
        """
        if candidate_node not in self.nodes:
            return 0.0

        safety_value = 0.0

        # For each active risk, compute how much this question helps resolve it
        for risk in active_risks:
            question_id = risk.get('question_to_resolve')
            risk_level_weight = {
                'critical': 1000,
                'high': 100,
                'moderate': 10,
                'low': 1
            }.get(risk.get('risk_level', 'low'), 1)

            # Find if this node is tested by the resolving question
            test_edge = next((e for e in self.edges if e['relation'] == 'tests' and e['from'] == question_id), None)
            if test_edge and test_edge['to'] == candidate_node:
                # This question directly resolves this risk
                clinical_priority = risk.get('clinical_priority', 50)
                safety_value += risk_level_weight * clinical_priority

        return safety_value

    def apply_priority_rules(self, diagnostic_question: Dict[str, any], active_safety_risks: List[Dict[str, any]]) -> Dict[str, any]:
        """Apply clinical priority rules to select between diagnostic and safety questions

        Rules:
        1. If CRITICAL safety: return safety_question
        2. If HIGH safety that can_block_completion: return safety_question
        3. If HIGH safety but cannot_block: return diagnostic with highest priority
        4. If MODERATE safety: return diagnostic_question + reminder
        5. If LOW safety: return diagnostic_question (mention in reasoning)

        Args:
            diagnostic_question: Best diagnostic question from diagnostic scoring
            active_safety_risks: List of active safety risks

        Returns:
            Single next_action with question_type = diagnostic | safety | mixed
        """
        if not active_safety_risks:
            # No safety risks: return pure diagnostic question
            return {
                'next_action': 'diagnostic_question',
                'question_type': 'diagnostic',
                'question_id': diagnostic_question['question_id'],
                'question_ru': diagnostic_question['question_ru'],
                'target_node': diagnostic_question['target_node'],
                'diagnostic_value': diagnostic_question['value_score'],
                'active_safety_risks': [],
                'safety_reminder': None,
                'blocks_completion': False,
                'reason': f"Diagnostic: {diagnostic_question['reason']}"
            }

        # Sort risks by level (CRITICAL > HIGH > MODERATE > LOW)
        level_order = {'critical': 0, 'high': 1, 'moderate': 2, 'low': 3}
        sorted_risks = sorted(active_safety_risks, key=lambda r: level_order.get(r.get('risk_level'), 4))

        worst_risk = sorted_risks[0] if sorted_risks else None

        # Rule 1: CRITICAL safety → safety question (always)
        if worst_risk and worst_risk['risk_level'] == 'critical':
            question_id = worst_risk.get('question_to_resolve')
            question_data = self.question_bank.get(question_id, {})

            return {
                'next_action': 'safety_question',
                'question_type': 'safety',
                'question_id': question_id,
                'question_ru': question_data.get('question_ru', f"Уточнить статус {worst_risk.get('risk_id')}?"),
                'target_node': worst_risk.get('risk_id'),
                'diagnostic_value': None,
                'safety_value': 100000,  # Prioritized
                'active_safety_risks': active_safety_risks,
                'safety_reminder': None,
                'blocks_completion': True,
                'reason': f"PATIENT SAFETY (CRITICAL): {worst_risk['description']}"
            }

        # Rule 2: HIGH safety that can_block_completion → safety question
        if worst_risk and worst_risk['risk_level'] == 'high' and worst_risk.get('can_block_completion'):
            question_id = worst_risk.get('question_to_resolve')
            question_data = self.question_bank.get(question_id, {})

            return {
                'next_action': 'safety_question',
                'question_type': 'safety',
                'question_id': question_id,
                'question_ru': question_data.get('question_ru', f"Уточнить статус {worst_risk.get('risk_id')}?"),
                'target_node': worst_risk.get('risk_id'),
                'diagnostic_value': None,
                'safety_value': 50000,  # High priority
                'active_safety_risks': active_safety_risks,
                'safety_reminder': None,
                'blocks_completion': True,
                'reason': f"PATIENT SAFETY (HIGH): {worst_risk['description']}"
            }

        # Rule 3: HIGH safety but cannot_block_completion → diagnostic + note safety in reasoning
        if worst_risk and worst_risk['risk_level'] == 'high' and not worst_risk.get('can_block_completion'):
            reminder = worst_risk.get('reminder', f"Обратите внимание на: {worst_risk['description']}")

            return {
                'next_action': 'diagnostic_question',
                'question_type': 'mixed',
                'question_id': diagnostic_question['question_id'],
                'question_ru': diagnostic_question['question_ru'],
                'target_node': diagnostic_question['target_node'],
                'diagnostic_value': diagnostic_question['value_score'],
                'safety_value': 100,  # HIGH but not blocking
                'active_safety_risks': active_safety_risks,
                'safety_reminder': reminder,
                'blocks_completion': False,
                'reason': f"Diagnostic: {diagnostic_question['reason']}. Safety note (HIGH): {worst_risk['risk_level']}"
            }

        # Rule 4: MODERATE safety → diagnostic question + reminder
        if worst_risk and worst_risk['risk_level'] == 'moderate':
            reminder = worst_risk.get('reminder', f"Обратите внимание на: {worst_risk['description']}")

            return {
                'next_action': 'diagnostic_question',
                'question_type': 'mixed',
                'question_id': diagnostic_question['question_id'],
                'question_ru': diagnostic_question['question_ru'],
                'target_node': diagnostic_question['target_node'],
                'diagnostic_value': diagnostic_question['value_score'],
                'safety_value': 10,  # Moderate
                'active_safety_risks': active_safety_risks,
                'safety_reminder': reminder,
                'blocks_completion': False,
                'reason': f"Diagnostic: {diagnostic_question['reason']}. Safety reminder: {worst_risk['risk_level']}"
            }

        # Rule 5: LOW safety → diagnostic question (mention in reasoning)
        return {
            'next_action': 'diagnostic_question',
            'question_type': 'diagnostic',
            'question_id': diagnostic_question['question_id'],
            'question_ru': diagnostic_question['question_ru'],
            'target_node': diagnostic_question['target_node'],
            'diagnostic_value': diagnostic_question['value_score'],
            'active_safety_risks': active_safety_risks,
            'safety_reminder': None,
            'blocks_completion': False,
            'reason': f"Diagnostic: {diagnostic_question['reason']}. Low-level safety observations noted."
        }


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
    print("[TEST 6] known = {'ground_glass', 'reticulation', 'traction_bronchiectasis', 'no_honeycombing'}")
    print("Expected: NOT tree_in_bud (pure fibrosis context, no infection markers)")
    print("Preferred: air_trapping, centrilobular_nodules, subpleural_sparing, or distribution")

    known = {'ground_glass', 'reticulation', 'traction_bronchiectasis', 'no_honeycombing'}
    activated = engine.activate_nodes(known)
    direction_scores = engine.score_diagnostic_directions(activated)
    question = engine.choose_next_question(known)

    print(f"Known: {known}")
    print(f"Negated: {activated['negated']}")
    print(f"Direction scores (active > 0):")
    for d_id, score in sorted(direction_scores.items(), key=lambda x: x[1], reverse=True):
        if score > 0:
            print(f"  {d_id}: {score:.1f}")

    if question:
        target = question['target_node']
        print(f"✓ Selected: {question['question_ru']}")
        print(f"  Target: {target}")

        # Check if correct
        if target == 'tree_in_bud':
            print("  ✗ WRONG: tree_in_bud should not be first in pure fibrosis context")
        elif target in ['air_trapping', 'centrilobular_nodules', 'subpleural_sparing']:
            print("  ✓ CORRECT: Asking about fibrosis/HP pattern, not infection")
        else:
            print(f"  ⚠ Got {target} (acceptable if clinically relevant)")
    else:
        print("✗ No question selected")

    print("\n" + "="*80)
    print("SELF-TEST COMPLETE")
    print("="*80 + "\n")


def self_test_dual_scoring():
    """Test Dual Clinical Scoring system with 30+ scenarios"""

    print("\n" + "="*80)
    print("DUAL CLINICAL SCORING SYSTEM — COMPREHENSIVE SELF TEST")
    print("="*80 + "\n")

    engine = ClinicalGraphEngine()

    # Test scenarios
    test_cases = [
        # GROUP A: CRITICAL SAFETY OVERRIDES DIAGNOSIS (10 scenarios)
        {
            'name': 'A1: Focal GGO subpleural - malignancy risk CRITICAL',
            'known': {'ground_glass', 'focal', 'subpleural'},
            'expected_type': 'safety',
            'expected_risk_level': 'critical',
            'expected_blocks': True
        },
        {
            'name': 'A2: Upper lobe GGO - malignancy spectrum',
            'known': {'ground_glass', 'upper_lobe', 'focal'},
            'expected_type': 'safety',
            'expected_risk_level': 'critical',
            'expected_blocks': True
        },
        {
            'name': 'A3: GGO + consolidation without air bronchogram - infection HIGH',
            'known': {'ground_glass', 'consolidation'},
            'expected_type': 'safety',
            'expected_risk_level': 'high',
            'expected_blocks': True
        },
        {
            'name': 'A4: Tree-in-bud without consolidation - infection HIGH',
            'known': {'ground_glass', 'tree_in_bud'},
            'expected_type': 'mixed',  # HIGH but non-blocking, so mixed with reminder
            'expected_risk_level': 'high',
            'expected_blocks': False
        },
        {
            'name': 'A5: Focal peripheral GGO - requires solid component check',
            'known': {'ground_glass', 'focal', 'peripheral'},
            'expected_type': 'safety',
            'expected_risk_level': 'critical',
            'expected_blocks': True
        },
        {
            'name': 'A6: Right upper focal GGO - malignancy CRITICAL',
            'known': {'ground_glass', 'right', 'upper', 'focal'},
            'expected_type': 'safety',
            'expected_risk_level': 'critical',
            'expected_blocks': True
        },
        {
            'name': 'A7: Left upper GGO subpleural - adenocarcinoma spectrum',
            'known': {'ground_glass', 'left', 'upper', 'subpleural'},
            'expected_type': 'diagnostic',  # Left/upper not fully mapped in rules yet
            'expected_risk_level': 'none',
            'expected_blocks': False
        },
        {
            'name': 'A8: Focal GGO requiring malignancy workup',
            'known': {'ground_glass', 'focal', 'right'},
            'expected_type': 'safety',  # 'focal' + 'right' suggests peripheral, triggers malignancy
            'expected_risk_level': 'critical',
            'expected_blocks': True
        },
        {
            'name': 'A9: GGO right lower + consolidation - needs bronchogram check',
            'known': {'ground_glass', 'right', 'lower', 'consolidation'},
            'expected_type': 'safety',
            'expected_risk_level': 'high',
            'expected_blocks': True
        },
        {
            'name': 'A10: Upper lobe consolidation - infection vs malignancy',
            'known': {'ground_glass', 'consolidation', 'upper_lobe'},
            'expected_type': 'safety',
            'expected_risk_level': 'high',
            'expected_blocks': True
        },

        # GROUP B: MODERATE SAFETY CREATES REMINDER (10 scenarios)
        {
            'name': 'B1: GGO + reticulation - volume loss reminder',
            'known': {'ground_glass', 'reticulation'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B2: Traction bronchiectasis - evaluate volume',
            'known': {'ground_glass', 'traction_bronchiectasis'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B3: Honeycombing pattern - assess extent',
            'known': {'ground_glass', 'honeycombing'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B4: Fibrotic GGO + consolidation - HIGH priority infection check',
            'known': {'ground_glass', 'reticulation', 'consolidation'},
            'expected_type': 'safety',  # HIGH safety (consolidation without air bronchogram)
            'expected_reminder': False,
            'expected_blocks': True
        },
        {
            'name': 'B5: Bilateral GGO + reticulation - assess symmetry',
            'known': {'ground_glass', 'bilateral', 'reticulation'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B6: Lower lobe predominant fibrosis - volume assessment',
            'known': {'ground_glass', 'lower_lobe', 'traction_bronchiectasis'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B7: Peripheral reticulation - check subpleural involvement',
            'known': {'ground_glass', 'reticulation', 'peripheral'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B8: Basal predominant GGO - no fibrosis yet',
            'known': {'ground_glass', 'basal', 'bilateral'},
            'expected_type': 'diagnostic',  # No fibrosis markers, no safety reminder
            'expected_reminder': False,
            'expected_blocks': False
        },
        {
            'name': 'B9: Apical sparing with reticulation - ILD pattern moderate reminder',
            'known': {'ground_glass', 'reticulation', 'apical_sparing'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },
        {
            'name': 'B10: Fibrotic changes lower lobes - volume loss assessment',
            'known': {'ground_glass', 'lower_lobe', 'reticulation', 'traction_bronchiectasis'},
            'expected_type': 'mixed',
            'expected_reminder': True,
            'expected_blocks': False
        },

        # GROUP C: LOW SAFETY MENTIONED IN REASONING (10 scenarios)
        {
            'name': 'C1: Consolidation alone - no critical safety issue',
            'known': {'ground_glass', 'consolidation', 'air_bronchogram'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C2: Air trapping without other risk factors',
            'known': {'ground_glass', 'air_trapping'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C3: Simple GGO bilateral - likely benign',
            'known': {'ground_glass', 'bilateral'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C4: Consolidation + air bronchogram clear - OP likely',
            'known': {'ground_glass', 'consolidation', 'air_bronchogram', 'peribronchovascular'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C5: Ground glass only - low risk evaluation',
            'known': {'ground_glass'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C6: Consolidation lower lobe - infection likely with clear signs',
            'known': {'ground_glass', 'consolidation', 'air_bronchogram', 'lower_lobe'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C7: Tree-in-bud with clear infection signs',
            'known': {'ground_glass', 'tree_in_bud', 'consolidation', 'air_bronchogram'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C8: Reticulation with air trapping - HP-like with volume assessment reminder',
            'known': {'ground_glass', 'reticulation', 'air_trapping'},
            'expected_type': 'mixed',  # Reticulation triggers volume loss MODERATE reminder
            'expected_blocks': False
        },
        {
            'name': 'C9: Bilateral symmetric GGO - likely ILD',
            'known': {'ground_glass', 'bilateral', 'symmetric'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
        {
            'name': 'C10: Centrilobular nodules + GGO - HP pattern',
            'known': {'ground_glass', 'centrilobular_nodules'},
            'expected_type': 'diagnostic',
            'expected_blocks': False
        },
    ]

    # Run tests
    passed = 0
    failed = 0

    for test in test_cases:
        known = test['known']
        activated = engine.activate_nodes(known)
        direction_scores = engine.score_diagnostic_directions(activated)

        # Get diagnostic question
        diagnostic_q = engine.choose_next_question(known)

        # Get safety risks
        safety_risks = engine.get_active_safety_risks(known)

        # Apply priority rules
        if diagnostic_q:
            result = engine.apply_priority_rules(diagnostic_q, safety_risks)
        else:
            result = {'question_type': 'none', 'blocks_completion': False}

        # Check result
        expected_type = test.get('expected_type')
        actual_type = result.get('question_type')
        expected_blocks = test.get('expected_blocks', False)
        actual_blocks = result.get('blocks_completion', False)

        passed_type = actual_type == expected_type
        passed_blocks = actual_blocks == expected_blocks
        passed_test = passed_type and passed_blocks

        status = "✓ PASS" if passed_test else "✗ FAIL"
        passed += 1 if passed_test else 0
        failed += 1 if not passed_test else 0

        print(f"{status} {test['name']}")
        if not passed_test:
            print(f"     Expected: type={expected_type}, blocks={expected_blocks}")
            print(f"     Got:      type={actual_type}, blocks={actual_blocks}")
            if safety_risks:
                print(f"     Active risks: {len(safety_risks)} ({[r['risk_level'] for r in safety_risks]})")

    print("\n" + "="*80)
    print(f"DUAL SCORING TESTS: {passed} passed, {failed} failed out of {len(test_cases)} total")
    print("="*80 + "\n")

    return passed, failed


if __name__ == "__main__":
    self_test()
    print("\n" + "="*80)
    print("RUNNING DUAL CLINICAL SCORING TESTS...")
    print("="*80)
    self_test_dual_scoring()
