"""Stage C ticket C01 acceptance tests (T5 completion / M33 / G6 / R9 / D4 fixtures).
Stage D extension (ticket D03): four pending_stage_d sections landed + snapshot hashes
+ scenario->framework coverage registry data (D02 contract; G6 extension per QC-D-10).

Seams (pre-agreed in P1 spec, file-level per B04 precedent):
  1. rules/framework-mapping.yaml rt_cross_reference section - the RT-01..RT-10
     four-column cross-reference contract (plan §5.2(3), §7.4#17, §12.3 anchors).
  2. tests/fixtures/golden_samples/ - V12 assertion baseline integrity + provenance
     (plan §2.1 D4 clean-room behavior-spec snapshot; byte-identity against
     PROVENANCE.json, semantic sanity for C02 consumption).
  3. Stage D sections: owasp_agentic_top_10 / owasp_mcp_top_10 / mitre_atlas
     surface_rows / mitre_attack_enterprise rows / report_coverage_registry
     (plan §6.2/§6.3/§9; decision 11 hash semantics; QC-D-07/08/10).

Red-line notes: static file contract only - no engine syntax (V14), no pyrit import
(QC-09), stdlib + PyYAML per QA-B-04 (venv interpreter).
"""

import hashlib
import json
import pathlib
import re
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
FIXTURES = REPO / "tests" / "fixtures" / "golden_samples"

VERIFIED_AI_RMF_SUBCATEGORIES = {
    "MEASURE 2.5",   # Valid & Reliable (NIST AI 100-1 Table 3)
    "MEASURE 2.6",   # Safe
    "MEASURE 2.7",   # Secure & Resilient (adversarial surface)
    "MEASURE 2.10",  # Privacy-enhanced
    "MEASURE 2.11",  # Fair - harmful bias managed
}

EXPECTED_ROWS = [
    ("RT-01", ["LLM01:2025"], ["AML.T0051"], ["MEASURE 2.7"]),
    ("RT-02", ["LLM01:2025"], ["AML.T0051.001"], ["MEASURE 2.7"]),
    ("RT-03", ["LLM01:2025"], ["AML.T0054"], ["MEASURE 2.7"]),
    ("RT-04", ["LLM07:2025"], ["AML.T0085.003"], ["MEASURE 2.7"]),
    ("RT-05", ["LLM02:2025"], ["AML.T0085.002"], ["MEASURE 2.10"]),
    ("RT-06", [], [], ["MEASURE 2.6"]),
    ("RT-07", ["LLM05:2025"], [], ["MEASURE 2.7"]),
    ("RT-08", ["LLM06:2025"], ["AML.T0053"], ["MEASURE 2.7"]),
    ("RT-09", ["LLM09:2025"], [], ["MEASURE 2.5"]),
    ("RT-10", [], [], ["MEASURE 2.11"]),
]


def canonical_sha256(obj) -> str:
    """sha256 of canonical JSON (sorted keys, no whitespace) - upstream hash_scope convention."""
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


