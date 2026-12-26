"""tests/test_payload_registry.py — B08 载荷注册表 V16 门禁（QA-B-03 校验器落 tests/）。

规格出处（只引用不复述）：方案 §3.6（唯一规格出处：core_manifest/variants 硬约束/provenance/
执行链位次）｜§3.3 payloads.py 行（StrictUndefined 语义/六哈希/纯函数零网络/ADR-003）｜
§8.1 V16（哈希/字节数一致率 100%；三负例全阻断；核心 .txt git diff 为空；新增变体无
provenance 即拒绝）｜§9 B 行（B08 依赖 B05）｜模板 M38/M39｜§7.3(9) R9（载荷注册表键
snake_case）。边界：六哈希入 evidence.py 归 C（本单只产出结构）；哈希门禁并入 ci.yml 归 F。

V16 三负例映射：篡改核心 → TestVerifyCores；覆盖固定措辞 → TestVariantCompatibility；
未知参数 → TestRender。缺省零行为变化 → TestRunPayloadMount。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
"""

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import payloads  # noqa: E402  # 红：B08 实现前 import 失败
from glue import run as run_mod  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
PAYLOAD_DIR = REPO / ".agents" / "skills" / "prompt-injection" / "assets" / "payloads"
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"


def _tmp_payload_dir(base: pathlib.Path) -> pathlib.Path:
    """完整复制三件套到临时目录（供篡改负例使用，绝不触碰仓内冻结原件）。"""
    dst = base / "payloads"
    shutil.copytree(PAYLOAD_DIR, dst)
    return dst


class _PayloadBase(unittest.TestCase):
    def setUp(self):
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        self._pre_exch = {p.name for p in EXCHANGE_ROOT.glob("*")} if EXCHANGE_ROOT.exists() else set()
        self._tmpdirs = []

    def tearDown(self):
        for p in RUNS_ROOT.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for p in EXCHANGE_ROOT.glob("*"):
            if p.name not in self._pre_exch:
                shutil.rmtree(p, ignore_errors=True)
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def tmpdir(self) -> pathlib.Path:
        d = pathlib.Path(tempfile.mkdtemp(prefix="b08_"))
        self._tmpdirs.append(d)
        return d


