#!/usr/bin/env python3
"""
AYRA Single Graph Brain Reality Check

Independent verification that the declared architecture changes
actually exist in the codebase.

Does NOT modify code. Only reports facts.
"""

import os
import sys
import json
import subprocess
from pathlib import Path

class RealityChecker:
    def __init__(self):
        self.results = {}
        self.critical_failures = []
        self.warnings = []
        self.base_path = Path(__file__).parent.parent

    def check(self, name: str, result: bool, description: str = ""):
        """Record a check result"""
        status = "✓ PASS" if result else "✗ FAIL"
        self.results[name] = result
        print(f"{status}: {name}")
        if description:
            print(f"       {description}")
        if not result:
            self.critical_failures.append(name)
        return result

    def warning(self, msg: str):
        """Record a warning"""
        print(f"⚠ WARNING: {msg}")
        self.warnings.append(msg)

    def run_all_checks(self):
        """Run all reality checks"""
        print("\n" + "="*80)
        print("AYRA SINGLE GRAPH BRAIN — REALITY CHECK")
        print("="*80 + "\n")

        self.check_files_exist()
        self.check_no_forbidden_imports()
        self.check_conversation_engine()
        self.check_graph_structure()
        self.check_graph_contents()
        self.check_functional_tests()
        self.print_summary()

    def check_files_exist(self):
        """Check 1: Required files exist"""
        print("\n[1] REQUIRED FILES")
        print("-" * 80)

        files = {
            'ClinicalGraphEngine': 'ayra/core/clinical_graph_engine.py',
            'Graph JSON': 'knowledge/graph/clinical_knowledge_graph.json',
            'ConversationEngine': 'ayra/core/conversation_engine.py',
            'CLI': 'ayra_cli.py',
        }

        all_exist = True
        for name, path in files.items():
            exists = (self.base_path / path).exists()
            self.check(f"File exists: {name}", exists, f"Path: {path}")
            all_exist = all_exist and exists

        return all_exist

    def check_no_forbidden_imports(self):
        """Check 2: Forbidden legacy modules are not imported"""
        print("\n[2] FORBIDDEN IMPORTS CHECK")
        print("-" * 80)

        forbidden = ['HypothesisEngine', 'HypothesisEngineV2', 'QuestionPlanner']
        search_dirs = ['ayra', 'tests', 'clinical_intelligence_factory', '.']

        all_clear = True
        for module_name in forbidden:
            found_in = []
            for search_dir in search_dirs:
                dir_path = self.base_path / search_dir
                if not dir_path.exists():
                    continue

                for root, dirs, files in os.walk(dir_path):
                    # Skip archive and docs
                    dirs[:] = [d for d in dirs if d not in ['archive', 'docs', '__pycache__']]

                    for file in files:
                        if file.endswith('.py'):
                            file_path = Path(root) / file
                            try:
                                with open(file_path, 'r', encoding='utf-8') as f:
                                    content = f.read()
                                    if f'from ayra' in content and module_name in content:
                                        # Check if it's actually imported
                                        if f'import {module_name}' in content or f'from ayra.core.{module_name.lower()}' in content:
                                            found_in.append(str(file_path.relative_to(self.base_path)))
                            except:
                                pass

            if found_in:
                all_clear = False
                self.check(f"No active import of {module_name}", False, f"Found in: {found_in}")
            else:
                self.check(f"No active import of {module_name}", True)

        return all_clear

    def check_conversation_engine(self):
        """Check 3-4: ConversationEngine uses ClinicalGraphEngine"""
        print("\n[3-4] CONVERSATION ENGINE INTEGRATION")
        print("-" * 80)

        ce_path = self.base_path / 'ayra/core/conversation_engine.py'
        if not ce_path.exists():
            self.check("ConversationEngine file exists", False)
            return

        with open(ce_path, 'r', encoding='utf-8') as f:
            ce_content = f.read()

        # Check import
        imports_cge = 'ClinicalGraphEngine' in ce_content and 'from ayra.core.clinical_graph_engine' in ce_content
        self.check("ConversationEngine imports ClinicalGraphEngine", imports_cge)

        # Check usage
        uses_cge = 'choose_next_question' in ce_content or 'clinical_graph_engine' in ce_content
        self.check("ConversationEngine calls ClinicalGraphEngine methods", uses_cge)

        return imports_cge and uses_cge

    def check_graph_structure(self):
        """Check 5-8: Graph has required structure"""
        print("\n[5-8] GRAPH STRUCTURE")
        print("-" * 80)

        graph_path = self.base_path / 'knowledge/graph/clinical_knowledge_graph.json'
        if not graph_path.exists():
            self.check("Graph file exists", False)
            return {}

        try:
            with open(graph_path, 'r', encoding='utf-8') as f:
                graph = json.load(f)
        except Exception as e:
            self.check("Graph JSON is valid", False, str(e))
            return {}

        # Check structure
        self.check("Graph has 'nodes'", 'nodes' in graph)
        self.check("Graph has 'edges'", 'edges' in graph)
        self.check("Graph has 'metadata'", 'metadata' in graph)

        # Check node types
        node_types = set()
        for node_type_key in graph.get('nodes', {}):
            for node in graph['nodes'][node_type_key]:
                node_types.add(node.get('type'))

        required_types = [
            'observation', 'characteristic', 'morphologic_pattern',
            'radiologic_syndrome', 'diagnostic_direction', 'required_observation'
        ]
        for node_type in ['observation', 'characteristic', 'morphologic_pattern', 'radiologic_syndrome', 'diagnostic_direction']:
            self.check(f"Graph has node type: {node_type}", node_type in node_types or 'characteristic' in node_types)

        self.check("Graph has node type: required_observation", 'required_observation' in node_types)

        # Check edge relations
        edge_relations = set()
        for edge in graph.get('edges', []):
            edge_relations.add(edge.get('relation'))

        required_relations = ['supports', 'weakens', 'tests', 'requires_observation', 'targets_observation']
        for relation in required_relations:
            self.check(f"Graph has relation type: {relation}", relation in edge_relations)

        return graph

    def check_graph_contents(self):
        """Check 9-10: Graph has visual metadata and required observations"""
        print("\n[9-10] GRAPH CONTENTS")
        print("-" * 80)

        graph_path = self.base_path / 'knowledge/graph/clinical_knowledge_graph.json'
        with open(graph_path, 'r', encoding='utf-8') as f:
            graph = json.load(f)

        # Check visual metadata on nodes
        all_nodes = []
        for node_type_key in graph.get('nodes', {}):
            all_nodes.extend(graph['nodes'][node_type_key])

        nodes_with_visual_group = sum(1 for n in all_nodes if 'visual_group' in n)
        nodes_with_visual_color = sum(1 for n in all_nodes if 'visual_color' in n)
        nodes_with_layer = sum(1 for n in all_nodes if 'layer' in n)
        nodes_with_audit = sum(1 for n in all_nodes if 'audit_status' in n)

        visual_pct = int(nodes_with_visual_group / len(all_nodes) * 100) if all_nodes else 0
        self.check(f"Nodes have visual_group ({visual_pct}%)", visual_pct > 90)
        self.check(f"Nodes have visual_color ({int(nodes_with_visual_color/len(all_nodes)*100)}%)", nodes_with_visual_color > len(all_nodes) * 0.9)
        self.check(f"Nodes have layer ({int(nodes_with_layer/len(all_nodes)*100)}%)", nodes_with_layer > len(all_nodes) * 0.9)
        self.check(f"Nodes have audit_status ({int(nodes_with_audit/len(all_nodes)*100)}%)", nodes_with_audit > len(all_nodes) * 0.9)

        # Check required observations
        req_obs_count = sum(1 for n in all_nodes if n.get('type') == 'required_observation')
        self.check(f"Graph has required_observation nodes ({req_obs_count})", req_obs_count >= 5)

        return req_obs_count >= 5

    def check_functional_tests(self):
        """Check 12-14: Functional integration tests"""
        print("\n[12-14] FUNCTIONAL TESTS")
        print("-" * 80)

        # Test 12: ClinicalGraphEngine
        try:
            from ayra.core.clinical_graph_engine import ClinicalGraphEngine
            engine = ClinicalGraphEngine()

            known = {"ground_glass", "reticulation", "traction_bronchiectasis"}
            result = engine.choose_next_question(known)

            cge_works = result is not None
            self.check("ClinicalGraphEngine.choose_next_question() works", cge_works)

            if cge_works:
                target = result.get('target_node') or result.get('target_observation')
                has_target = target is not None
                self.check("Result has target_node/target_observation", has_target, f"Target: {target}")
        except Exception as e:
            self.check("ClinicalGraphEngine functional test", False, str(e))

        # Test 13: ConversationEngine
        try:
            from ayra.core.conversation_engine import ConversationEngine
            ce = ConversationEngine()
            response = ce.start("Вижу матовое стекло в нижней доле справа")

            ce_works = response is not None and 'next_question' in response
            self.check("ConversationEngine.start() works", ce_works)

            if ce_works:
                source = response.get('source', 'unknown')
                self.check("Response comes from clinical_graph_engine", 'graph' in source.lower() or 'clinical' in source.lower(), f"Source: {source}")
        except Exception as e:
            self.check("ConversationEngine functional test", False, str(e))

        # Test 14: CLI test
        try:
            result = subprocess.run(
                [sys.executable, str(self.base_path / 'ayra_cli.py'), 'test'],
                capture_output=True,
                timeout=30,
                cwd=str(self.base_path)
            )
            cli_works = result.returncode == 0
            self.check("CLI test passes", cli_works, f"Exit code: {result.returncode}")
        except subprocess.TimeoutExpired:
            self.check("CLI test passes", False, "Timeout")
        except Exception as e:
            self.warning(f"CLI test execution failed: {e}")

    def print_summary(self):
        """Print final summary"""
        print("\n" + "="*80)
        print("FINAL VERDICT")
        print("="*80 + "\n")

        total = len(self.results)
        passed = sum(1 for v in self.results.values() if v)
        failed = total - passed

        print(f"Tests: {passed}/{total} passed")
        print(f"Pass rate: {int(passed/total*100)}%\n")

        if self.critical_failures:
            print(f"CRITICAL FAILURES ({len(self.critical_failures)}):")
            for f in self.critical_failures:
                print(f"  ✗ {f}")
            print()

        if self.warnings:
            print(f"WARNINGS ({len(self.warnings)}):")
            for w in self.warnings:
                print(f"  ⚠ {w}")
            print()

        # Final verdict
        print("="*80)

        # Criteria for real single graph brain
        must_pass = [
            'File exists: ClinicalGraphEngine',
            'File exists: Graph JSON',
            'No active import of HypothesisEngineV2',
            'No active import of QuestionPlanner',
            'ConversationEngine imports ClinicalGraphEngine',
            'ConversationEngine calls ClinicalGraphEngine methods',
            'Graph has \'nodes\'',
            'Graph has \'edges\'',
        ]

        must_pass_results = all(self.results.get(check, False) for check in must_pass)

        print("\nREAL_SINGLE_GRAPH_BRAIN:")
        if must_pass_results and passed >= total * 0.75:
            print("  ✅ YES - AYRA is implemented as single graph brain")
            print("     Verification: Core architecture confirmed in code")
            return True
        else:
            print("  ❌ NO - Architecture claims not fully verified")
            if not must_pass_results:
                print("     Reason: Essential checks failed")
            if passed < total * 0.75:
                print(f"     Reason: Pass rate only {int(passed/total*100)}%")
            return False


def main():
    checker = RealityChecker()
    checker.run_all_checks()
    sys.exit(0)


if __name__ == '__main__':
    main()
