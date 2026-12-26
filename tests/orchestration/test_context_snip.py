"""tests/test_context_snip.py — T-12 Planner 上下文窗口管理 snip 惰性回收（LLM-D-WP16-01）。

规格出处：plan §5.2.10（snip 惰性回收：分段模型/惰性标记/pin 集合/压力水位/
触发与批量回收算法/审计事件/验证用例）+ §5.2.11 O-06（上下文保真与防溢出验收）+
§3.3 模块图 X-03（glue/context.py）。
纪律（决策 90）：纯模块单测、零生产接线（planner/orchestrate 零改动）；水位阈值单一出处 =
config/orchestration/bounds.yaml `context` 段（§5.2.10 点 4 原文 + bounds 头部落位注记），
窗口大小 = config/planner.yaml `context.window_tokens`（plan §3.3 窗口面）；
不触碰账本/证据链（O-06：回收不改账本/证据链哈希，context.snip 事件仅返回值交调用方入账）；
V14 零引擎 CLI 字面量；fail-closed：配置缺失/非法、未知段操作、pin 冲突一律拒绝。
测试压力全部由真实 token 构造驱动（无可测性后门）；回滚路径经白盒注入校验器缺陷验证。
"""

import json
import math
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
import yaml  # noqa: F401 — .venvs/pyrit 解释器环境（§8.3 CI 同口径）

REPO = pathlib.Path(__file__).resolve().parents[2]
BOUNDS_PATH = REPO / "config" / "orchestration" / "bounds.yaml"
PLANNER_PATH = REPO / "config" / "planner.yaml"

from glue.context import (  # noqa: E402
    SEGMENT_KINDS,
    ContextConfigError,
    ContextWindowManager,
    SegmentStateError,
    estimate_tokens_deterministic,
)

TS = "2026-12-21T00:00:00Z"


def _mgr(window_tokens=1000, **overrides):
    """默认管理器：水位 0.75/0.50/0.95、批量帽 8、最少保留 1（bounds.yaml 默认值同源）。"""
    kwargs = dict(
        window_tokens=window_tokens,
        high_watermark=0.75,
        low_watermark=0.50,
        hard_limit=0.95,
        eviction_batch_max_segments=8,
        min_retained_segments=1,
        estimator_version="deterministic-chars-v1",
    )
    kwargs.update(overrides)
    return ContextWindowManager(**kwargs)


def _seg(mgr, sid, chars=1200, pin=False, kind="recon", stage="S3"):
    """chars=1200 → token_estimate=600（deterministic-chars-v1 ceil(len/2)）。"""
    return mgr.add_segment(
        sid,
        stage,
        kind,
        content="x" * chars,
        pin=pin,
        evidence_refs=[{"seq": 7, "hash": "a" * 64}],
        digest_fields={"conclusions": [f"c-{sid}"], "open_items": [], "high_value_quotes": []},
    )


def _evictable(mgr, sid, chars=1200):
    _seg(mgr, sid, chars=chars)
    mgr.mark_completed(sid)


