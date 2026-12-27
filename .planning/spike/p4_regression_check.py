# -*- coding: utf-8 -*-
"""P4③ 回归验证（只读面 + 临时副本面，零触碰现役队列/锁/账本）。

对真实仓库验证（用户 2026-12-27 目标：对接后续夜跑 skill 创建的任务队列）：
① in_flight_queue_pending 自动解析 → 歧义 fail-closed（26E 历史 + CDE 在飞并存）；
② 显式裁决 CDE → 判定在飞 + pending（代际 4 列表 + done（注记）兼容）；
③ g4 apply 口径对 CDE 裁决 → FAIL 含「在飞」（双派发防线）；
④ g4 append 口径对 CDE 裁决 → PASS（可追）；
⑤ 临时副本 append 演练：真实队列内容 + status 行保全 + 增量正确 + 幂等。
"""
import importlib.util
import io
import os
import shutil
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GATE = os.path.join(REPO, ".planning", "skills", "day-shift-ops", "scripts", "handoff_gate.py")

spec = importlib.util.spec_from_file_location("dso_gate", GATE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# ① 自动解析 → 歧义 fail-closed
try:
    mod.in_flight_queue_pending(REPO)
    raise SystemExit("[1] FAIL: 歧义场景未拒绝")
except ValueError as e:
    print(f"[1] 自动解析歧义 fail-closed OK: {str(e)[:60]}...")

# ② 显式裁决 CDE
cde = os.path.join(REPO, ".planning", "stages", "night-relay", "2026-12-27CDE_queue.md")
has_inflight, has_pending, qpath = mod.in_flight_queue_pending(REPO, queue_path=cde)
print(f"[2] 显式裁决 CDE: has_inflight={has_inflight} has_pending={has_pending} "
      f"queue={os.path.basename(qpath)}")
assert has_inflight and has_pending

# ③④ G4 口径分叉（只读纯函数）
ok_apply, msg_apply = mod.g4_queue_and_prefire(
    REPO, [{"ticket": "X-01", "status": "pending"}], mode="apply", queue_path=cde)
ok_app, msg_app = mod.g4_queue_and_prefire(
    REPO, [{"ticket": "X-01", "status": "pending"}], mode="append", queue_path=cde)
print(f"[3] g4 apply: ok={ok_apply} msg={msg_apply[:50]}...")
print(f"[4] g4 append: ok={ok_app} msg={msg_app[:50]}...")
assert not ok_apply and "在飞" in msg_apply
assert ok_app

# ⑤ 临时副本 append 演练
tmp = tempfile.mkdtemp(prefix="dso-p4-")
try:
    qdir = os.path.join(tmp, ".planning", "stages", "night-relay")
    os.makedirs(qdir)
    tcopy = os.path.join(qdir, os.path.basename(cde))
    shutil.copyfile(cde, tcopy)
    with io.open(tcopy, "r", encoding="utf-8") as f:
        before = f.read()
    before_status = [ln for ln in before.splitlines()
                     if ln.strip().startswith("|") and "pending" in ln]
    new_text = mod._append_min_window(
        tcopy,
        [{"ticket": "P4-TEST", "status": "pending", "reason": "append 演练（临时副本）",
          "confirmation_point": "演练确认点",
          "confirmation_record": "预确认: P4 演练自证（临时副本）"}],
        "P4 演练", "2026-12-27-dayhandoff-p4")
    with io.open(tcopy, "w", encoding="utf-8") as f:
        f.write(new_text)
    with io.open(tcopy, "r", encoding="utf-8") as f:
        after = f.read()
    kept = all(ln in after for ln in before_status)
    print(f"[5] append 演练（真实队列副本）: status行保全={kept} "
          f"含P4-TEST={'P4-TEST' in after} 含预确认={'P4 演练自证' in after}")
    assert kept and "P4-TEST" in after
    again = mod._append_min_window(tcopy, [{"ticket": "P4-TEST", "status": "pending"}],
                                   "P4 演练", "2026-12-27-dayhandoff-p4")
    print(f"[6] 幂等重入: 零变化={again == after}")
    assert again == after
    print("P4 REGRESSION OK: 真实队列全场景全过（歧义拒/显式裁决/双派发防线/append 增量/幂等；零现役写面）")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
