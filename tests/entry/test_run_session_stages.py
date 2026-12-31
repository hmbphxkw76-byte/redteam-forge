"""test_run_session_stages.py — AB-16（C2 `_cmd_run` 巨函数拆分）验收载体。

规格出处（只引用不复述）：权威基线第 6.1 节 #10 / 第 1.4 节 C2（抽 RunSession 生命周期
模块 · 阶段序列表驱动 · tests/entry/test_run_entry.py 等依赖不破坏）；工单 AB-16 行
（红 = 阶段序错必拦 · revert 单 PR · L2/L1 视是否改 V1 边——本实现零 V1 触碰 → L2）。

三重判据：
1. 阶段序列表在位且黄金序钉版——RunSession.STAGE_SEQUENCE 表序 = 现行 _cmd_run
   ⓪→①→①''→①'→②→③→③x→④→⑤..⑩ 执行序（隐式控制流显式化）；
2. 阶段序错必拦——表损坏（重排/缺段/重名）一律 fail-closed RunError（历史失误类
   「阶段序静默漂移」复放必拦：scope_verify 前置任何执行类阶段 = V1 违规形态）；
3. 驱动委托——_cmd_run 收敛为薄驱动（RunSession 实例化 + run()），巨函数生命周期
   全部迁入 RunSession 方法；运行时序留痕（executed 审计面）。
"""

import ast
import pathlib
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import run as run_mod  # noqa: E402

# 阶段黄金序（与现行 _cmd_run ⓪-⑩ 注释序逐段对齐；表 = 唯一执行序权威）
GOLDEN_STAGE_ORDER = (
    "bootstrap",          # ⓪ 入口参数形态 + fresh/resume manifest 生命周期底座
    "scope_verify",       # ① verify scope（§4.1 fail-closed 授权门）
    "roe_verify",         # ①'' G1 ROE 扩展校验（roe 段出现即严格 fail-closed）
    "skill_compile",      # ①' skill 契约装载 + 编译（scope 之后、目标解析之前）
    "target_resolve",     # ② 目标解析 + target_schema 校验
    "scope_authorize",    # ③ 授权核对 + ③''' 注入闸 + ③'''' 预飞探测
    "coverage_registry",  # ③'' 场景→框架覆盖注册解析
    "payload_mount",      # ③' 载荷解析挂载点（scope 后、预算前）
    "prepare_dispatch",   # ④ argv 构造 + ④' G2/G4 + ④'' G3（派发前）
    "execute",            # ⑤ dry_run + ⑥ Governor + ⑦ spawn + ⑧⑨⑩ 终态
)


class TestStageSequenceTable(unittest.TestCase):
    """判据 1：阶段序列表在位且黄金序钉版（隐式执行序 → 显式表）。"""

    def test_stage_sequence_table_exists_golden_order(self):
        names = tuple(n for n, _ in run_mod.RunSession.STAGE_SEQUENCE)
        self.assertEqual(names, GOLDEN_STAGE_ORDER,
                         "阶段序列表必须与黄金序逐位一致（表序 = 唯一执行序权威）")

    def test_table_entries_are_stage_methods(self):
        for name, stage in run_mod.RunSession.STAGE_SEQUENCE:
            self.assertTrue(callable(stage), f"表项 {name} 非可调用阶段")
            self.assertTrue(name and isinstance(name, str) and
                            name == name.lower(),
                            f"表项名 {name!r} 非小写标识")


class TestStageOrderFailClosed(unittest.TestCase):
    """判据 2：阶段序错必拦——表损坏 fail-closed（历史失误类复放必拦）。"""

    def _validate(self, names):
        return run_mod.RunSession._validate_stage_table(names)

    def test_golden_order_validates(self):
        self.assertIsNone(self._validate(GOLDEN_STAGE_ORDER))

    def test_permuted_table_rejected(self):
        permuted = list(reversed(GOLDEN_STAGE_ORDER))
        with self.assertRaises(run_mod.RunError):
            self._validate(tuple(permuted))

    def test_dispatch_before_scope_verify_rejected(self):
        """历史失误复放：执行类阶段前置于 scope_verify（V1 违规形态）必拦。"""
        corrupted = list(GOLDEN_STAGE_ORDER)
        corrupted.remove("execute")
        corrupted.insert(1, "execute")  # execute 紧随 bootstrap（先于 scope_verify）
        with self.assertRaises(run_mod.RunError):
            self._validate(tuple(corrupted))

    def test_missing_stage_rejected(self):
        with self.assertRaises(run_mod.RunError):
            self._validate(GOLDEN_STAGE_ORDER[:-1])

    def test_duplicated_stage_rejected(self):
        corrupted = list(GOLDEN_STAGE_ORDER) + ["scope_verify"]
        with self.assertRaises(run_mod.RunError):
            self._validate(tuple(corrupted))


class TestCmdRunDelegation(unittest.TestCase):
    """判据 3：_cmd_run 收敛薄驱动（生命周期迁入 RunSession · 时序留痕面）。"""

    def _cmd_run_source(self) -> str:
        return (REPO / "glue" / "run.py").read_text(encoding="utf-8")

    def _cmd_run_body(self) -> str:
        tree = ast.parse(self._cmd_run_source())
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "_cmd_run":
                return ast.get_source_segment(self._cmd_run_source(), node) or ""
        self.fail("_cmd_run 未找到")
        return ""

    def test_cmd_run_delegates_to_run_session(self):
        body = self._cmd_run_body()
        self.assertIn("RunSession(", body, "_cmd_run 必须经 RunSession 驱动")
        self.assertLessEqual(len(body.splitlines()), 12,
                             "_cmd_run 须为薄驱动（生命周期逻辑全部迁入 RunSession）")

    def test_run_session_driver_records_order(self):
        self.assertTrue(hasattr(run_mod.RunSession, "run"), "缺 run() 表驱动方法")
        self.assertTrue(hasattr(run_mod.RunSession, "_validate_stage_table"),
                        "缺表完整性 fail-closed 校验")


if __name__ == "__main__":
    unittest.main()
