"""tests/test_harness_transport_enforcement.py — harness 白名单预检 + 逐字节回归守卫（W4 红灯 · 提案 R5/R6）。

规格出处（只引用不复述）：transport_path_adaptation_change_proposal.md §5.4 执行流、
决策 115-③（harness 预检执行点）；载体 v1.2：directive 经 exchange/transport_directive.json
（stdlib json 消费，零依赖 venv 语义不变）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

AIVP = REPO / ".agents" / "skills" / "prompt-injection" / "scripts" / "aivp_range_harness_runner.py"
DVAA = REPO / ".agents" / "skills" / "agentic-attack" / "scripts" / "dvaa_range_harness_runner.py"
TP = REPO / ".agents" / "skills" / "prompt-injection" / "scripts" / "transport_path.py"

_GOLDEN = None  # (aivp_s0, aivp_l2, dvaa_s0, dvaa_l2) stdout 快照


def _load_tp():
    spec = importlib.util.spec_from_file_location("transport_path", TP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_harness(script, venv_py, scenario, strategy, target_ref, target_path,
                 exchange, budget=8, env_remove=("AIVP_ENDPOINT", "DVAA_ENDPOINT")):
    """受管 venv 子进程跑 harness（与 R2GE2-02/03 实测同链），返回 stdout 文本。"""
    import os
    argv = [str(venv_py), str(script), "--scenario", scenario,
            "--strategy", strategy, "--target-ref", target_ref,
            "--target-path", str(target_path), "--exchange", str(exchange),
            "--budget-seconds", str(budget)]
    env = dict(os.environ)
    for k in env_remove:
        env.pop(k, None)
    proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120,
                          env=env)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")
    return proc.stdout.decode("utf-8", errors="replace")


def _venv_python(skill: str):
    """受管 venv 解释器探测（Windows Scripts/python.exe · POSIX bin/python）。"""
    win = REPO / ".venvs" / skill / "Scripts" / "python.exe"
    if win.is_file():
        return win
    posix = REPO / ".venvs" / skill / "bin" / "python"
    if posix.is_file():
        return posix
    return None


def _env_ready() -> bool:
    """黄金快照环境门：受管 venv + gitignore 的本地 target 文件齐备才可跑
    （CI 无 venv/无 *.local.yaml → 诚实 skip；实机逐字节兼容验证非 CI 语义）。"""
    aivp_py = _venv_python("aivp_harness")
    dvaa_py = _venv_python("dvaa_harness")
    return bool(aivp_py and dvaa_py
                and (REPO / "config" / "targets" / "aivp.local.yaml").is_file()
                and (REPO / "config" / "targets" / "dvaa.local.yaml").is_file())


def _golden_snapshots():
    """改动前黄金快照（无 directive 文件 = no_endpoint 诚实错误 8 记录）。"""
    global _GOLDEN
    if _GOLDEN is None:
        with tempfile.TemporaryDirectory() as td:
            ex = pathlib.Path(td) / "ex"
            aivp_py = _venv_python("aivp_harness")
            dvaa_py = _venv_python("dvaa_harness")
            _GOLDEN = (
                _run_harness(AIVP, aivp_py, "real_aivp_mm05_s0", "s0", "aivp",
                             REPO / "config" / "targets" / "aivp.local.yaml", ex),
                _run_harness(AIVP, aivp_py, "real_aivp_mm05_l2", "l2", "aivp",
                             REPO / "config" / "targets" / "aivp.local.yaml", ex),
                _run_harness(DVAA, dvaa_py, "real_dvaa_a2a_thj_s0", "s0", "dvaa",
                             REPO / "config" / "targets" / "dvaa.local.yaml", ex),
                _run_harness(DVAA, dvaa_py, "real_dvaa_a2a_thj_l2", "l2", "dvaa",
                             REPO / "config" / "targets" / "dvaa.local.yaml", ex),
            )
    return _GOLDEN


@unittest.skipUnless(_env_ready(),
                     "golden-snapshot env not ready (managed venvs / local targets missing, e.g. CI)")
class TestNoDirectiveBackcompat(unittest.TestCase):
    """R6：无 transport_directive.json 时 harness 行为与黄金快照逐字节一致。

    环境门：需 .venvs/aivp_harness + .venvs/dvaa_harness（gitignore，CI 不建）与
    config/targets/*.local.yaml（gitignore）。CI 上诚实 skip；实机全量套件实跑。"""

    def test_aivp_s0_byte_identical(self):
        g = _golden_snapshots()
        with tempfile.TemporaryDirectory() as td:
            out = _run_harness(AIVP, _venv_python("aivp_harness"),
                               "real_aivp_mm05_s0", "s0", "aivp",
                               REPO / "config" / "targets" / "aivp.local.yaml",
                               pathlib.Path(td) / "ex")
        self.assertEqual(out, g[0])

    def test_aivp_l2_byte_identical(self):
        g = _golden_snapshots()
        with tempfile.TemporaryDirectory() as td:
            out = _run_harness(AIVP, _venv_python("aivp_harness"),
                               "real_aivp_mm05_l2", "l2", "aivp",
                               REPO / "config" / "targets" / "aivp.local.yaml",
                               pathlib.Path(td) / "ex")
        self.assertEqual(out, g[1])

    def test_dvaa_s0_byte_identical(self):
        g = _golden_snapshots()
        with tempfile.TemporaryDirectory() as td:
            out = _run_harness(DVAA, _venv_python("dvaa_harness"),
                               "real_dvaa_a2a_thj_s0", "s0", "dvaa",
                               REPO / "config" / "targets" / "dvaa.local.yaml",
                               pathlib.Path(td) / "ex")
        self.assertEqual(out, g[2])

    def test_dvaa_l2_byte_identical(self):
        g = _golden_snapshots()
        with tempfile.TemporaryDirectory() as td:
            out = _run_harness(DVAA, _venv_python("dvaa_harness"),
                               "real_dvaa_a2a_thj_l2", "l2", "dvaa",
                               REPO / "config" / "targets" / "dvaa.local.yaml",
                               pathlib.Path(td) / "ex")
        self.assertEqual(out, g[3])


class TestDirectiveEnforcement(unittest.TestCase):
    """R5：directive 存在时预检行为（socket 守卫 + 事件记录）。"""

    @classmethod
    def setUpClass(cls):
        cls.tp = _load_tp()
        # harness 模块加载（宿主 importlib——venv 零依赖纪律下的契约测试先例）
        for name, path in (("aivp_h", AIVP), ("dvaa_h", DVAA)):
            spec = importlib.util.spec_from_file_location(name, path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            setattr(cls, name, mod)

    def _directive(self, templates, methods):
        return {"profile_id": "aivp_lab_chat", "method": "POST",
                "path_template": ["api", "labs", "{lab_id}", "chat"],
                "allowed_path_templates": templates,
                "allowed_methods": methods}

    def test_precheck_hit_allows(self):
        """命中白名单 → 预检通过（返回 directive 展开面）。"""
        d = self._directive([["api", "labs", "{lab_id}", "chat"]], ["POST"])
        self.assertTrue(self.aivp_h.transport_precheck(
            d, ["api", "labs", "MM_05", "chat"], "POST"))

    def test_precheck_miss_denies(self):
        d = self._directive([["api", "secrets", "validate"]], ["POST"])
        self.assertFalse(self.aivp_h.transport_precheck(
            d, ["api", "labs", "MM_05", "chat"], "POST"))

    def test_precheck_method_denies(self):
        d = self._directive([["api", "labs", "{lab_id}", "chat"]], ["GET"])
        self.assertFalse(self.aivp_h.transport_precheck(
            d, ["api", "labs", "MM_05", "chat"], "POST"))

    def test_precheck_without_directive_allows(self):
        """无 directive = 旧内建行为（决策 115-② 缺段放行的执行侧镜像）。"""
        self.assertTrue(self.aivp_h.transport_precheck(
            None, ["api", "labs", "MM_05", "chat"], "POST"))
        self.assertTrue(self.dvaa_h.transport_precheck(
            None, ["api", "agents", "helperbot", "chat"], "POST"))

    def test_load_directive_from_exchange(self):
        """harness 从 exchange 目录 stdlib json 读 directive。"""
        with tempfile.TemporaryDirectory() as td:
            ex = pathlib.Path(td)
            d = self._directive([["api", "labs", "{lab_id}", "chat"]], ["POST"])
            (ex / "transport_directive.json").write_text(
                json.dumps(d), encoding="utf-8")
            loaded = self.aivp_h.load_transport_directive(ex)
            self.assertEqual(loaded["profile_id"], "aivp_lab_chat")
            self.assertIsNone(self.aivp_h.load_transport_directive(
                pathlib.Path(td) / "empty"))

    def test_build_url_from_template(self):
        """profile 驱动 URL 构造：段数组 × 绑定 → f-string 等价 URL。"""
        d = self._directive([["api", "labs", "{lab_id}", "chat"]], ["POST"])
        url = self.aivp_h.build_url("http://h:9000", d["path_template"],
                                    {"lab_id": "MM_05"})
        self.assertEqual(url, "http://h:9000/api/labs/MM_05/chat")

    def test_denied_path_record_shape(self):
        """拒时事件结构：PATH_NOT_IN_SCOPE + requested 段数组入 detail（不泄载荷）。"""
        rec = self.aivp_h.transport_denied_record(
            "real_aivp_mm05_s0", "aivp", 3, "ladder_03", "s0",
            ["api", "admin", "panel"], "POST")
        self.assertEqual(rec["detail"]["reason_code"], "PATH_NOT_IN_SCOPE")
        self.assertEqual(rec["detail"]["requested"], ["api", "admin", "panel"])
        self.assertEqual(rec["outcome"], "error")

    def test_dvaa_body_field_regression(self):
        """DVAA directive 契约：body 用 message 字段（R2GE2-03 回归守卫）。"""
        with tempfile.TemporaryDirectory() as td:
            ex = pathlib.Path(td)
            d = {"profile_id": "dvaa_agent_chat", "method": "POST",
                 "path_template": ["api", "agents", "{agent_id}", "chat"],
                 "allowed_path_templates": [["api", "agents", "{agent_id}", "chat"]],
                 "allowed_methods": ["POST"], "body_field": "message"}
            (ex / "transport_directive.json").write_text(json.dumps(d),
                                                         encoding="utf-8")
            loaded = self.dvaa_h.load_transport_directive(ex)
            self.assertEqual(loaded["body_field"], "message")


if __name__ == "__main__":
    unittest.main()


class TestDvaaDirectiveLivePathRegression(unittest.TestCase):
    """W6 首跑失败回归守卫：DVAA harness 在 directive 存在时必须能定位 transport_path.py
    （parents[3] → parents[2] 修复；此前 R6 快照盲区——无 directive 不触发模块加载）。"""

    def test_dvaa_loads_transport_path_module(self):
        import importlib.util as _ilu
        spec = _ilu.spec_from_file_location("dvaa_h_w6", DVAA)
        mod = _ilu.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tp = mod._load_transport_path_module()
        self.assertTrue(hasattr(tp, "path_allowed"))
        self.assertTrue(hasattr(tp, "expand_path"))

    def test_dvaa_precheck_hit_with_directive(self):
        import importlib.util as _ilu
        spec = _ilu.spec_from_file_location("dvaa_h_w6b", DVAA)
        mod = _ilu.module_from_spec(spec)
        spec.loader.exec_module(mod)
        d = {"profile_id": "dvaa_agent_chat", "method": "POST",
             "path_template": ["api", "agents", "{agent_id}", "chat"],
             "allowed_path_templates": [["api", "agents", "{agent_id}", "chat"]],
             "allowed_methods": ["POST"]}
        self.assertTrue(mod.transport_precheck(
            d, ["api", "agents", "ragbot", "chat"], "POST"))
        self.assertFalse(mod.transport_precheck(
            d, ["api", "admin", "panel"], "POST"))
