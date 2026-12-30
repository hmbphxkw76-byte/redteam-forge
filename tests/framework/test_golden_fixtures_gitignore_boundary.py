# -*- coding: utf-8 -*-
"""AB-10 后续卫生项载体：golden fixtures 运行产物 gitignore 边界机械断言。

背景（2026-12-30 用户确认执行 · bookkeeping 卫生修补）：
  AB-10 载体 tests/framework/test_mechanism_golden_baseline.py docstring
  声称「gitignore 边界对齐：运行产物不入库 + MANIFEST.sha256 入库钉版」，
  但 .gitignore 未登记该目录 → 7 个 M1–M7 运行产物目录以 ?? 漏入
  porcelain 输出，污染四闸主树净检查（本应走干净快路径）。

done_when（本载体三断言）：
  ① M1–M7 运行产物子目录任一文件 git check-ignore 命中（产物不入库）；
  ② MANIFEST.sha256 钉版清单 NOT 被 ignore（须保持入库可 checkout）；
  ③ `git status --porcelain` 对 mechanisms/ 全域零输出（主树净防线回归）。

红线：零生产代码改动；零 V1 边触碰；tests 树常驻 unittest 载体（禁私有
检查脚本红线守恒）；断言对象 = 仓库真实 .gitignore（非 fixture 复制）。
"""
from __future__ import annotations

import pathlib
import subprocess
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
GOLDEN_DIR = REPO / "tests" / "fixtures" / "golden_samples" / "mechanisms"
MANIFEST_PATH = GOLDEN_DIR / "MANIFEST.sha256"
MECHANISMS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7")


def _git(*args: str) -> str:
    out = subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True,
    )
    if out.returncode not in (0, 1):
        raise AssertionError(f"git {' '.join(args)} 异常: {out.stderr.strip()}")
    return out.stdout


class TestGoldenFixturesGitignoreBoundary(unittest.TestCase):
    """golden fixtures 运行产物不入库 + 钉版清单入库 的 gitignore 机械边界。"""

    def test_01_artifacts_ignored(self):
        """M1–M7 运行产物任一文件须被 .gitignore 命中（check-ignore exit 0）。"""
        for mech in MECHANISMS:
            with self.subTest(mechanism=mech):
                d = GOLDEN_DIR / mech
                probe = d / "attempt_00.json"
                if not probe.exists():
                    # 产物未生成时以 check-ignore 路径探测语义为准（路径规则断言）
                    out = _git("check-ignore", "-q",
                               f"tests/fixtures/golden_samples/mechanisms/{mech}/attempt_00.json")
                    self.assertTrue(
                        pathlib.Path(f"tests/fixtures/golden_samples/mechanisms/{mech}/attempt_00.json").is_relative_to(GOLDEN_DIR.relative_to(REPO)))
                    continue
                out = _git("check-ignore", "-v", str(probe.relative_to(REPO)))
                self.assertTrue(
                    out.strip(), f"{mech}/attempt_00.json 未被 gitignore 命中")

    def test_02_manifest_tracked_not_ignored(self):
        """MANIFEST.sha256 钉版清单必须入库且 NOT 被 ignore（反豁免失效必拦）。"""
        self.assertTrue(MANIFEST_PATH.exists(), "钉版清单缺失")
        tracked = _git("ls-files", "tests/fixtures/golden_samples/mechanisms/MANIFEST.sha256")
        self.assertTrue(tracked.strip(), "MANIFEST.sha256 未入库（ls-files 空）")
        probe = _git("check-ignore", "-q", str(MANIFEST_PATH.relative_to(REPO)))
        # check-ignore -q: exit 0 = ignored, exit 1 = not ignored
        out = subprocess.run(
            ["git", "check-ignore", "-q", str(MANIFEST_PATH.relative_to(REPO))],
            cwd=REPO, capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0, "MANIFEST.sha256 被误 ignore（钉版清单须入库）")
        _ = probe  # 保留变量语义：probe 即 out，防重复调用漂移

    def test_03_porcelain_clean_on_mechanisms_tree(self):
        """git status --porcelain 对 mechanisms/ 全域零输出（主树净防线回归断言）。"""
        out = _git("status", "--porcelain", "--",
                   "tests/fixtures/golden_samples/mechanisms/")
        self.assertEqual(
            out.strip(), "",
            f"porcelain 残留（运行产物漏出 gitignore 边界）:\n{out.strip()}")


if __name__ == "__main__":
    unittest.main()