class TestSegmentModelAndLazyMark(unittest.TestCase):
    """§5.2.10 点 1 分段模型 + §5.2.10 点 2 惰性标记：完成仅标记不物理清理（deferred 成立）。"""

    def test_segment_fields_match_plan_schema(self):
        mgr = _mgr()
        s = _seg(mgr, "seg-1")
        for attr in ("segment_id", "stage", "kind", "token_estimate", "pin", "state",
                     "evidence_refs", "digest"):
            self.assertTrue(hasattr(s, attr), attr)
        self.assertEqual(s.state, "active")
        self.assertIn(s.kind, SEGMENT_KINDS)
        self.assertEqual(s.evidence_refs[0]["seq"], 7)
        self.assertEqual(s.token_estimate, 600)

    def test_mark_completed_is_lazy_no_physical_removal(self):
        mgr = _mgr()
        _seg(mgr, "seg-1")
        mgr.mark_completed("seg-1")
        s = mgr.segment("seg-1")
        self.assertEqual(s.state, "evictable")  # 决策 90④：非 pin → evictable（§5.2.10 点 2 原文）
        self.assertEqual(len(mgr.segments(state="evicted")), 0)  # 惰性：零物理清理
        self.assertIsNotNone(s.digest)
        self.assertIsNotNone(s.digest_sha256)
        self.assertIn("conclusions", s.digest)

    def test_mark_completed_pinned_stays_completed_digest_retained(self):
        mgr = _mgr()
        _seg(mgr, "seg-pin", pin=True)
        mgr.mark_completed("seg-pin")
        s = mgr.segment("seg-pin")
        self.assertEqual(s.state, "completed")  # pin 段完成态保留 digest（§5.2.10 点 3）
        self.assertIsNotNone(s.digest_sha256)

    def test_double_mark_updates_digest_keeps_state(self):
        mgr = _mgr()
        _seg(mgr, "seg-1")
        mgr.mark_completed("seg-1")
        first = mgr.segment("seg-1").digest_sha256
        mgr.mark_completed("seg-1", digest_fields={"conclusions": ["c-2"]})
        s = mgr.segment("seg-1")
        self.assertEqual(s.state, "evictable")
        self.assertNotEqual(s.digest_sha256, first)  # 「生成/更新」语义（§5.2.10 点 2）

    def test_mark_unknown_or_evicted_fails_closed(self):
        mgr = _mgr()
        _seg(mgr, "seg-1")
        with self.assertRaises(SegmentStateError):
            mgr.mark_completed("no-such-segment")
        mgr2 = _mgr(window_tokens=1000)
        _evictable(mgr2, "seg-0")
        _evictable(mgr2, "seg-1")
        mgr2.maintain(ts=TS)  # 1.2 ≥ 0.75 → 回收 seg-0（min_retained 保留 seg-1）
        self.assertEqual([s.segment_id for s in mgr2.segments(state="evicted")], ["seg-0"])
        with self.assertRaises(SegmentStateError):
            mgr2.mark_completed("seg-0")  # 已回收段拒绝再标记


class TestPressureAndWatermarks(unittest.TestCase):
    """§5.2.10 点 4 压力水位：context_pressure = estimated/window；未达高水位不清理。"""

    def test_pressure_computation_and_peak(self):
        mgr = _mgr(window_tokens=1000)
        _seg(mgr, "seg-1", chars=1200)  # 600 → 0.60
        self.assertAlmostEqual(mgr.pressure(), 0.6, places=6)
        _seg(mgr, "seg-2", chars=800)   # 400 → 1.00
        self.assertAlmostEqual(mgr.pressure(), 1.0, places=6)
        self.assertAlmostEqual(mgr.peak_pressure(), 1.0, places=6)

    def test_below_high_watermark_never_triggers_cleanup(self):
        """§5.2.10 点 5：标记阶段不清理、未达高水位不清理（防频繁清理丢上下文）。"""
        mgr = _mgr(window_tokens=4000)
        for i in range(4):  # 4 × 600 = 2400/4000 = 0.60 < 0.75
            _seg(mgr, f"seg-{i}", chars=1200)
            mgr.mark_completed(f"seg-{i}")
        report = mgr.maintain(ts=TS)
        self.assertFalse(report["triggered"])
        self.assertEqual(report["evicted_segment_ids"], [])
        self.assertEqual(mgr.segments(state="evicted"), [])

    def test_estimator_deterministic_and_versioned(self):
        self.assertEqual(estimate_tokens_deterministic("abcd"), 2)
        self.assertEqual(estimate_tokens_deterministic("abcde"), 3)
        self.assertEqual(estimate_tokens_deterministic(""), 1)
        self.assertEqual(estimate_tokens_deterministic("x" * 999), math.ceil(999 / 2))
        self.assertEqual(_mgr().estimator_version, "deterministic-chars-v1")


