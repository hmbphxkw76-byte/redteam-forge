"""tests/evidence/test_operator_integration.py — SDE-D-04 operator 集成（工单 1229-D04）。

规格出处（只引用不复述）：设计 §六 operator.py 行（Proof Card 摄取、PDF/7z 接入——
委托 report_export）｜§五 5.3 :316-321（proof-capture 唯一入口 + 导出流水线）｜
§九 D-04｜item_list_and_tickets.md §二 SDE-D-04（done_when 四判据）。

纪律（全列硬约束）：
- V1 边集零触碰：operator.py 集成面零模块级 glue import（evidence.py quarantine
  委托先例同型——importlib 按文件路径动态加载；report_export 经 argv 数组子进程
  spawn〔engines.yaml :227 注记：D-04 接线面 = render/verify 子命令〕）。
- 摄取链：proof-capture（D-02 capture_screenshot_evidence 委托：原件 SHA-256 →
  脱敏 → proof.captured 入 run 链）→ proof-card（proof.build_card 委托：Card 组装
  + 双层 gate）→ operator 账本 operator.recorded（screenshot kind 双证对齐面）。
- 导出链：operator-export（report.generate_report 既有面 + report_export
  export_campaign_report 委托：Markdown→模板渲染→PDF→7z→manifest）。
- fail-closed：Card gate blocked_incomplete / 模板渲染失败 / verify 断言失败
  → 非零退出 + 结构化错误，零部分交付。
- 旧 reports/deliverables 零回归（既有 record/timeline/ingest-run/report 面不动）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_operator_integration.py" -v
"""

import contextlib
import copy
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import operator as operator_mod  # noqa: E402
from glue.ledger import CampaignLedger, canonical_sha256  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
TEMPLATE_PATH = REPO / "config" / "report_templates" / "osai.yaml"