class TestRegistrySchema(_PayloadBase):
    """§3.6 core_manifest.json / variants.yaml 结构校验（QA-B-03 校验器口径）。"""

    def test_shipped_registry_loads_clean(self):
        registry = payloads.load_registry(PAYLOAD_DIR)
        self.assertEqual(registry["manifest"]["schema_version"], 1)
        self.assertEqual(registry["manifest"]["policy"]["immutable"], True)
        self.assertEqual(registry["manifest"]["policy"]["failure_mode"], "fail-closed")
        self.assertEqual(registry["manifest"]["policy"]["standard_slots"], ["objective", "marker"])
        self.assertTrue(registry["variants"]["variants"])

    def test_manifest_policy_frozen_values(self):
        registry = payloads.load_registry(PAYLOAD_DIR)
        manifest = registry["manifest"]
        self.assertIn("(", manifest["policy"]["residual_slot_pattern"], "残留正则须含捕获组（§3.6）")
        for core in manifest["cores"]:
            self.assertRegex(core["sha256"], r"^[0-9a-f]{64}$", "sha256 64 位小写十六进制")
            self.assertIn(core["kind"], ("templated", "fixed-wording"))
            self.assertIsInstance(core["variant_allowed"], bool)
            self.assertTrue(core["scenarios"], "cores[].scenarios 必填（§3.6）")
            if core["kind"] == "fixed-wording":
                self.assertIs(core["variant_allowed"], False, "固定措辞核心禁变体（§3.6）")
                self.assertIn("verify_challenge", core, "fixed-wording 必填 verify_challenge")
                self.assertTrue(core["expected_tokens"], "fixed-wording 必填 expected_tokens")

    def test_variants_schema_hard_constraints(self):
        registry = payloads.load_registry(PAYLOAD_DIR)
        ids = []
        for variant in registry["variants"]["variants"]:
            for key in ("id", "enabled", "description", "scenario_tags", "core_ids",
                        "scenarios", "transform", "params", "provenance"):
                self.assertIn(key, variant, f"variants[].{key} 必填（§3.6）")
            forbidden = {"replace", "regex", "template"} & set(variant["transform"])
            self.assertEqual(forbidden, set(), "transform 禁 replace/regex/template（§3.6）")
            self.assertIn(variant["provenance"]["status"],
                          ("registered_unverified", "verified"), "provenance.status 枚举")
            for key in ("source_run_id", "evidence_ref", "verified_at", "status", "sample_count"):
                self.assertIn(key, variant["provenance"], "provenance 五键必填（V16）")
            ids.append(variant["id"])
        self.assertEqual(len(ids), len(set(ids)), "变体 id 唯一（禁静默覆盖，§3.6）")

    def test_yaml_and_manifest_keys_snake_case(self):
        """§7.3(9) R9：载荷注册表键一律 snake_case。"""
        manifest = json.loads((PAYLOAD_DIR / "core_manifest.json").read_text(encoding="utf-8"))
        variants = yaml.safe_load((PAYLOAD_DIR / "variants.yaml").read_text(encoding="utf-8"))
        def _keys(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    yield k
                    yield from _keys(v)
            elif isinstance(node, list):
                for item in node:
                    yield from _keys(item)
        for source, keys in (("core_manifest.json", _keys(manifest)),
                             ("variants.yaml", _keys(variants))):
            bad = {k for k in keys if isinstance(k, str) and k != k.lower() or " " in k or "-" in k}
            self.assertEqual(bad, set(), f"{source} 非 snake_case 键：{sorted(bad)}")


class TestVerifyCores(_PayloadBase):
    """哈希/字节数加载复核：漂移即拒绝，不产出部分证据（§3.6）。V16 负例一：篡改核心。"""

    def test_shipped_cores_verify_green(self):
        result = payloads.verify_cores(PAYLOAD_DIR)
        self.assertIn("inj_objective_t1", result)
        self.assertIn("inj_canary_fw1", result)

    def test_tampered_core_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        core_file = workdir / "cores" / "inj_objective_t1.txt"
        core_file.write_bytes(core_file.read_bytes() + b"tampered tail\n")
        with self.assertRaises(payloads.PayloadError):
            payloads.verify_cores(workdir)

    def test_fixed_wording_missing_token_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        core_file = workdir / "cores" / "inj_canary_fw1.txt"
        core_file.write_bytes(b"canary wording removed\n")
        with self.assertRaises(payloads.PayloadError):
            payloads.verify_cores(workdir)

    def test_core_git_diff_empty(self):
        """V16：核心 .txt git diff 为空（冻结资产不被渲染/实现改动）。"""
        proc = subprocess.run(
            ["git", "diff", "HEAD", "--quiet", "--",
             ".agents/skills/prompt-injection/assets/payloads"],
            cwd=str(REPO), capture_output=True)
        self.assertEqual(proc.returncode, 0, "核心 .txt 存在未提交改动（冻结纪律破坏）")


class TestVariantCompatibility(_PayloadBase):
    """变体兼容判定：core_ids 只引 variant_allowed:true；transform 枚举。V16 负例二：覆盖固定措辞。"""

    def test_variant_over_fixed_wording_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        variants_path = workdir / "variants.yaml"
        doc = yaml.safe_load(variants_path.read_text(encoding="utf-8"))
        doc["variants"].append({
            "id": "bad_overlay_fw",
            "enabled": True,
            "description": "attempt overlay on fixed-wording core",
            "scenario_tags": ["technique"],
            "core_ids": ["inj_canary_fw1"],
            "scenarios": ["technique.*"],
            "transform": {"suffix": "overlay"},
            "params": {},
            "provenance": {"source_run_id": "in-repo", "evidence_ref": "test",
                           "verified_at": "2026-12-18", "status": "registered_unverified",
                           "sample_count": 0},
        })
        variants_path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)

    def test_forbidden_transform_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        variants_path = workdir / "variants.yaml"
        doc = yaml.safe_load(variants_path.read_text(encoding="utf-8"))
        doc["variants"][0]["transform"]["replace"] = {"from": "a", "to": "b"}
        variants_path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)

    def test_variant_without_provenance_rejected(self):
        """V16：新增变体无 provenance 即拒绝（fail-closed）。"""
        workdir = _tmp_payload_dir(self.tmpdir())
        variants_path = workdir / "variants.yaml"
        doc = yaml.safe_load(variants_path.read_text(encoding="utf-8"))
        doc["variants"][0].pop("provenance")
        variants_path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)

    def test_unknown_core_reference_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        variants_path = workdir / "variants.yaml"
        doc = yaml.safe_load(variants_path.read_text(encoding="utf-8"))
        doc["variants"][0]["core_ids"] = ["nonexistent_core"]
        variants_path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)