class TestTriggerAndBatchEviction(unittest.TestCase):
    """§5.2.10 点 5 触发与批量回收：最旧优先、批量帽、min_retained、单次原子执行。"""

    def test_batch_eviction_oldest_first_until_low_watermark(self):
        """大量低价值上下文越过阈值 → 批量回收到低水位（防溢出）。"""
        mgr = _mgr(window_tokens=2000)
        for i in range(5):  # 5 × 600 = 3000/2000 = 1.50 ≥ 0.75
            _evictable(mgr, f"seg-{i}", chars=1200)
        report = mgr.maintain(ts=TS)
        self.assertTrue(report["triggered"])
        self.assertLessEqual(report["pressure_after"], 0.50 + 1e-9)
        self.assertEqual(report["evicted_segment_ids"], ["seg-0", "seg-1", "seg-2", "seg-3"])
        self.assertEqual(report["retained_segments"], ["seg-4"])  # 600/2000 = 0.30 ≤ 低水位

    def test_eviction_respects_batch_cap(self):
        mgr = _mgr(window_tokens=1000, eviction_batch_max_segments=3)
        for i in range(6):  # 6 × 600 = 3600/1000 = 3.60 ≥ 0.75
            _evictable(mgr, f"seg-{i:02d}", chars=1200)
        report = mgr.maintain(ts=TS)
        self.assertTrue(report["triggered"])
        self.assertEqual(len(report["evicted_segment_ids"]), 3)  # 批量帽
        self.assertEqual(report["evicted_segment_ids"], ["seg-00", "seg-01", "seg-02"])
        # 剩余段仍 ≥ 1（min_retained_segments = 1）
        self.assertGreaterEqual(
            len(mgr.segments("active") + mgr.segments("completed") + mgr.segments("evictable")), 1)

    def test_min_retained_keeps_at_least_one_segment(self):
        mgr = _mgr(window_tokens=1000)
        _evictable(mgr, "seg-0")
        _evictable(mgr, "seg-1")
        mgr.maintain(ts=TS)  # 回收 seg-0 后 seg-1 是唯一在册段 → 保留（1-1 < 1）
        self.assertEqual(mgr.segments(state="evicted")[0].segment_id, "seg-0")
        self.assertEqual(len(mgr.segments(state="evictable")), 1)

    def test_pinned_segments_retained_under_arbitrary_pressure(self):
        """pin 段任意压力下 100% 保留；活跃段不被回收（§5.2.10 点 3 + 验证用例）。"""
        mgr = _mgr(window_tokens=800)
        _seg(mgr, "pin-1", pin=True)
        mgr.mark_completed("pin-1")            # pin → completed
        _seg(mgr, "active-1")                   # active 不回收
        for i in range(4):
            _evictable(mgr, f"seg-{i}", chars=1200)  # 总压力远超硬上限
        self.assertGreaterEqual(mgr.pressure(), 0.95)
        report = mgr.maintain(ts=TS)
        self.assertTrue(report["triggered"])
        self.assertIn("pin-1", report["retained_segments"])
        self.assertIn("active-1", report["retained_segments"])
        self.assertNotIn("pin-1", report["evicted_segment_ids"])
        self.assertNotIn("active-1", report["evicted_segment_ids"])
        self.assertEqual(mgr.segment("pin-1").state, "completed")
        self.assertEqual(mgr.segment("active-1").state, "active")

    def test_eviction_preserves_evidence_refs_and_digest(self):
        """O-06：回收不改变账本/证据链——evidence_refs 逐字节保持、digest 保留可回查。"""
        mgr = _mgr(window_tokens=1000)
        _evictable(mgr, "seg-0")
        _evictable(mgr, "seg-1")
        refs_before = json.dumps(mgr.segment("seg-0").evidence_refs, sort_keys=True)
        report = mgr.maintain(ts=TS)
        self.assertTrue(report["triggered"])
        s = mgr.segment("seg-0")
        self.assertEqual(json.dumps(s.evidence_refs, sort_keys=True), refs_before)
        self.assertIsNotNone(s.digest_sha256)
        self.assertEqual(report["digest_hashes"].get("seg-0"), s.digest_sha256)

    def test_post_eviction_validation_rolls_back_on_failure(self):
        """§5.2.10 点 5 回收后校验失败 → 回滚并停止（fail-closed；白盒注入校验器缺陷）。"""
        mgr = _mgr(window_tokens=1000)
        for i in range(3):
            _evictable(mgr, f"seg-{i}")
        mgr._validate_post_eviction = lambda evicted_ids: False  # 模拟校验器缺陷
        with self.assertRaises(SegmentStateError):
            mgr.maintain(ts=TS)
        self.assertEqual(mgr.segments(state="evicted"), [])  # 回滚：零段处于 evicted
        self.assertEqual(mgr.segment("seg-0").state, "evictable")