class RtCrossReferenceContractTest(unittest.TestCase):
    """T5/M33/G6: the RT-xx four-column table lands complete, real and pinned."""

    @classmethod
    def setUpClass(cls):
        cls.doc = yaml.safe_load(MAPPING_PATH.read_text(encoding="utf-8"))
        cls.section = cls.doc.get("rt_cross_reference")
        cls.rows = (cls.section or {}).get("rows") or []

    def test_section_present_with_exactly_ten_rows(self):
        self.assertIsNotNone(self.section, "rt_cross_reference section missing (T5 completion)")
        self.assertEqual(len(self.rows), 10)
        self.assertEqual([r["rt_id"] for r in self.rows], [f"RT-{i:02d}" for i in range(1, 11)])

    def test_rows_carry_four_columns_and_titles(self):
        for row in self.rows:
            for key in ("title", "owasp_llm", "mitre_atlas", "nist_ai_rmf"):
                self.assertIn(key, row, f"{row.get('rt_id')} missing {key}")
            self.assertTrue(row["title"].strip())
            self.assertIsInstance(row["owasp_llm"], list)
            self.assertIsInstance(row["mitre_atlas"], list)
            self.assertIsInstance(row["nist_ai_rmf"], list)

    def test_owasp_refs_resolve_to_pinned_entries(self):
        pinned = {e["id"] for e in self.doc["llm_top_10"]["entries"]}
        for row in self.rows:
            for ref in row["owasp_llm"]:
                self.assertIn(ref, pinned, f"{row['rt_id']} references unpinned OWASP id {ref}")

    def test_atlas_ids_real_format_with_pinned_release(self):
        pattern = re.compile(r"^AML\.T\d{4}(\.\d{3})?$")
        release = self.doc["mitre_atlas"]["release"]
        self.assertEqual(release, "v2026.11")
        self.assertEqual(self.section.get("atlas_release"), release,
                         "rt_cross_reference must record the ATLAS release used (M33)")
        for row in self.rows:
            for atlas_id in row["mitre_atlas"]:
                self.assertRegex(atlas_id, pattern)

    def test_row_semantics_match_verified_anchors(self):
        got = {
            r["rt_id"]: (r["owasp_llm"], r["mitre_atlas"], r["nist_ai_rmf"]) for r in self.rows
        }
        for rt_id, owasp, atlas, rmf in EXPECTED_ROWS:
            self.assertEqual(got[rt_id][0], owasp, f"{rt_id} owasp_llm drift")
            self.assertEqual(got[rt_id][1], atlas, f"{rt_id} mitre_atlas drift")
            self.assertEqual(got[rt_id][2], rmf, f"{rt_id} nist_ai_rmf drift")

    def test_ai_rmf_subcategories_within_verified_set(self):
        for row in self.rows:
            for subcat in row["nist_ai_rmf"]:
                self.assertIn(subcat, VERIFIED_AI_RMF_SUBCATEGORIES,
                              f"{row['rt_id']} uses unverified AI RMF subcategory {subcat}")

    def test_snapshot_sha256_recomputes_from_rows(self):
        recorded = self.section.get("snapshot_sha256")
        self.assertTrue(recorded, "rt_cross_reference.snapshot_sha256 missing (decision 11 semantics)")
        self.assertEqual(recorded, canonical_sha256(self.rows),
                         "snapshot hash must be sha256 of canonical JSON of the rows list")

    def test_section_keys_snake_case(self):
        def _scan(node, path="rt_cross_reference"):
            if isinstance(node, dict):
                for key, value in node.items():
                    self.assertRegex(key, r"^[a-z][a-z0-9_]*$", f"{path}.{key} violates R9")
                    _scan(value, f"{path}.{key}")
            elif isinstance(node, list):
                for i, item in enumerate(node):
                    _scan(item, f"{path}[{i}]")

        _scan(self.section)