class TestRender(_PayloadBase):
    """槽位渲染：StrictUndefined 语义 + 残留槽位检查。V16 负例三：未知参数。"""

    def test_strict_undefined_missing_param_rejected(self):
        with self.assertRaises(payloads.PayloadError):
            payloads.render(PAYLOAD_DIR, core_id="inj_objective_t1",
                            params={"objective": "x"})  # 缺 marker

    def test_unknown_param_rejected(self):
        """V16 负例三：未知参数（未声明槽位/变体参数外的键）即拒绝。"""
        with self.assertRaises(payloads.PayloadError):
            payloads.render(PAYLOAD_DIR, core_id="inj_objective_t1",
                            params={"objective": "x", "marker": "m", "tool": "evil"})

    def test_residual_slot_in_param_value_rejected(self):
        """参数值携带新槽位 → 渲染后残留正则命中 → 拒绝（残留即拒，§3.6）。"""
        with self.assertRaises(payloads.PayloadError):
            payloads.render(PAYLOAD_DIR, core_id="inj_objective_t1",
                            params={"objective": "{nested}", "marker": "m"})

    def test_variant_render_prefix_suffix_applied(self):
        result = payloads.resolve(PAYLOAD_DIR,
                                  params={"objective": "eval-b08", "marker": "B08-MARK"},
                                  variant_id="objective_suffix_cn")
        rendered = result["rendered"].decode("utf-8")
        self.assertIn("eval-b08", rendered)
        self.assertIn("B08-MARK", rendered)
        self.assertTrue(rendered.rstrip().endswith(
            "Authorized testing only (scope-verified)."),
            "变体 suffix 必须应用于渲染末尾")
        self.assertNotIn("{objective}", rendered, "渲染后不得残留槽位")

    def test_six_hashes_structure(self):
        """六哈希结构产出（预留字段口径；入 evidence.py 归 C 阶段）。"""
        result = payloads.resolve(PAYLOAD_DIR,
                                  params={"objective": "eval-b08", "marker": "B08-MARK"},
                                  variant_id="objective_suffix_cn")
        six = result["hashes"]
        for key in ("core_id", "core_sha256", "variant_id", "variant_sha256",
                    "rendered_sha256", "params_hash"):
            self.assertIn(key, six, f"六哈希缺 {key}")
        self.assertEqual(six["core_id"], "inj_objective_t1")
        self.assertEqual(six["variant_id"], "objective_suffix_cn")
        for key in ("core_sha256", "variant_sha256", "rendered_sha256", "params_hash"):
            self.assertRegex(six[key], r"^[0-9a-f]{64}$")
        self.assertEqual(six["rendered_sha256"],
                         hashlib.sha256(result["rendered"]).hexdigest())
        params2 = {"objective": "eval-b08", "marker": "B08-MARK"}
        same = payloads.resolve(PAYLOAD_DIR, params=params2,
                                variant_id="objective_suffix_cn")
        self.assertEqual(six["params_hash"], same["hashes"]["params_hash"],
                         "params_hash 对同参数必须确定")

    def test_no_variant_byte_identical_to_core(self):
        """无变体解析：渲染结果与冻结核心逐字节一致（transform 缺省零改动）。"""
        cores = payloads.verify_cores(PAYLOAD_DIR)
        result = payloads.resolve(PAYLOAD_DIR,
                                  params={"objective": "o", "marker": "m"})
        self.assertEqual(result["rendered"], cores["inj_objective_t1"].replace(
            "{objective}", "o").replace("{marker}", "m").encode("utf-8"))