class TestOverflowControlledPath(unittest.TestCase):
    """§5.2.10 点 5 高水位无可回收段：压缩/检查点顾问路径与 context_overflow 受控停止。"""

    def test_overflow_yields_controlled_signal_not_exception(self):
        mgr = _mgr(window_tokens=500)
        _seg(mgr, "pin-1", pin=True)
        mgr.mark_completed("pin-1")
        _seg(mgr, "active-1")  # 唯一可回收面 = 0：1200/500 = 2.40 ≥ 硬上限
        self.assertGreaterEqual(mgr.pressure(), 0.95)
        report = mgr.maintain(ts=TS)
        self.assertFalse(report["triggered"])
        self.assertTrue(report["overflow"])
        self.assertIn("fallback", report["action"])  # 回退 RulePlanner/静态提示
        self.assertEqual(mgr.overflow_count, 1)
        # O-06：溢出仅停单次 Planner 调用——管理器仍可用（战役不终止语义）
        _seg(mgr, "after-overflow")
        self.assertIsNotNone(mgr.segment("after-overflow"))

    def test_high_but_below_hard_no_evictable_is_advisory(self):
        """§5.2.10 点 5：高水位 ≤ p < 硬上限且无可回收段 → 压缩 digest/检查点顾问，不越界。"""
        mgr = _mgr(window_tokens=1600)
        _seg(mgr, "pin-1", pin=True, chars=600)   # 300（pin → completed）
        _seg(mgr, "active-1", chars=1000)          # 500
        _seg(mgr, "active-2", chars=600)           # 300
        _seg(mgr, "active-3", chars=600)           # 300 → 1400/1600 = 0.875 ∈ [0.75, 0.95)
        self.assertGreaterEqual(mgr.pressure(), 0.75)
        self.assertLess(mgr.pressure(), 0.95)
        report = mgr.maintain(ts=TS)
        self.assertFalse(report["triggered"])
        self.assertFalse(report["overflow"])
        self.assertIn("compress", report["action"])

    def test_overflow_repeats_do_not_corrupt_state(self):
        """O-06 验收：溢出仅停止当前 Planner 调用并回退，不终止战役（状态零破坏）。"""
        mgr = _mgr(window_tokens=500)
        _seg(mgr, "pin-1", pin=True)
        mgr.mark_completed("pin-1")
        _seg(mgr, "active-1")
        for _ in range(3):
            self.assertTrue(mgr.maintain(ts=TS)["overflow"])
        self.assertEqual(mgr.overflow_count, 3)
        self.assertEqual(mgr.segment("pin-1").state, "completed")
        self.assertEqual(mgr.segment("active-1").state, "active")


class TestReplayDeterminismAndEvents(unittest.TestCase):
    """§5.2.10 点 6 审计事件字段 + §5.2.10 点 7 回放确定性：相同账本+pin 策略 → 决策一致。"""

    def _ops(self, mgr):
        _seg(mgr, "a", chars=1200, stage="S3", kind="recon")
        _seg(mgr, "b", chars=1200, stage="S4", kind="plan-iteration")
        _seg(mgr, "p", chars=600, pin=True, kind="query-result")
        mgr.mark_completed("a")
        mgr.mark_completed("b")
        mgr.mark_completed("p")
        return mgr.maintain(ts=TS)

    def test_replay_identical_event_sequence(self):
        r1 = self._ops(_mgr(window_tokens=1000))
        r2 = self._ops(_mgr(window_tokens=1000))
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))

    def test_snip_event_fields_complete(self):
        """§5.2.10 点 6：pressure_before/after、evicted_segment_ids、retained_segments、
        digest_hashes、estimator_version、ts 全部在位且扁平 JSON 可序列化（CampaignLedger 同构）。"""
        mgr = _mgr(window_tokens=1000)
        _evictable(mgr, "seg-0")
        _evictable(mgr, "seg-1")
        report = mgr.maintain(ts=TS)
        self.assertTrue(report["triggered"])
        for key in ("event", "pressure_before", "pressure_after", "evicted_segment_ids",
                    "retained_segments", "digest_hashes", "estimator_version", "ts"):
            self.assertIn(key, report, key)
        self.assertEqual(report["event"], "context.snip")
        json.dumps(report)  # 入账形态合法


