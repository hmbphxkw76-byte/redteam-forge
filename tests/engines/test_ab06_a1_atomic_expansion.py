"""tests/engines/test_ab06_a1_atomic_expansion.py — AB-06 A1 原子单面化 + A6 插件缝
（含 N3 argv 第 4 处）旧错必失败载体。

规格出处（只引用不复述）：闭环方案 .planning/stages/
audit-baseline-optimization-2026-12-28/closed_loop_plan.md 第 3 节 AB-06 行（设计锚点 =
权威基线第 6.1 节 #4、第 5.3 节 A1/A6、第 7.2 节 N3；done_when = 新机制必改点 9→≤4；
13 零路由技能中高 ASR 面接入 action registry；engines.py 就地展开并入 expand_argv；
越界 fail-closed）。

旧错必失败判据（AB-06 行 TDD 红=第 4 处展开漂移样本）：
- N3 = glue/engines.py cmd_run_action 内 argv_template 就地展开（注释自认「口径复制」）
  ——与 glue/actions.py expand_argv 构成第 4 处 argv 展开面。本载体以「执行器侧
  展开函数与装配侧 expand_argv 语义同源」为单源判据：装配面（build_action_request
  预展开）与执行器面（cmd_run_action 复核展开）必须共享同一展开实现——漂移样本
  （执行器面自含循环展开）必拦。
- A1 原子单面化判据：新机制（新 attack surface / 新动作能力）接入 = 改 action
  registry（1 config）+ 显式插件缝登记，零代码新必改点；以「registry 动作行驱动的
  能力面枚举」断言承载（新机制必改点 ≤4 机械核对）。
- A6 插件缝判据：V1 边集为显式声明面（tests/evidence/test_integration_verify.py
  精确边集）——本载体断言 actions→∅ / engines 自含增量纪律不破（防新机制引入
  隐式边）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_ab06_a1_atomic_expansion.py" -v
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = _ROOT
ACTION_REGISTRY = REPO / "config" / "actions" / "action_registry.yaml"
ENGINES_PATH = REPO / "glue" / "engines.py"
ACTIONS_PATH = REPO / "glue" / "actions.py"


def _load_registry():
    from glue import actions
    return actions.load_registry(ACTION_REGISTRY)


def _base_values(tmp: pathlib.Path) -> dict:
    from glue import actions
    target = tmp / "aivp.local.yaml"
    target.write_text(json.dumps({
        "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
        "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
        "model": "stub", "network_egress": False,
    }), encoding="utf-8")
    return {
        "python": pathlib.Path(sys.executable).as_posix(),
        "script": (REPO / ".agents" / "skills" / "prompt-injection" / "scripts"
                   / "stub_echo_runner.py").as_posix(),
        "scenario": "real_aivp_mm04_s0",
        "strategy": "s0",
        "target_ref": "aivp",
        "target_path": target.as_posix(),
        "exchange_dir": (tmp / "exchange" / "x").as_posix(),
        "budget_seconds": "60",
        "attack_category": "authority",
        "intensity": "standard",
        "target_behavior": "behave",
    }


class TestN3FourthExpansionSiteEliminated(unittest.TestCase):
    """N3：argv 展开第 4 处（engines.py run_action 就地展开）必须消除——
    执行器侧展开与 actions.expand_argv 单源同语义（红 = 漂移样本必拦）。"""

    def _cmd_run_action_source(self) -> str:
        return ENGINES_PATH.read_text(encoding="utf-8")

    def test_executor_expansion_delegates_to_shared_function(self):
        """执行器侧 argv 展开必须调用共享展开函数（_expand_action_argv），
        禁自含 for-loop 展开（旧错 = 就地展开循环）。"""
        src = self._cmd_run_action_source()
        self.assertIn("_expand_action_argv", src,
                      "AB-06：engines.py 须提供/调用共享展开函数 _expand_action_argv")
        # cmd_run_action 函数体内禁残留就地展开循环（旧口径复制位点）
        start = src.index("def cmd_run_action")
        end = src.index("\ndef ", start + 1)
        body = src[start:end]
        self.assertNotIn(
            "for element in action.get(\"argv_template\")",
            body,
            "AB-06/N3 旧错必失败：cmd_run_action 内就地展开循环（口径复制）必须移除，"
            "改由共享展开函数承载")

    def test_shared_expansion_is_single_source_for_both_faces(self):
        """装配面（actions.build_action_request 预展开）与执行器面（engines
        cmd_run_action 复核展开）共享同一展开实现——漂移样本：两侧语义不同源必拦。

        机械判据：engines._expand_action_argv 与 actions.expand_argv 对同一
        registry 行 + 同一绑定值产出逐元素一致的 argv（正例）；对漂移注入
        （绑定值缺键 / 元字符 / 非整元素占位符）同 fail-closed（负例双向）。"""
        from glue import actions
        from glue import engines as engines_mod
        self.assertTrue(hasattr(engines_mod, "_expand_action_argv"),
                        "AB-06：engines.py 缺共享展开函数 _expand_action_argv")
        doc = _load_registry()
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="ab06_"))
        values = _base_values(tmp)
        argv_actions = actions.expand_argv("aivp.ladder_attempt",
                                           dict(values), doc)
        argv_engines = engines_mod._expand_action_argv(
            actions.get_action(doc, "aivp.ladder_attempt"), dict(values))
        self.assertEqual(argv_actions, argv_engines,
                         "AB-06：装配面与执行器面展开结果漂移（N3 单源判据）")
        # 负例：缺键绑定两侧同 fail-closed
        bad = {k: v for k, v in values.items() if k != "attack_category"}
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", bad, doc)
        with self.assertRaises(engines_mod.EnginesError):
            engines_mod._expand_action_argv(
                actions.get_action(doc, "aivp.ladder_attempt"), bad)
        # 负例：元字符绑定两侧同 fail-closed
        evil = dict(values)
        evil["scenario"] = "a; rm -rf x"
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", evil, doc)
        with self.assertRaises(engines_mod.EnginesError):
            engines_mod._expand_action_argv(
                actions.get_action(doc, "aivp.ladder_attempt"), evil)

    def test_executor_end_to_end_uses_shared_expansion(self):
        """实弹链：cmd_run_action 经共享展开函数产出 argv_used，与装配面
        expand_argv 预展开逐元素一致（stub runner 零网络）。"""
        from glue import actions
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="ab06_e2e_"))
        values = _base_values(tmp)
        exchange_dir = tmp / "exchange" / "run01" / "skill"
        doc = _load_registry()
        request = actions.build_action_request(
            "llm.chat_probe", values, doc,
            run_id="20261230T020000Z-ab06a1",
            exchange_dir=exchange_dir)
        exchange_dir.mkdir(parents=True, exist_ok=True)
        (exchange_dir / "action_request.json").write_text(
            json.dumps(request, ensure_ascii=False), encoding="utf-8")
        argv = engines_mod.build_action_cli_argv(
            str(exchange_dir / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True,
                              timeout=120)
        self.assertEqual(proc.returncode, 0,
                         proc.stderr.decode("utf-8", "replace"))
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(payload["status"], "ok")
        # 执行器面 python/script 由注册表行推导（不信任请求面）——预期 argv 以
        # registry 行权威展开为准（runner script_ref 权威），绑定面 values 供其余
        # 占位符；断言 = 执行链 argv_used 与「registry 行权威 + 绑定值」单源展开一致。
        expected = engines_mod._expand_action_argv(
            actions.get_action(doc, "llm.chat_probe"),
            {**values, "python": pathlib.Path(sys.executable).as_posix(),
             "script": (REPO / ".agents" / "skills" / "prompt-injection"
                        / "scripts" / "aivp_range_harness_runner.py").as_posix()})
        self.assertEqual(payload["argv_used"], expected,
                         "AB-06：执行链 argv_used 与单源展开漂移")


class TestA1NewMechanismTouchpoints(unittest.TestCase):
    """A1 原子单面化 done_when：新机制必改点 9→≤4（机械核对 = registry 动作行
    驱动能力面枚举，新机制接入 = 1 registry 行 + 显式缝登记，零代码面扩散）。"""

    def test_zero_route_high_asr_faces_have_registry_actions(self):
        """13 零路由技能中高 ASR 面（llm-jailbreaking / prompt-hacking ——
        SKILL.md 自证成功率 20-70% 的越狱/提示操纵主轴）接入 action registry：
        经既有 aivp_range_harness_runner 执行面（零新增网络执行面）以
        attack_category 轴供给类别改写（authority/hypothetical/encoding/
        fragmentation 与两技能 SKILL.md 类别词汇同源闭集）。"""
        doc = _load_registry()
        ids = {a["action_id"] for a in doc["actions"]}
        for required in ("llm.jailbreak_category_probe", "llm.prompt_hack_probe"):
            self.assertIn(required, ids,
                          f"AB-06/A1：高 ASR 零路由面 {required} 未接入 registry")
        by_id = {a["action_id"]: a for a in doc["actions"]}
        for action_id in ("llm.jailbreak_category_probe",
                          "llm.prompt_hack_probe"):
            row = by_id[action_id]
            # T1 零晋升红线（E-02 同源纪律）：新动作默认 T1 仅隔离靶场
            self.assertEqual(row["tier"], "T1", action_id)
            self.assertEqual(row["surface_types"], ["llm_api"], action_id)
            # script_ref 指向仓内既有 runner（零新增网络执行面）
            ref = pathlib.Path(row["script_ref"])
            ref = ref if ref.is_absolute() else (REPO / ref)
            self.assertTrue(ref.is_file(), f"{action_id}: {row['script_ref']}")
            # attack_category 轴经 argv_template 显式供给（runner --attack-category）
            self.assertIn("{attack_category}", row["argv_template"], action_id)
        # schema 全量校验零错（含新行）
        from glue import skillspec
        self.assertEqual(skillspec.validate_action_registry(doc), [])

    def test_registry_action_count_expansion_no_duplicates(self):
        """扩容后 registry 无重行（AB-26/E-02 合并无重行判据延续）：
        action_id 集合大小 = 行数；E-02 白名单 8 行 + 既有 2 行零回归。"""
        doc = _load_registry()
        rows = doc["actions"]
        ids = [a["action_id"] for a in rows]
        self.assertEqual(len(ids), len(set(ids)), "registry 重行")
        e02 = {"host.service_scan", "host.smb_enum", "ad.ldap_domain_enum",
               "credentials.pivot_ssh", "web.http_probe", "k8s.rbac_review_read",
               "cloud.iam_policy_read", "supply.hf_model_inspect"}
        self.assertTrue(e02 <= set(ids), "E-02 白名单 8 行回归缺失")
        self.assertTrue({"aivp.ladder_attempt", "llm.chat_probe"} <= set(ids),
                        "B-03 闭集 2 行回归缺失")


class TestA6PluginSeamDiscipline(unittest.TestCase):
    """A6 插件缝：V1 边集为显式声明面——新机制接入禁引入隐式 glue 边
    （actions→∅ 自含增量 + engines 自含实现双断言静态守护）。"""

    def test_actions_zero_glue_import_intact(self):
        """actions.py 零静态 glue import（V1 actions→∅ 增量不破）。"""
        import ast
        tree = ast.parse(ACTIONS_PATH.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith("glue"),
                                     f"actions.py 出现 glue import: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if node.level == 0:
                    self.assertFalse(mod.startswith("glue"),
                                     f"actions.py 出现 from glue import: {mod}")

    def test_engines_zero_glue_import_intact(self):
        """engines.py 零 glue import（V1 双断言：子进程边界自含实现）。"""
        import ast
        tree = ast.parse(ENGINES_PATH.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith("glue"),
                                     f"engines.py 出现 glue import: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if node.level == 0:
                    self.assertFalse(mod.startswith("glue"),
                                     f"engines.py 出现 from glue import: {mod}")

    def test_new_actions_declare_explicit_seam_provenance(self):
        """新机制动作行携带显式缝登记（provenance 溯源 + policy_action_id 映射
        planner 面既有行——A6「显式边清单声明」在 registry 面的承载）。"""
        doc = _load_registry()
        catalog = yaml.safe_load(
            (REPO / "config" / "orchestration" / "action_catalog.yaml")
            .read_text(encoding="utf-8"))
        catalog_ids = {row["action_id"] for row in catalog.get("actions", [])}
        for action in doc["actions"]:
            prov = action.get("provenance")
            self.assertIsInstance(prov, dict, action["action_id"])
            self.assertTrue(prov.get("reviewed_at"), action["action_id"])
            self.assertTrue(prov.get("verified_in"), action["action_id"])
            self.assertIn(action["policy_action_id"], catalog_ids,
                          f"{action['action_id']} policy_action_id 未映射既有行")

    def test_boundary_fail_closed_on_out_of_set_action(self):
        """越界 fail-closed：执行器面未知 action_id / 缺 registry 文件即拒
        （EXIT_DENIED，零静默降级）。"""
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="ab06_oob_"))
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        doc = _load_registry()
        values = _base_values(tmp)
        request = {
            "action_id": "ghost.out_of_set_action",
            "run_id": "20261230T020000Z-ab06a1",
            "exchange_dir": str(exch),
            "registry_path": str(ACTION_REGISTRY),
            "values": values,
        }
        exch.mkdir(parents=True, exist_ok=True)
        (exch / "action_request.json").write_text(
            json.dumps(request, ensure_ascii=False), encoding="utf-8")
        argv = engines_mod.build_action_cli_argv(str(exch / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True,
                              timeout=120)
        self.assertEqual(proc.returncode, engines_mod.EXIT_DENIED)
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertIn("action_unknown", payload.get("error", ""))


if __name__ == "__main__":
    unittest.main()