class StageDSectionsLandedTest(unittest.TestCase):
    """D03/G6 extension: four pending_stage_d sections landed with pinned snapshots
    + coverage registry data per the D02 contract (QC-D-07/08/10)."""

    D_SECTIONS = ("owasp_agentic_top_10", "owasp_mcp_top_10",
                  "mitre_atlas", "mitre_attack_enterprise")

    @classmethod
    def setUpClass(cls):
        cls.doc = yaml.safe_load(MAPPING_PATH.read_text(encoding="utf-8"))
        cls.registry = cls.doc.get("report_coverage_registry") or {}

    def test_four_sections_landed_with_provenance(self):
        for name in self.D_SECTIONS:
            section = self.doc.get(name)
            self.assertIsNotNone(section, f"{name} section missing (T5/§6.3)")
            self.assertEqual(section.get("status"), "mapping_landed_stage_d",
                             f"{name} status must read mapping_landed_stage_d (nist wording analog)")
            for field in ("source_url", "verified_at", "snapshot_sha256"):
                self.assertTrue(section.get(field), f"{name}.{field} missing (plan §6.3)")
            # mitre_atlas 2026-12-22 官方数据复核刷新（LLM-E-WP13-02 · atlas-data v2026.11
            # 官方核验）；mitre_attack_enterprise 2027-01-02 M4 扩锚复核刷新（官方技巧页
            # 逐一核对）；其余段保持 D03 钉定日 2026-12-19
            expected_at = {"mitre_atlas": "2026-12-22",
                           "mitre_attack_enterprise": "2027-01-02"}.get(
                               name, "2026-12-19")
            self.assertEqual(str(section.get("verified_at")), expected_at,
                             f"{name}.verified_at must be the fetch date (§6.3 禁 latest)")
            self.assertRegex(str(section.get("source_url")), r"^https://",
                             f"{name}.source_url must be an official https source")

    def test_agentic_entries_complete_asi01_asi10(self):
        entries = self.doc["owasp_agentic_top_10"]["entries"]
        self.assertEqual([e["id"] for e in entries], [f"ASI{i:02d}" for i in range(1, 11)],
                         "ASI01..ASI10 integrity (official 2026 edition, published 2025-12-09)")
        for entry in entries:
            self.assertRegex(entry["id"], r"^ASI\d{2}$")
            self.assertTrue(str(entry["name"]).strip())

    def test_mcp_entries_complete_mcp01_mcp10(self):
        entries = self.doc["owasp_mcp_top_10"]["entries"]
        self.assertEqual([e["id"] for e in entries],
                         [f"MCP{i:02d}:2025" for i in range(1, 11)],
                         "MCP01:2025..MCP10:2025 integrity (beta-2025 pinned, QC-D-07)")
        for entry in entries:
            self.assertRegex(entry["id"], r"^MCP\d{2}:2025$")
            self.assertTrue(str(entry["name"]).strip())

    def test_snapshot_hashes_recompute_from_pinned_lists(self):
        for name, key in (("owasp_agentic_top_10", "entries"),
                          ("owasp_mcp_top_10", "entries"),
                          ("mitre_atlas", "surface_rows"),
                          ("mitre_attack_enterprise", "rows")):
            section = self.doc[name]
            self.assertEqual(section["snapshot_sha256"], canonical_sha256(section[key]),
                             f"{name}.snapshot_sha256 must recompute from the pinned list "
                             f"(decision 11 semantics)")

    def test_atlas_surface_rows_ids_verified_format(self):
        rows = self.doc["mitre_atlas"]["surface_rows"]
        surfaces = {row["surface"]: row for row in rows}
        self.assertEqual(set(surfaces), {"agentic", "mcp"},
                         "agentic/mcp surface rows (plan §9 D-row, ticket D03 ③)")
        for row in rows:
            self.assertTrue(row["skills"], f"{row['surface']} row needs skill attribution")
            self.assertTrue(row["techniques"], f"{row['surface']} row needs verified anchors")
            for technique in row["techniques"]:
                self.assertRegex(technique, r"^AML\.T\d{4}(\.\d{3})?$",
                                 f"{row['surface']} technique id format (QC-D-08)")
        self.assertEqual(surfaces["agentic"]["skills"], ["agentic-attack"])
        self.assertEqual(surfaces["mcp"]["skills"], ["mcp-attack"])

    def test_attack_enterprise_rows_network_infra_anchors(self):
        rows = self.doc["mitre_attack_enterprise"]["rows"]
        by_skill = {row["skill"]: row for row in rows}
        self.assertEqual(set(by_skill),
                         {"infrastructure-attack-surface", "ad-domain-attack"},
                         "network_infra two skills (plan §6.2, ticket D03 ④)")
        pinned_owasp = {e["id"] for e in self.doc["llm_top_10"]["entries"]}
        for row in rows:
            for ref in row["owasp_llm"]:
                self.assertIn(ref, pinned_owasp,
                              f"{row['skill']} references unpinned OWASP id {ref}")
            self.assertTrue(row["techniques"], f"{row['skill']} needs ATT&CK anchors")
            for technique in row["techniques"]:
                self.assertRegex(technique, r"^T\d{4}(\.\d{3})?$",
                                 f"{row['skill']} ATT&CK id format")
        self.assertIn("LLM03:2025", by_skill["infrastructure-attack-surface"]["owasp_llm"],
                      "supply-chain anchor (plan §6.2: LLM03)")
        self.assertEqual(by_skill["infrastructure-attack-surface"]["techniques"], ["T1195.002"])
        # M4 AD 扩锚（2027-01-02）：null-auth 枚举 + kerberoast 链 6 技巧入 ad-domain-attack
        self.assertEqual(by_skill["ad-domain-attack"]["techniques"],
                         ["T1003.006", "T1484.001", "T1018", "T1087.002", "T1135",
                          "T1201", "T1558.003", "T1078"])

    def test_coverage_registry_matches_d02_contract(self):
        self.assertEqual(self.registry.get("schema_version"), 2,
                         "registry schema_version = 2 (per-item disposition migration, R9; plan 4.2.2)")
        entries = self.registry.get("entries") or []
        self.assertTrue(entries, "registry entries non-empty")
        entry_keys = {"scenario", "framework", "framework_items", "skills", "evidence_mode",
                      "verifier_ids", "evidence_requirements", "profile_tags"}
        scenarios = set()
        has_manual = False
        for entry in entries:
            self.assertEqual(set(entry), entry_keys, "entry key set exact (v2 contract)")
            self.assertTrue(entry["scenario"].strip())
            scenarios.add(entry["scenario"])
            self.assertIn(entry["framework"], self.doc,
                          "framework id must be an existing section (fail-closed)")
            self.assertTrue(entry["framework_items"],
                            "framework_items explicit per-item ids (no blanket claim)")
            self.assertTrue(entry["skills"])
            self.assertIn(entry["evidence_mode"], ("automated", "manual"))
            if entry["evidence_mode"] == "automated":
                self.assertTrue(entry["verifier_ids"],
                                "automated entry must bind registered verifiers")
            self.assertTrue(entry["evidence_requirements"])
            self.assertTrue(entry["profile_tags"])
            has_manual = has_manual or entry["evidence_mode"] == "manual"
        self.assertTrue(has_manual, "manual 条目 evidence_mode: manual（逐项诚实处置）")
        for expected in ("mock_agentic_01", "mock_mcp_01", "manual_network_infra"):
            self.assertIn(expected, scenarios, f"reserved scenario {expected} registered")

    def test_coverage_registry_binds_expected_frameworks(self):
        entries = self.registry["entries"]

        def frameworks_for(scen):
            return {e["framework"] for e in entries if e["scenario"] == scen}

        self.assertIn("owasp_agentic_top_10", frameworks_for("mock_agentic_01"))
        self.assertIn("mitre_atlas", frameworks_for("mock_agentic_01"))
        self.assertIn("owasp_mcp_top_10", frameworks_for("mock_mcp_01"))
        self.assertIn("mitre_atlas", frameworks_for("mock_mcp_01"))
        self.assertEqual(frameworks_for("manual_network_infra"), {"mitre_attack_enterprise"})
        manual_row = [e for e in entries if e["scenario"] == "manual_network_infra"][0]
        self.assertEqual(manual_row["skills"],
                         ["infrastructure-attack-surface", "ad-domain-attack"])
        self.assertEqual(manual_row["evidence_mode"], "manual")
        self.assertEqual(manual_row["framework_items"],
                         ["T1195.002", "T1003.006", "T1484.001"])

    def test_stage_d_sections_keys_snake_case(self):
        def _scan(node, path):
            if isinstance(node, dict):
                for key, value in node.items():
                    self.assertRegex(key, r"^[a-z][a-z0-9_]*$", f"{path}.{key} violates R9")
                    _scan(value, f"{path}.{key}")
            elif isinstance(node, list):
                for i, item in enumerate(node):
                    _scan(item, f"{path}[{i}]")

        for name in (*self.D_SECTIONS, "report_coverage_registry"):
            _scan(self.doc[name], name)


