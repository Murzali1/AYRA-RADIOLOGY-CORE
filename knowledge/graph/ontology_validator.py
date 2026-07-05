#!/usr/bin/env python3
"""
Clinical Ontology Validator

Validates that all nodes in the graph conform to Clinical Ontology V1.
Ensures all clinical knowledge is properly encoded in node properties.
"""

import json
from collections import defaultdict
from typing import Dict, List, Tuple

class OntologyValidator:
    """Validate graph nodes against Clinical Ontology specification"""

    # Required fields by node type
    REQUIRED_FIELDS = {
        'characteristic': [
            'id', 'type', 'label_ru', 'label_en', 'description_ru',
            'category', 'organ', 'system', 'compartment',
            'process_types', 'possible_causes', 'severity_importance',
            'visibility', 'audit_status', 'layer', 'clinical_group',
            'visual_color', 'visual_icon', 'importance'
        ],
        'morphologic_pattern': [
            'id', 'type', 'label_ru', 'label_en', 'description_ru',
            'category', 'represents', 'derived_from', 'clinical_meaning',
            'severity_importance', 'audit_status', 'layer'
        ],
        'radiologic_syndrome': [
            'id', 'type', 'label_ru', 'label_en', 'description_ru',
            'category', 'clinical_goal', 'supports_processes',
            'important_differentials', 'severity_importance', 'audit_status', 'layer'
        ],
        'diagnostic_direction': [
            'id', 'type', 'label_ru', 'label_en', 'description_ru',
            'category', 'clinical_objective', 'required_confidence',
            'minimum_required_observations', 'cannot_be_excluded_by',
            'severity_importance', 'audit_status', 'layer'
        ],
        'required_observation': [
            'id', 'type', 'label_ru', 'label_en', 'description_ru',
            'category', 'required_for_direction', 'target_observation',
            'why_required', 'importance', 'blocks_completion',
            'alternative_observations', 'severity_importance', 'audit_status', 'layer'
        ],
    }

    # Valid values for controlled fields
    VALID_CATEGORIES = {
        'observation', 'morphology', 'syndrome', 'direction', 'requirement',
        'question', 'location', 'pattern'
    }

    VALID_PROCESS_TYPES = {
        'inflammatory', 'fibrotic', 'infectious', 'vascular', 'neoplastic',
        'airway', 'traumatic', 'congenital', 'metabolic', 'degenerative'
    }

    VALID_ORGANS = {
        'lung', 'pleura', 'mediastinum', 'heart', 'airways', 'diaphragm'
    }

    VALID_SYSTEMS = {
        'respiratory', 'cardiovascular', 'immunologic', 'metabolic'
    }

    VALID_COMPARTMENTS = {
        'alveolar', 'interstitial', 'airway', 'vascular', 'pleural', 'mediastinal'
    }

    VALID_AUDIT_STATUSES = {
        'draft', 'reviewed', 'validated', 'legacy'
    }

    def __init__(self, graph_path: str = 'knowledge/graph/clinical_knowledge_graph.json'):
        self.graph = {}
        self.nodes = {}
        self.errors = []
        self.warnings = []

        with open(graph_path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)

        # Flatten nodes
        for node_type in self.graph.get('nodes', {}).keys():
            for node in self.graph['nodes'][node_type]:
                self.nodes[node['id']] = node

    def validate(self) -> Dict[str, any]:
        """Run all validations"""
        self.errors = []
        self.warnings = []

        print("\n" + "="*80)
        print("CLINICAL ONTOLOGY VALIDATOR")
        print("="*80 + "\n")

        # Validate each node
        completeness = self.validate_all_nodes()

        # Summary
        print(f"\n" + "="*80)
        print("VALIDATION SUMMARY")
        print("="*80)
        print(f"\nTotal nodes: {len(self.nodes)}")
        print(f"Errors: {len(self.errors)}")
        print(f"Warnings: {len(self.warnings)}")

        if self.errors:
            print(f"\n✗ VALIDATION FAILED ({len(self.errors)} errors)")
            print("\nErrors:")
            for error in self.errors[:10]:
                print(f"  - {error}")
            if len(self.errors) > 10:
                print(f"  ... and {len(self.errors) - 10} more")
        else:
            print("\n✓ VALIDATION PASSED (no errors)")

        if self.warnings:
            print(f"\n⚠ Warnings: {len(self.warnings)}")
            for warning in self.warnings[:5]:
                print(f"  - {warning}")
            if len(self.warnings) > 5:
                print(f"  ... and {len(self.warnings) - 5} more")

        print(f"\n" + "="*80)
        print("ONTOLOGY COMPLETENESS")
        print("="*80)
        print(self._format_completeness(completeness))

        return {
            'valid': len(self.errors) == 0,
            'error_count': len(self.errors),
            'warning_count': len(self.warnings),
            'completeness': completeness
        }

    def validate_all_nodes(self) -> Dict[str, float]:
        """Validate all nodes in the graph"""
        completeness = {
            'characteristic': 0,
            'morphologic_pattern': 0,
            'radiologic_syndrome': 0,
            'diagnostic_direction': 0,
            'required_observation': 0,
        }

        complete_count = defaultdict(int)
        total_count = defaultdict(int)

        for node_id, node in self.nodes.items():
            node_type = node.get('type')

            if node_type not in completeness:
                self.warnings.append(f"Unknown node type: {node_type} (id={node_id})")
                continue

            total_count[node_type] += 1

            # Validate this node
            if self.validate_node(node):
                complete_count[node_type] += 1

        # Calculate percentages
        for node_type in completeness.keys():
            if total_count[node_type] > 0:
                completeness[node_type] = complete_count[node_type] / total_count[node_type]

        return completeness

    def validate_node(self, node: Dict) -> bool:
        """Validate a single node against ontology requirements"""
        node_type = node.get('type')
        node_id = node.get('id', 'unknown')

        if node_type not in self.REQUIRED_FIELDS:
            self.errors.append(f"Unknown node type: {node_type} (id={node_id})")
            return False

        is_complete = True

        # Check required fields
        required = self.REQUIRED_FIELDS.get(node_type, [])
        missing = []
        for field in required:
            if field not in node or node[field] is None:
                missing.append(field)
                is_complete = False

        if missing:
            self.errors.append(f"Node {node_id}: missing fields {missing}")

        # Type-specific validations
        if node_type == 'characteristic':
            is_complete &= self._validate_observation(node)
        elif node_type == 'morphologic_pattern':
            is_complete &= self._validate_morphologic_pattern(node)
        elif node_type == 'radiologic_syndrome':
            is_complete &= self._validate_radiologic_syndrome(node)
        elif node_type == 'diagnostic_direction':
            is_complete &= self._validate_diagnostic_direction(node)
        elif node_type == 'required_observation':
            is_complete &= self._validate_required_observation(node)

        return is_complete

    def _validate_observation(self, node: Dict) -> bool:
        """Validate observation node specifics"""
        node_id = node.get('id')
        is_valid = True

        # Category must be "observation"
        if node.get('category') != 'observation':
            self.errors.append(f"Node {node_id}: category must be 'observation', got '{node.get('category')}'")
            is_valid = False

        # Organ validation
        if node.get('organ') not in self.VALID_ORGANS:
            self.errors.append(f"Node {node_id}: unknown organ '{node.get('organ')}'")
            is_valid = False

        # System validation
        if node.get('system') not in self.VALID_SYSTEMS:
            self.errors.append(f"Node {node_id}: unknown system '{node.get('system')}'")
            is_valid = False

        # Compartment validation
        if node.get('compartment') not in self.VALID_COMPARTMENTS:
            self.errors.append(f"Node {node_id}: unknown compartment '{node.get('compartment')}'")
            is_valid = False

        # Process types validation
        process_types = node.get('process_types', [])
        if not isinstance(process_types, list) or len(process_types) == 0:
            self.errors.append(f"Node {node_id}: process_types must be non-empty array")
            is_valid = False
        else:
            for ptype in process_types:
                if ptype not in self.VALID_PROCESS_TYPES:
                    self.errors.append(f"Node {node_id}: invalid process_type '{ptype}'")
                    is_valid = False

        # Possible causes validation
        causes = node.get('possible_causes', [])
        if not isinstance(causes, list) or len(causes) == 0:
            self.errors.append(f"Node {node_id}: possible_causes must be non-empty array")
            is_valid = False
        else:
            for cause in causes:
                if not isinstance(cause, dict) or 'mechanism' not in cause or 'description' not in cause:
                    self.errors.append(f"Node {node_id}: each possible_cause must have 'mechanism' and 'description'")
                    is_valid = False
                    break

        # Description length
        desc = node.get('description_ru', '')
        if len(desc) < 20:
            self.warnings.append(f"Node {node_id}: description_ru too short (< 20 chars)")

        # Severity importance
        severity = node.get('severity_importance')
        if not isinstance(severity, int) or severity < 1 or severity > 10:
            self.errors.append(f"Node {node_id}: severity_importance must be 1-10, got {severity}")
            is_valid = False

        return is_valid

    def _validate_morphologic_pattern(self, node: Dict) -> bool:
        """Validate morphologic pattern specifics"""
        node_id = node.get('id')
        is_valid = True

        if node.get('category') != 'morphology':
            self.errors.append(f"Node {node_id}: category must be 'morphology'")
            is_valid = False

        if not node.get('represents'):
            self.errors.append(f"Node {node_id}: 'represents' must be non-empty")
            is_valid = False

        if not isinstance(node.get('derived_from'), list) or len(node.get('derived_from', [])) == 0:
            self.errors.append(f"Node {node_id}: 'derived_from' must be non-empty array")
            is_valid = False

        if not node.get('clinical_meaning'):
            self.errors.append(f"Node {node_id}: 'clinical_meaning' must be non-empty")
            is_valid = False

        return is_valid

    def _validate_radiologic_syndrome(self, node: Dict) -> bool:
        """Validate radiologic syndrome specifics"""
        node_id = node.get('id')
        is_valid = True

        if node.get('category') != 'syndrome':
            self.errors.append(f"Node {node_id}: category must be 'syndrome'")
            is_valid = False

        if not node.get('clinical_goal'):
            self.errors.append(f"Node {node_id}: 'clinical_goal' must be non-empty")
            is_valid = False

        if not isinstance(node.get('supports_processes'), list) or len(node.get('supports_processes', [])) == 0:
            self.errors.append(f"Node {node_id}: 'supports_processes' must be non-empty array")
            is_valid = False

        if not isinstance(node.get('important_differentials'), list) or len(node.get('important_differentials', [])) == 0:
            self.errors.append(f"Node {node_id}: 'important_differentials' must be non-empty array")
            is_valid = False

        return is_valid

    def _validate_diagnostic_direction(self, node: Dict) -> bool:
        """Validate diagnostic direction specifics"""
        node_id = node.get('id')
        is_valid = True

        if node.get('category') != 'direction':
            self.errors.append(f"Node {node_id}: category must be 'direction'")
            is_valid = False

        if not node.get('clinical_objective'):
            self.errors.append(f"Node {node_id}: 'clinical_objective' must be non-empty")
            is_valid = False

        confidence = node.get('required_confidence')
        if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 1:
            self.errors.append(f"Node {node_id}: 'required_confidence' must be 0-1, got {confidence}")
            is_valid = False

        if not isinstance(node.get('minimum_required_observations'), list):
            self.errors.append(f"Node {node_id}: 'minimum_required_observations' must be array")
            is_valid = False

        if not isinstance(node.get('cannot_be_excluded_by'), list):
            self.errors.append(f"Node {node_id}: 'cannot_be_excluded_by' must be array")
            is_valid = False

        return is_valid

    def _validate_required_observation(self, node: Dict) -> bool:
        """Validate required observation specifics"""
        node_id = node.get('id')
        is_valid = True

        if node.get('category') != 'requirement':
            self.errors.append(f"Node {node_id}: category must be 'requirement'")
            is_valid = False

        if not node.get('required_for_direction'):
            self.errors.append(f"Node {node_id}: 'required_for_direction' must be non-empty")
            is_valid = False

        if not node.get('target_observation'):
            self.errors.append(f"Node {node_id}: 'target_observation' must be non-empty")
            is_valid = False

        why = node.get('why_required', '')
        if len(why) < 20:
            self.errors.append(f"Node {node_id}: 'why_required' must be at least 20 chars")
            is_valid = False

        importance = node.get('importance')
        if not isinstance(importance, int) or importance < 1 or importance > 10:
            self.errors.append(f"Node {node_id}: 'importance' must be 1-10")
            is_valid = False

        if not isinstance(node.get('alternative_observations'), list):
            self.errors.append(f"Node {node_id}: 'alternative_observations' must be array")
            is_valid = False

        return is_valid

    def _format_completeness(self, completeness: Dict[str, float]) -> str:
        """Format completeness summary"""
        lines = []
        for node_type, percentage in completeness.items():
            status = "✓" if percentage == 1.0 else "✗" if percentage == 0.0 else "◐"
            pct = int(percentage * 100)
            lines.append(f"  {status} {node_type:25} {pct:3}% complete")
        return "\n".join(lines)


if __name__ == '__main__':
    validator = OntologyValidator()
    result = validator.validate()
    exit(0 if result['valid'] else 1)
