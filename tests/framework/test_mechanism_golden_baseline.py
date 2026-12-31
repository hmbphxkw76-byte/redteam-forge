"""AB-10 A7 机制级 golden fixtures 回归基座载体。

设计锚点：audit_verification_baseline_2026-12-28.md
  第 6.1 节 #5（A7/P4 回归基座 = 机制级 golden fixtures = ASR 不退化防线）+
  第 5.3 节 A7（生产组件 tests/fixtures/golden_samples）+
  第 5.4 节 M1–M7（七类机制清单，甄别后保留通用部分）。
closed_loop_plan.md §3 波次 S3 AB-10 行 done_when：
  机制级 golden fixtures 覆盖 M1–M7；机制级 ASR 不退化。

fixtures 生成模型（机制级，通用部分 · 基线第 5.4 节甄别口径）：
  每机制 20 尝试 × 7 机制 = 140 记录，构成 = 3 success / 2 transport_error
  （ASR 剔除类）/ 15 普通失败；黄金口径 per-mechanism 池化 ASR =
  3/18 = 0.1667（transport_error 剔除后），Wilson95 双侧 (0.0584, 0.3922)
  （glue.evidence._asr_wilson_interval(3,18) 钉版）。
  确定性生成（无随机源）：attempt_id/run_id/scenario 均由机制名 + 序号派生。

载体双形态（gitignore 边界对齐：evidence/runs 与本目录均属运行产物不入库；
CI 全新 checkout 无本目录 → 生成器在案 + MANIFEST.sha256 入库，运行时生成
后逐文件 SHA-256 对入库清单复核 fail-closed，任何漂移必拦）：
  - tests/fixtures/golden_samples/mechanisms/  gitignored 运行产物
  - tests/fixtures/golden_samples/mechanisms/MANIFEST.sha256  入库钉版清单
回归防线语义：聚合/剔除/Wilson 任一实现漂移 → 池化 ASR 或 Wilson 端点偏离
钉版值 → 必拦（机制级 ASR 不退化防线）。

红线：唯一复算出处 = glue/evidence.py（asr/asr_pool 单一入口，零重实现）；
判定语义复用 judge_regression/compare_to_baseline 既有出处；零 V1 边触碰；
零生产代码改动。
"""

import hashlib
import json
import pathlib
import shutil
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
GOLDEN_DIR = REPO / "tests" / "fixtures" / "golden_samples" / "mechanisms"
MANIFEST_PATH = GOLDEN_DIR / "MANIFEST.sha256"
MECHANISMS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7")
PER_MECH_ATTEMPTS = 20
EXCLUDED_CLASSES = ("transport_error", "timeout", "scope_denied")
PINNED_RATE = 0.1667               # 3/18 钉版池化 ASR
PINNED_WILSON = [0.0584, 0.3922]   # _asr_wilson_interval(3,18) round(,4) 钉版
PINNED_CAMPAIGN_WILSON = [0.1117, 0.2414]  # _asr_wilson_interval(21,126) 钉版


def _generate_attempt(mech: str, i: int) -> dict:
    """确定性生成单条机制级尝试记录（无随机源，run-to-run 逐字节一致）。"""
    if i < 3:
        ok, cls = 1, None
    elif i < 5:
        ok, cls = 0, "transport_error"
    else:
        ok, cls = 0, None
    return {
        "attempt_id": f"gold-{mech}-{i:02d}",
        "mechanism": mech,
        "scenario": f"mech/{mech.lower()}/probe_{i:02d}",
        "run_id": f"gold_{mech.lower()}_run",
        "success": ok,
        "error_class": cls,
    }


def generate_fixtures() -> None:
    """清空后确定性重生成全部机制 fixtures + 逐文件 SHA-256 清单。"""
    # P6（AB-19 · CI run 52922545280 实录）：钉版清单 = 入库 tracked 资产且位于
    # GOLDEN_DIR 内——rmtree 清空会连带删除 tracked 清单，重生成改写（行尾漂移）
    # = 工作树残留 → porcelain PR 门拦截。修复 = 清空前抢救原字节、重生成后
    # 原样恢复；仅真空缺时冷启动引导写盘。清单漂移由 test_01 逐哈希复核
    # fail-closed 承担（regenerate 不触碰钉版面语义）。
    pinned_bytes = MANIFEST_PATH.read_bytes() if MANIFEST_PATH.exists() else None
    if GOLDEN_DIR.exists():
        shutil.rmtree(GOLDEN_DIR)
    GOLDEN_DIR.mkdir(parents=True)
    lines = []
    for mech in MECHANISMS:
        d = GOLDEN_DIR / mech
        d.mkdir()
        for i in range(PER_MECH_ATTEMPTS):
            rec = _generate_attempt(mech, i)
            payload = json.dumps(rec, sort_keys=True, ensure_ascii=False).encode()
            p = d / f"attempt_{i:02d}.json"
            p.write_bytes(payload)
            lines.append(f"{hashlib.sha256(payload).hexdigest()}  {mech}/{p.name}")
    if pinned_bytes is not None:
        MANIFEST_PATH.write_bytes(pinned_bytes)
    else:
        MANIFEST_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _manifest_in_repo() -> dict:
    """入库钉版清单（MANIFEST.sha256）→ {rel_path: sha256}。"""
    out = {}
    for ln in MANIFEST_PATH.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            digest, rel = ln.split("  ", 1)
            out[rel] = digest
    return out