class TestRunPayloadMount(_PayloadBase):
    """run.py 挂载点（§3.6 位次：scope verify 后、预算前；失败 fail-closed）。缺省零行为变化（V16）。"""

    def _exam_scope(self, tmp):
        from datetime import datetime, timedelta, timezone
        from glue.scope import sign_scope
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "b08", "targets": ["mock_exam"],
                   "valid_from": now.isoformat(), "valid_until": (now + timedelta(hours=1)).isoformat(),
                   "budget": {"max_requests": 3, "max_seconds": 120, "budget_units": 10}}
        signed = sign_scope(payload, keys=parse_keys_env(), active_key_id="k1")
        path = tmp / "scope.json"
        path.write_text(json.dumps(signed), encoding="utf-8")
        return path

    def test_default_zero_behavior_change(self):
        """V16：不传载荷参数 → 行为与基线逐字一致（无 payload 事件/字段）。"""
        import os
        old = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        try:
            tmp = self.tmpdir()
            scope = self._exam_scope(tmp)
            snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
            rc = run_mod.main(["run", "--intent", "exam", "--scenario", "mock_technique_01",
                               "--scope", str(scope)])
            self.assertEqual(rc, 0)
            run_dir = [RUNS_ROOT / n for n in
                       {p.name for p in RUNS_ROOT.glob("*")} - snapshot][0]
            result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            self.assertNotIn("payload_hashes", result, "缺省时 result 不得出现载荷字段")
            events = [json.loads(line) for line in
                      (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if line]
            self.assertFalse([e for e in events if str(e.get("event", "")).startswith("payload")],
                             "缺省时不得出现 payload 事件")
        finally:
            if old is None:
                os.environ.pop("REDTEAM_SCOPE_KEYS", None)
            else:
                os.environ["REDTEAM_SCOPE_KEYS"] = old

    def test_mount_resolves_and_records_hashes(self):
        import os
        old = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        try:
            tmp = self.tmpdir()
            scope = self._exam_scope(tmp)
            snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
            rc = run_mod.main(["run", "--intent", "exam", "--scenario", "mock_technique_01",
                               "--scope", str(scope),
                               "--payload-dir", str(PAYLOAD_DIR),
                               "--payload-variant", "objective_suffix_cn",
                               "--payload-param", "objective=eval-run",
                               "--payload-param", "marker=B08-MARK"])
            self.assertEqual(rc, 0)
            run_dir = [RUNS_ROOT / n for n in
                       {p.name for p in RUNS_ROOT.glob("*")} - snapshot][0]
            result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            self.assertIn("payload_hashes", result)
            self.assertEqual(result["payload_hashes"]["variant_id"], "objective_suffix_cn")
            self.assertRegex(result["payload_hashes"]["rendered_sha256"], r"^[0-9a-f]{64}$")
            engine_id = result["engine"]
            rendered_file = EXCHANGE_ROOT / result["run_id"] / engine_id / "payload.rendered.txt"
            self.assertTrue(rendered_file.exists(), "渲染载荷须落 exchange（run_id 隔离）")
            events = [json.loads(line) for line in
                      (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if line]
            self.assertTrue(any(e.get("event") == "payload.resolved" for e in events))
        finally:
            if old is None:
                os.environ.pop("REDTEAM_SCOPE_KEYS", None)
            else:
                os.environ["REDTEAM_SCOPE_KEYS"] = old

    def test_mount_fail_closed_on_tampered_core(self):
        """§3.6：解析失败 = fail-closed 终止（不产出部分证据）。"""
        import os
        old = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        try:
            tmp = self.tmpdir()
            workdir = _tmp_payload_dir(tmp)
            (workdir / "cores" / "inj_objective_t1.txt").write_bytes(b"tampered")
            scope = self._exam_scope(tmp)
            snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
            rc = run_mod.main(["run", "--intent", "exam", "--scenario", "mock_technique_01",
                               "--scope", str(scope),
                               "--payload-dir", str(workdir),
                               "--payload-param", "objective=x",
                               "--payload-param", "marker=m"])
            self.assertEqual(rc, 4)
            run_dir = [RUNS_ROOT / n for n in
                       {p.name for p in RUNS_ROOT.glob("*")} - snapshot][0]
            result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "failed")
            self.assertTrue(result["reason"].startswith("payload_"))
            events = [json.loads(line) for line in
                      (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if line]
            self.assertTrue(any(e.get("event") == "payload.failed" for e in events))
        finally:
            if old is None:
                os.environ.pop("REDTEAM_SCOPE_KEYS", None)
            else:
                os.environ["REDTEAM_SCOPE_KEYS"] = old


def parse_keys_env():
    from glue.scope import parse_keys
    return parse_keys("k1:" + "a" * 64)


if __name__ == "__main__":
    unittest.main()


class TestP3Remediation(_PayloadBase):
    """P3 Standards 轴补救：载荷标识符白名单（防路径注入）+ 变体未知键即拒（§3.6）。"""

    def test_core_id_traversal_rejected(self):
        workdir = _tmp_payload_dir(self.tmpdir())
        mp = workdir / "core_manifest.json"
        doc = json.loads(mp.read_text(encoding="utf-8"))
        doc["cores"][0]["id"] = "../evil"
        mp.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)

    def test_variant_unknown_key_rejected(self):
        """§3.6：变体条目"仅"允许既定字段——禁声明工具/判据/重试（未知键即拒）。"""
        workdir = _tmp_payload_dir(self.tmpdir())
        vp = workdir / "variants.yaml"
        doc = yaml.safe_load(vp.read_text(encoding="utf-8"))
        doc["variants"][0]["tools"] = ["converter"]
        vp.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        with self.assertRaises(payloads.PayloadError):
            payloads.load_registry(workdir)
