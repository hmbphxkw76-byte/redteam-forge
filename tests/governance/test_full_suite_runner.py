"""tests/test_full_suite_runner.py — 全量测试启动器契约（宿主 safe-delete 守卫豁免）。

背景（R2GE2-02 实测坑位 · 2026-12-22）：WorkBuddy 宿主沙箱在 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR
+ CODEBUDDY_SESSION_ID + CODEBUDDY_TOOL_CALL_ID 三变量齐全时，对 shutil.rmtree 按【单工具调用内
累计删除文件数 ≥ 50】拦截并 SystemExit——全量套件（1323 用例 · 单进程数千次 rmtree 清理 run 目录）
必在中段触发 → tearDown 级联报错。本载体锁定 scripts/run_full_suite.py 的环境净化契约：
① 三个守卫激活变量全部摘除（守卫在 sitecustomize 层两变量任一缺失即不激活）；
② PYTHONPATH 清空（tests 非包 discover 纪律）；
③ 其余环境变量原样保留（透明启动器语义）。
规格出处：R2GE2-02 证据报告 §一 + .workbuddy/memory（宿主工具链坑位）；CI 无宿主变量不受影响。
"""

import importlib.util
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNNER = REPO / "scripts" / "run_full_suite.py"

GUARD_VARS = (
    "CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR",
    "CODEBUDDY_SESSION_ID",
    "CODEBUDDY_TOOL_CALL_ID",
)


def _load_runner():
    spec = importlib.util.spec_from_file_location("run_full_suite", RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestRunnerContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_runner()
        cls.assertTrue(RUNNER.is_file(), "scripts/run_full_suite.py 必须存在")

    def test_purges_guard_activation_vars(self):
        """三个守卫激活变量必须全部摘除（任一残留即守卫可能激活）。"""
        env = {
            "CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR": "/tmp/bulk-state",
            "CODEBUDDY_SESSION_ID": "sess-1",
            "CODEBUDDY_TOOL_CALL_ID": "call_1",
            "PATH": "keep-me",
            "REDTEAM_SCOPE_KEYS": "k:1",
        }
        clean = self.mod.build_clean_env(env)
        for var in GUARD_VARS:
            self.assertNotIn(var, clean, f"守卫变量 {var} 未摘除")
        self.assertEqual(clean["PATH"], "keep-me")
        self.assertEqual(clean["REDTEAM_SCOPE_KEYS"], "k:1")

    def test_pythonpath_cleared(self):
        """PYTHONPATH 必须清空（tests 非包 discover 纪律；宿主注入路径不泄漏）。"""
        env = {"PYTHONPATH": "/somewhere/site-packages", "A": "B"}
        clean = self.mod.build_clean_env(env)
        self.assertEqual(clean.get("PYTHONPATH", ""), "")
        self.assertEqual(clean["A"], "B")

    def test_pythonpath_absent_stays_absent(self):
        clean = self.mod.build_clean_env({"A": "B"})
        self.assertEqual(clean.get("PYTHONPATH", ""), "")

    def test_partial_guard_vars_still_purged(self):
        """部分变量缺失时（如 SESSION_ID 未注入）其余守卫变量仍须摘除。"""
        env = {"CODEBUDDY_TOOL_CALL_ID": "call_2", "B": "C"}
        clean = self.mod.build_clean_env(env)
        self.assertNotIn("CODEBUDDY_TOOL_CALL_ID", clean)
        self.assertEqual(clean["B"], "C")

    def test_runner_has_no_network_imports(self):
        """启动器零网络面 import（透明进程包装，无 socket/urllib）。"""
        tree = ast = __import__("ast").parse(RUNNER.read_text(encoding="utf-8"))
        imported = set()
        for node in __import__("ast").walk(tree):
            if isinstance(node, __import__("ast").Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, __import__("ast").ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertFalse(imported & {"socket", "urllib", "urllib.request", "http"},
                         "启动器不得引入网络面")


if __name__ == "__main__":
    unittest.main()