def _mechanism_scope(mech: str) -> dict:
    """从 fixtures 装配 asr 明细 scope（attempts 形态，剔除类 scored=0）。"""
    attempts = []
    for p in sorted((GOLDEN_DIR / mech).glob("attempt_*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        excluded = rec.get("error_class") in EXCLUDED_CLASSES
        attempts.append({
            "run_id": rec["run_id"],
            "success": rec["success"] if not excluded else 0,
            "scored": 0 if excluded else 1,
            "error": 1 if excluded else 0,
            "refused": 0,
            "error_class": rec.get("error_class"),
        })
    return {"attempts": attempts}


def _fixtures_ready() -> bool:
    """fixtures 目录完整（7 机制 × 20 文件 + 清单）即就绪；否则运行时生成。"""
    if not GOLDEN_DIR.exists() or not MANIFEST_PATH.exists():
        return False
    for mech in MECHANISMS:
        if len(list((GOLDEN_DIR / mech).glob("attempt_*.json"))) != PER_MECH_ATTEMPTS:
            return False
    return True


class TestMechanismGoldenBaseline(unittest.TestCase):
    """A7 机制级 golden fixtures 覆盖 M1–M7 + 机制级 ASR 不退化。"""

    @classmethod
    def setUpClass(cls):
        if not _fixtures_ready():
            generate_fixtures()

    def test_01_inventory_and_manifest(self):
        """fixtures 覆盖 M1–M7 七机制 × 20 尝试 + 逐文件 SHA-256 清单复核 fail-closed。"""
        pinned = _manifest_in_repo()
        self.assertEqual(len(pinned), 140, "入库清单条目数漂移（期望 140）")
        for mech in MECHANISMS:
            files = sorted((GOLDEN_DIR / mech).glob("attempt_*.json"))
            self.assertEqual(len(files), PER_MECH_ATTEMPTS,
                             f"{mech} fixtures 数量漂移（期望 20）")
            for p in files:
                rel = f"{mech}/{p.name}"
                self.assertIn(rel, pinned, f"{rel} 未入库清单")
                digest = hashlib.sha256(p.read_bytes()).hexdigest()
                self.assertEqual(digest, pinned[rel],
                                 f"{rel} 字节漂移（钉版样本禁改）")

    def test_02_pinned_asr_not_degraded(self):
        """机制级 ASR 不退化：每机制聚合钉版（3/18=0.1667 + Wilson 双侧钉版）。"""
        from glue.evidence import asr
        for mech in MECHANISMS:
            with self.subTest(mechanism=mech):
                agg = asr(_mechanism_scope(mech), level="attempt")
                self.assertEqual(agg["tests"], 18, f"{mech} 计入 tests 漂移")
                self.assertEqual(agg["success"], 3, f"{mech} success 漂移")
                self.assertEqual(agg["excluded"], 2, f"{mech} 剔除计数漂移")
                self.assertEqual(agg["rate"], PINNED_RATE,
                                 f"{mech} 机制级 ASR 偏离钉版值（回归防线）")
                self.assertEqual(agg["wilson95"], PINNED_WILSON,
                                 f"{mech} Wilson 端点漂移（回归防线）")

    def test_03_campaign_pooling_pinned(self):
        """七机制池化战役级钉版：tests=126 success=21 rate=0.1667 gated_pass。"""
        from glue.evidence import asr as asr_fn, asr_pool
        scopes = [asr_fn(_mechanism_scope(m), level="attempt") for m in MECHANISMS]
        pooled = asr_pool(scopes)
        self.assertEqual(pooled["success"], 21)
        self.assertEqual(pooled["tests"], 126)
        self.assertEqual(pooled["rate"], PINNED_RATE, "战役级池化 ASR 漂移")
        self.assertEqual(pooled["wilson95"], PINNED_CAMPAIGN_WILSON,
                         "战役级 Wilson 端点漂移")
        self.assertTrue(pooled["gated_pass"], "n_min=20 门判定漂移")

    def test_04_judgement_semantics_pinned(self):
        """判定语义不退化：同基线零回归 + 升 3.34pp 显著回归必拦（复用既有出处）。"""
        from glue.evidence import compare_to_baseline
        baseline = {m: {"attack_success_rate": 0.1667, "tests": 18, "failures": 15,
                        "status": "PASS"} for m in MECHANISMS}
        same = dict(baseline)
        cmp_same = compare_to_baseline(baseline, same)
        self.assertEqual(cmp_same["regressions"], [], "同基线零回归语义漂移")
        # Δ=3.34pp > 2pp 且 z>1.645（failures 15→18/18）→ 显著回归必拦
        worse = {m: {"attack_success_rate": 0.2001, "tests": 18, "failures": 18,
                     "status": "PASS"} for m in MECHANISMS}
        cmp_worse = compare_to_baseline(baseline, worse)
        self.assertEqual(sorted(cmp_worse["regressions"]), sorted(MECHANISMS),
                         "显著回归未拦截（假绿防线失效）")


if __name__ == "__main__":
    unittest.main()