class TestFailClosedGuards(unittest.TestCase):
    """fail-closed：配置非法/缺键、未知段、重复 id、pin 冲突、畸形 evidence_refs。"""

    def test_invalid_window_tokens_rejected(self):
        for bad in (0, -1, "32768", None, 1.5, True):
            with self.assertRaises(ContextConfigError):
                _mgr(window_tokens=bad)

    def test_watermark_ordering_and_range_enforced(self):
        with self.assertRaises(ContextConfigError):
            _mgr(low_watermark=0.8)                     # low ≥ high
        with self.assertRaises(ContextConfigError):
            _mgr(high_watermark=1.2)                    # 越界
        with self.assertRaises(ContextConfigError):
            _mgr(high_watermark=0.95)                   # hard 必须 > high
        with self.assertRaises(ContextConfigError):
            _mgr(low_watermark=0.0)                     # 下界
        with self.assertRaises(ContextConfigError):
            _mgr(hard_limit=1.5)                        # 上界

    def test_batch_cap_and_min_retained_validated(self):
        with self.assertRaises(ContextConfigError):
            _mgr(eviction_batch_max_segments=0)
        with self.assertRaises(ContextConfigError):
            _mgr(min_retained_segments=0)

    def test_duplicate_segment_id_rejected(self):
        mgr = _mgr()
        _seg(mgr, "seg-1")
        with self.assertRaises(SegmentStateError):
            _seg(mgr, "seg-1")

    def test_invalid_kind_rejected(self):
        mgr = _mgr()
        with self.assertRaises(SegmentStateError):
            mgr.add_segment("seg-1", "S3", "not-a-kind", content="x")

    def test_unknown_segment_ops_rejected(self):
        mgr = _mgr()
        with self.assertRaises(SegmentStateError):
            mgr.pin_segment("no-such")
        with self.assertRaises(SegmentStateError):
            mgr.segment("no-such")

    def test_pin_conflicts_rejected(self):
        mgr = _mgr()
        _seg(mgr, "seg-1", pin=True)
        with self.assertRaises(SegmentStateError):
            mgr.pin_segment("seg-1")  # 重复 pin = pin 冲突
        _seg(mgr, "seg-2")
        mgr.pin_segment("seg-2")
        self.assertTrue(mgr.segment("seg-2").pin)

    def test_malformed_evidence_refs_rejected(self):
        mgr = _mgr()
        with self.assertRaises(SegmentStateError):
            mgr.add_segment("seg-1", "S3", "recon", content="x",
                            evidence_refs=[{"seq": "7", "hash": "a" * 64}])  # seq 非 int
        with self.assertRaises(SegmentStateError):
            mgr.add_segment("seg-2", "S3", "recon", content="x",
                            evidence_refs=[{"seq": 7}])  # 缺 hash

    def test_non_string_content_rejected(self):
        mgr = _mgr()
        with self.assertRaises(SegmentStateError):
            mgr.add_segment("seg-1", "S3", "recon", content=12345)


class TestConfigSingleSource(unittest.TestCase):
    """决策 90①：水位单一出处 = bounds.yaml context 段；window_tokens = planner.yaml。"""

    def test_from_configs_with_repo_files(self):
        bounds_doc = yaml.safe_load(BOUNDS_PATH.read_text(encoding="utf-8"))
        planner_ctx = yaml.safe_load(PLANNER_PATH.read_text(encoding="utf-8"))["context"]
        mgr = ContextWindowManager.from_configs(
            bounds_doc["context"], planner_ctx, bounds_doc["task"])
        self.assertEqual(mgr._high, bounds_doc["context"]["high_watermark"])
        self.assertEqual(mgr._low, bounds_doc["context"]["low_watermark"])
        self.assertEqual(mgr._hard, bounds_doc["context"]["hard_limit"])
        self.assertEqual(mgr._batch_max, bounds_doc["context"]["eviction_batch_max_segments"])
        self.assertEqual(mgr.estimator_version, bounds_doc["context"]["estimator_version"])
        self.assertEqual(mgr._window_tokens, planner_ctx["window_tokens"])
        self.assertEqual(mgr._min_retained, bounds_doc["task"]["min_retained_segments"])

    def test_missing_window_config_fails_closed(self):
        """§5.2.10 点 4：环境不可测（无窗口配置）→ fail-closed。"""
        bounds_ctx = {"high_watermark": 0.75, "low_watermark": 0.50, "hard_limit": 0.95,
                      "eviction_batch_max_segments": 8,
                      "estimator_version": "deterministic-chars-v1"}
        task_bounds = {"min_retained_segments": 1}
        with self.assertRaises(ContextConfigError):
            ContextWindowManager.from_configs(bounds_ctx, {}, task_bounds)  # 无 window_tokens
        with self.assertRaises(ContextConfigError):
            ContextWindowManager.from_configs({"high_watermark": 0.75},  # 缺水位键
                                              {"window_tokens": 100}, task_bounds)


if __name__ == "__main__":
    unittest.main()