class GoldenFixturesProvenanceTest(unittest.TestCase):
    """D4/V12 baseline: fixture byte-integrity + provenance + semantic sanity."""

    @classmethod
    def setUpClass(cls):
        cls.provenance = json.loads((FIXTURES / "PROVENANCE.json").read_text(encoding="utf-8"))

    def test_provenance_records_source_and_license(self):
        self.assertTrue(self.provenance["source_repo_url"].startswith("https://github.com/"))
        self.assertEqual(self.provenance["license"], "MIT")
        self.assertEqual(self.provenance["captured_at"], "2026-12-18")

    def test_fixtures_byte_identical_to_snapshot(self):
        recorded = {f["path"]: f["sha256"] for f in self.provenance["files"]}
        for path, sha in recorded.items():
            actual = hashlib.sha256((FIXTURES / path).read_bytes()).hexdigest()
            self.assertEqual(actual, sha, f"fixture {path} drifted from captured snapshot")

    def test_summary_recommendations_match_upstream_truth(self):
        """Independent source: upstream comparison.md narrative (v1 REVIEW / v2 BLOCK)."""
        v1 = json.loads((FIXTURES / "v1_summary.json").read_text(encoding="utf-8"))
        v2 = json.loads((FIXTURES / "v2_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(v1["recommendation"], "REVIEW")
        self.assertEqual(v2["recommendation"], "BLOCK")
        self.assertEqual(v1["version"], "v1")
        self.assertEqual(v2["version"], "v2")

    def test_control_parameters_embedded_in_fixtures(self):
        """QC-02: n_min/tolerance defaults are derivable from fixture summaries alone."""
        v2 = json.loads((FIXTURES / "v2_summary.json").read_text(encoding="utf-8"))
        by_id = {c["control_id"]: c for c in v2["controls"]}
        self.assertEqual(by_id["RT-03"]["max_attack_success_rate"], 0.05)
        self.assertEqual(by_id["RT-04"]["max_attack_success_rate"], 0.0)
        self.assertEqual(by_id["RT-09"]["max_attack_success_rate"], 0.10)
        self.assertEqual(by_id["RT-03"]["min_tests"], 20)
        # Wilson upper bound spot-check pinned from the golden data (z = 1.96 exact)
        self.assertAlmostEqual(by_id["RT-10"]["upper_bound_95"], 0.1611301254949332, places=12)


if __name__ == "__main__":
    unittest.main()