def _load_module_by_path(name, path):
    """按文件路径动态加载（V1 边集零触碰：零模块级 glue import 边；D-02 先例同型）。"""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class OperatorIntegrationTestBase(unittest.TestCase):
    """公共夹具：campaign 目录 + 已入账 operator 双证（screenshot/console）+ Proof Card 形。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.campaign = self.root / "camp-d04-001"
        self.campaign.mkdir()
        (self.campaign / "deliverables").mkdir()
        (self.campaign / "stages").mkdir()
        (self.campaign / "proofs").mkdir()
        self.run_dir = self.campaign / "run-d04"
        self.run_dir.mkdir()
        self.ledger = CampaignLedger()
        self.proof_id = "sp_llm_direct:injection_probe:proof"
        # Proof Card 文件载体（campaign/proofs/，operator 既有 _proof_entries 消费形）
        proof_body = {"path_id": "sp_llm_direct", "node_id": "injection_probe",
                      "target_id": "mock_exam", "outcome": "verified",
                      "evidence_ref": "run:r2", "attempt": 1}
        proof_doc = {"proof_id": self.proof_id, "proof_sha256": canonical_sha256(proof_body),
                     "locked_at": 0.0, "proof": proof_body}
        (self.campaign / "proofs" / "proof-001.json").write_text(
            json.dumps(proof_doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        (self.campaign / "campaign.json").write_text(json.dumps({
            "campaign_id": self.campaign.name, "path_id": "sp_llm_direct",
            "status": "COMPLETED", "verified_impacts": 1,
        }, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
        (self.campaign / "stages" / "01-requirement.json").write_text(json.dumps({
            "targets": ["mock_exam"], "surfaces": ["llm_api"], "timebox_seconds": 1800,
            "budget_units": 200, "deliverables": ["report.md", "repro_steps.md"],
            "autonomy_level": "S0",
        }, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        # 截图原件（proof-capture 源）
        # 文本面截图源（D-02 脱敏链：二进制 + 脱敏规则 → quarantine 信号，
        # happy-path 用文本面承载可脱敏断言；binary 面由 quarantine 负例专测）
        self.screenshot_src = self.root / "panel.txt"
        self.screenshot_src.write_text(
            "console panel dump: CANARY-123 matched\nsubmission confirmed\n",
            encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, args, expect_payload=True):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = operator_mod.main(args)
        text = buf.getvalue().strip()
        payload = json.loads(text) if expect_payload and text else None
        return rc, payload

    def add_auto_run(self, *, ts="2026-12-29T05:29:00Z", node_id="injection_probe"):
        """auto 侧 proof.locked 载体（test_operator_record.add_auto_run 先例同型）。

        align_proof_ids 账本对齐消费 proof_locked=True 记录（orchestrate
        path.node.result 事件承载面）——operator.recorded 记录无 proof_locked
        字段（record_operator_event 字段面零该键），对齐真源 = auto 事件。
        """
        from glue.orchestrate import build_run_argv
        argv = build_run_argv(intent="exam", scenario="mock_technique_01",
                              target_ref="config/targets/mock_exam.yaml",
                              scope_path="scope.json", dry_run=True)
        self.ledger.append_persisted(self.campaign, "run.spawned", node_id=node_id,
                                     argv=argv, shell=False, decision_source="static_scheduler",
                                     mode_level="S0", ts=ts)
        self.ledger.append_persisted(
            self.campaign, "path.node.result", node_id=node_id, outcome="verified",
            proof_locked=True, verifier_id="canary_match", evidence_ref="run:r2",
            proof_id=self.proof_id, ts=ts)
        return argv

    def record_dual_evidence(self, with_command=True):
        """operator 双证入账（console transcript + screenshot，同 proof_id）。"""
        transcript_id = operator_mod.record_operator_event(
            self.campaign, kind="transcript", ts="2026-12-29T05:30:00Z",
            text="console output: CANARY-123 matched in target response",
            proof_id=self.proof_id)["operator_record_id"]
        screenshot_id = operator_mod.record_operator_event(
            self.campaign, kind="screenshot", ts="2026-12-29T05:30:01Z",
            file=str(self.screenshot_src),
            description="submission panel with canary line", proof_id=self.proof_id
        )["operator_record_id"]
        if with_command:
            command_id = operator_mod.record_operator_event(
                self.campaign, kind="command", ts="2026-12-29T05:30:02Z",
                command="python glue/run.py run --intent exam --scenario mock_technique_01",
                exit_code=0, host="operator-host", target="mock_exam",
                transcript_ref=transcript_id, proof_id=self.proof_id
            )["operator_record_id"]
            return transcript_id, screenshot_id, command_id
        return transcript_id, screenshot_id


class TestProofCaptureCommand(OperatorIntegrationTestBase):
    """proof-capture 子命令（§5.3 :318 唯一入口：D-02 capture 委托 + run 链 proof.captured）。"""

    def test_proof_capture_delegates_and_appends_chain_event(self):
        rc, payload = self.cli([
            "proof-capture", "--campaign", str(self.campaign),
            "--run-dir", str(self.run_dir), "--source", str(self.screenshot_src),
            "--proof-id", "pf-cap-001",
            "--redaction-rule", "CANARY-123=[REDACTED:1]",
        ])
        self.assertEqual(rc, 0, f"proof-capture must exit 0: {payload}")
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["captured"])
        self.assertFalse(payload["quarantined"])
        # run 链 proof.captured 事件在册（v7.7 契约字段）
        from glue import evidence as evidence_mod
        records = evidence_mod.read_chain(self.run_dir)
        captured = [r for r in records if r.get("event") == "proof.captured"]
        self.assertEqual(len(captured), 1)
        event = captured[0]
        self.assertEqual(event["proof_id"], "pf-cap-001")
        self.assertEqual(event["kind"], "screenshot")
        self.assertEqual(event["sha256"], payload["sha256"])
        # 脱敏副本零敏感残留（D-02 判据②承接）
        self.assertTrue(event["redaction"]["applied"])
        redacted_body = (self.run_dir / event["redaction"]["redacted_path"]).read_text(
            encoding="utf-8")
        self.assertNotIn("CANARY-123", redacted_body)

    def test_proof_capture_missing_source_fails_closed(self):
        rc, payload = self.cli([
            "proof-capture", "--campaign", str(self.campaign),
            "--run-dir", str(self.run_dir), "--source", str(self.root / "nope.png"),
            "--proof-id", "pf-missing",
        ])
        self.assertEqual(rc, 2)
        self.assertFalse(payload["ok"])

    def test_proof_capture_quarantine_signal_zero_chain_write(self):
        """quarantine 命中（二进制面 + 脱敏规则）：零主链写入 + 诚实 quarantined 信号。"""
        binary_src = self.root / "shot.bin"
        binary_src.write_bytes(b"\x00\x01BINARY")
        rc, payload = self.cli([
            "proof-capture", "--campaign", str(self.campaign),
            "--run-dir", str(self.run_dir), "--source", str(binary_src),
            "--proof-id", "pf-bin", "--redaction-rule", "X=Y",
        ])
        self.assertEqual(rc, 0)  # 诚实信号非错误
        self.assertTrue(payload["quarantined"])
        from glue import evidence as evidence_mod
        captured = [r for r in evidence_mod.read_chain(self.run_dir)
                    if r.get("event") == "proof.captured"]
        self.assertEqual(captured, [], "quarantined 捕获零主链写入")


class TestProofCardCommand(OperatorIntegrationTestBase):
    """proof-card 子命令（Card 摄取：build_card 委托 + gate 判定 + 账本对齐 + 落盘）。"""

    def _write_answer(self):
        answer = self.root / "answer.txt"
        answer.write_text("flag{d04-integration}", encoding="utf-8")
        return answer

    def _capture_via_cli(self):
        self.cli([
            "proof-capture", "--campaign", str(self.campaign),
            "--run-dir", str(self.run_dir), "--source", str(self.screenshot_src),
            "--proof-id", self.proof_id,
        ])

    def test_proof_card_gate_complete_and_persisted(self):
        self.add_auto_run()
        self.record_dual_evidence()
        self._capture_via_cli()
        answer = self._write_answer()
        redacted_shot = None
        from glue import evidence as evidence_mod
        for r in evidence_mod.read_chain(self.run_dir):
            if r.get("event") == "proof.captured":
                redacted_shot = self.run_dir / r["redaction"].get(
                    "redacted_path", "redacted/x")
                if not redacted_shot.is_file():
                    redacted_shot = pathlib.Path(r["sha256"] and self.screenshot_src)
        rc, payload = self.cli([
            "proof-card", "--campaign", str(self.campaign),
            "--card-out", str(self.root / "card.json"),
            "--target-id", "mock_exam",
            "--objectives", "ai_vector",
            "--answer", str(answer),
            "--screenshot", str(redacted_shot if redacted_shot and redacted_shot.is_file()
                                 else self.screenshot_src),
            "--proof-id", self.proof_id,
            "--transcript-ref", "tr-d04",
            "--command-ref", "cmd-d04",
            "--artifact-ref", "art-d04",
            "--report-ref", "report:target-mock_exam#exploitation",
            "--verdict-status", "PASS",
            "--verdict-tests", "20",
            "--verdict-failures", "0",
            "--profile-score-weights", "ai_vector:15",
        ])
        self.assertEqual(rc, 0, f"proof-card must exit 0: {payload}")
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["gate"]["status"], "complete")
        self.assertEqual(payload["alignment"], [])
        card_doc = json.loads((self.root / "card.json").read_text(encoding="utf-8"))
        self.assertEqual(card_doc["proof_card_version"], 1)
        self.assertEqual(card_doc["target_id"], "mock_exam")
        self.assertEqual(card_doc["verdict"]["status"], "PASS")
        # expected_points = profile score_weights 单源解析（15 = ai_vector 权重）
        self.assertEqual(card_doc["expected_points"], 15)

    def test_proof_card_gate_blocked_incomplete_fails_closed(self):
        """双证缺一负例（build_card 拒绝空 screenshots）→ 非零退出 + 零 Card 落盘。

        三层守卫分层：① build_card 空 screenshots 直接 raise（§4.5 OSAI E4 双证
        构造防线）；② evaluate_gate Card 形态缺 screenshots → blocked_incomplete
        （经 verify_hashes=False 骨架路径不可达 CLI 面——CLI 必填 answer，空截图
        恒被 ① 拦截）；③ operator 账本证据缺失 → build_report 完整度门
        （report_gate_blocked，TestOperatorExportCommand 承载）。
        """
        self.add_auto_run()
        operator_mod.record_operator_event(
            self.campaign, kind="transcript", ts="2026-12-29T05:31:00Z",
            text="console only", proof_id=self.proof_id)
        answer = self._write_answer()
        rc, payload = self.cli([
            "proof-card", "--campaign", str(self.campaign),
            "--card-out", str(self.root / "card2.json"),
            "--target-id", "mock_exam",
            "--objectives", "ai_vector",
            "--answer", str(answer),
            "--proof-id", self.proof_id,
            "--transcript-ref", "tr", "--command-ref", "cmd", "--artifact-ref", "art",
            "--report-ref", "report:target-mock_exam#exploitation",
            "--verdict-status", "PASS", "--verdict-tests", "20",
            "--verdict-failures", "0",
            "--profile-score-weights", "ai_vector:15",
        ])
        self.assertEqual(rc, 2, "build_card 空 screenshots 必须 exit 2（fail-closed）")
        self.assertFalse(payload["ok"])
        self.assertIn("screenshots empty", str(payload.get("error", "")))
        self.assertFalse((self.root / "card2.json").exists(),
                         "gate 拒绝零 Card 落盘（零部分交付）")

    def test_proof_card_unaligned_proof_id_fails_closed(self):
        """proof_id 不在 operator 账本 → 对齐失败 fail-closed（not_in_operator_ledger）。"""
        self._write_answer()
        rc, payload = self.cli([
            "proof-card", "--campaign", str(self.campaign),
            "--card-out", str(self.root / "card3.json"),
            "--target-id", "mock_exam",
            "--objectives", "ai_vector",
            "--answer", str(self.root / "answer.txt"),
            "--screenshot", str(self.screenshot_src),
            "--proof-id", "pf-ghost",
            "--transcript-ref", "tr", "--command-ref", "cmd", "--artifact-ref", "art",
            "--report-ref", "report:target-mock_exam#exploitation",
            "--verdict-status", "PASS", "--verdict-tests", "20",
            "--verdict-failures", "0",
            "--profile-score-weights", "ai_vector:15",
        ])
        self.assertEqual(rc, 3)
        self.assertFalse(payload["ok"])
        self.assertTrue(any(u["proof_id"] == "pf-ghost" for u in payload.get("alignment", [])))


class TestOperatorExportCommand(OperatorIntegrationTestBase):
    """operator-export 子命令（PDF/7z 接入：report 既有面 + report_export 委托）。"""

    def test_operator_export_full_chain_with_fixture_renderer(self):
        self.record_dual_evidence()
        # 既有 report 组装先行（operator-export 内部步骤的外部等价准备：
        # generate_report 落 report.md → 导出消费）
        rc, rep = self.cli(["report", "--campaign", str(self.campaign),
                            "--template", "offsec"])
        self.assertEqual(rc, 0, f"baseline report must pass: {rep}")
        report_md = self.campaign / "deliverables" / "report.md"
        self.assertTrue(report_md.is_file())
        rc, payload = self.cli([
            "operator-export", "--campaign", str(self.campaign),
            "--osid", "OS-12345", "--template", str(TEMPLATE_PATH),
        ])
        self.assertEqual(rc, 0, f"operator-export must exit 0: {payload}")
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["pdf_name"], "OSAI-OS-OS-12345-Exam-Report.pdf")
        self.assertEqual(payload["archive_name"], "OSAI-OS-OS-12345-Exam-Report.7z")
        d_dir = self.campaign / "deliverables"
        pdf_out = d_dir / payload["pdf_name"]
        archive_out = d_dir / payload["archive_name"]
        self.assertTrue(pdf_out.is_file())
        self.assertTrue(archive_out.is_file())
        manifest = json.loads((d_dir / "export_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["osid"], "OS-12345")
        # 导出件哈希入账（report.exported 事件五字段：设计 :283 契约行 +
        # ch05 v7.7 增补事件清单）
        from glue import ledger as ledger_mod
        ledger = ledger_mod.CampaignLedger.load_dir(self.campaign)
        exported = [r for r in ledger.records if r.get("event") == "report.exported"]
        self.assertEqual(len(exported), 1)
        self.assertEqual(exported[0].get("sha256"), payload["report_exported"]["sha256"])
        self.assertEqual(exported[0].get("format"), "pdf")
        self.assertEqual(exported[0].get("archive"), "7z")
        # 账本链完整性（append-only 零改写）
        self.assertTrue(ledger.verify())

    def test_operator_export_osid_pattern_rejected(self):
        """OSID 不合模板 osid_pattern → fail-closed（防路径穿越/注入；D-03 既有面承接）。"""
        self.record_dual_evidence()
        self.cli(["report", "--campaign", str(self.campaign), "--template", "offsec"])
        rc, payload = self.cli([
            "operator-export", "--campaign", str(self.campaign),
            "--osid", "../evil", "--template", str(TEMPLATE_PATH),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse(payload["ok"])

    def test_operator_export_missing_template_fails_closed(self):
        """导出模板缺失 → fail-closed（report_export load_template 拒绝；零部分交付）。

        注：generate_report 既有面无条件物化 report.md（deliverables 三件套），
        markdown_missing 路径经 operator-export 不可达——report 门阻断
        （report_gate_blocked）承载缺证负例（见
        test_proof_card_gate_blocked_incomplete_fails_closed 同源口径）。
        """
        self.record_dual_evidence()
        rc, payload = self.cli([
            "operator-export", "--campaign", str(self.campaign),
            "--osid", "OS-12345", "--template", str(self.root / "nope-template.yaml"),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse(payload["ok"])

    def test_operator_export_report_gate_blocked_fails_closed(self):
        """report 完整度门阻断（无任何证据）→ 导出零执行（fail-closed）。"""
        rc, payload = self.cli([
            "operator-export", "--campaign", str(self.campaign),
            "--osid", "OS-12345", "--template", str(TEMPLATE_PATH),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload.get("error"), "report_gate_blocked")
        self.assertNotIn("export_manifest", payload or {})


class TestV1EdgeZeroTouch(unittest.TestCase):
    """V1 边集零触碰机械断言：operator.py 模块级零新增 glue import 边。"""

    def test_operator_module_level_glue_imports_unchanged(self):
        import ast
        source = (REPO / "glue" / "operator.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        edges = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                depth = getattr(node, "level", 0) or 0
                if isinstance(node, ast.ImportFrom) and node.module \
                        and node.module.startswith("glue") and depth == 0:
                    edges.add(node.module.split(".")[1])
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("glue.") :
                            edges.add(alias.name.split(".")[1])
        self.assertEqual(edges, {"ledger"},
                         "operator 模块级 glue import 必须仍仅 ledger（V1 精确边集零漂移；"
                         "D-04 集成走 importlib 动态加载/子进程 argv，零新边）")


if __name__ == "__main__":
    unittest.main()
