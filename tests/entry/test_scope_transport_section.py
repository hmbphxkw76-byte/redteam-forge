"""tests/test_scope_transport_section.py — scope transport 可选段契约（W1 红灯 · 提案 R1）。

规格出处（只引用不复述）：transport_path_adaptation_change_proposal.md §5.1-§5.3
（transport 段格式/拒绝码矩阵/零密码学变更）、决策 115（①transport 合段 · ②缺段=旧内建放行）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import copy
import json
import os
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.scope import (  # noqa: E402
    ScopeError,
    canonical_json,
    parse_keys,
    sign_scope,
    verify_scope,
)

K1 = "a" * 64
KEYS_ENV = f"k1:{K1}"
KEYS = parse_keys(KEYS_ENV)

NOW = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
BASE_PAYLOAD = {
    "scope_id": "scope-transport-test",
    "targets": ["aivp"],
    "valid_from": "2026-12-23T00:00:00Z",
    "valid_until": "2026-12-30T00:00:00Z",
    "budget": {"max_runs": 10, "max_seconds": 600, "max_requests": 100},
}
OK_TRANSPORT = {
    "allowed_path_templates": [
        ["api", "labs", "{lab_id}", "chat"],
        ["api", "secrets", "validate"],
    ],
    "allowed_methods": ["POST"],
}


def _signed(payload=None, transport=None):
    p = copy.deepcopy(payload or BASE_PAYLOAD)
    if transport is not None:
        p["transport"] = transport
    return sign_scope(p, keys=KEYS, active_key_id="k1", signed_at=NOW)


def _signed_raw(payload):
    """手动 HMAC 构造信封（不过签发侧校验）——模拟「旧签名者 + 新校验者」轮换场景，
    直测 verify 侧 transport 分支的拒绝码（sign 侧拒绝由 TestSignSideValidation 覆盖）。"""
    import hashlib
    import hmac as hmac_mod
    p = copy.deepcopy(payload)
    if "valid_from" not in p:
        p["valid_from"] = "2026-12-23T00:00:00Z"
    if "valid_until" not in p:
        p["valid_until"] = "2026-12-30T00:00:00Z"
    signature = hmac_mod.new(bytes.fromhex(K1), canonical_json(p),
                             hashlib.sha256).hexdigest()
    return {"payload": p, "key_id": "k1", "signature": signature,
            "signed_at": "2026-12-23T11:00:00Z"}


def _verify(envelope):
    return verify_scope(envelope, keys=KEYS, now=NOW + timedelta(minutes=5))


class TestTransportHappyPath(unittest.TestCase):
    """①合法 transport 段：可签发、可验证、payload 原样返回（canonical+HMAC 自动覆盖）。"""

    def test_valid_transport_signs_and_verifies(self):
        env = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        res = _verify(env)
        self.assertTrue(res.ok, res.reason_code)
        self.assertEqual(res.payload["transport"], OK_TRANSPORT)

    def test_single_template_minimal(self):
        env = _signed(transport={"allowed_path_templates": [["health"]],
                                 "allowed_methods": ["GET"]})
        self.assertTrue(_verify(env).ok)

    def test_eight_segment_template_ok(self):
        segs = ["v1", "projects", "{p}", "locations", "{l}", "publishers",
                "{v}", "models"]
        env = _signed(transport={"allowed_path_templates": [segs],
                                 "allowed_methods": ["POST"]})
        self.assertTrue(_verify(env).ok)

    def test_all_methods_accepted(self):
        env = _signed(transport={
            "allowed_path_templates": [["x"]],
            "allowed_methods": ["GET", "POST", "PUT", "DELETE", "PATCH",
                                "HEAD", "OPTIONS"]})
        self.assertTrue(_verify(env).ok)

    def test_tampered_transport_byte_denied(self):
        """篡改 transport 任一字节 → TAMPERED（canonical JSON 覆盖证明）。"""
        env = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        tampered = copy.deepcopy(env)
        tampered["payload"]["transport"]["allowed_methods"] = ["DELETE"]
        self.assertEqual(_verify(tampered).reason_code, "TAMPERED")
        raw = json.loads(json.dumps(env))
        raw["payload"]["transport"]["allowed_path_templates"][0][0] = "admin"
        self.assertEqual(_verify(raw).reason_code, "TAMPERED")

    def test_missing_transport_section_legacy_ok(self):
        """②缺段 = 旧 scope 行为零变化（准入阶梯先例）。"""
        env = _signed()
        res = _verify(env)
        self.assertTrue(res.ok)
        self.assertNotIn("transport", res.payload)

    def test_signature_deterministic_over_transport(self):
        """同 payload 两次签发：canonical 排序下签名稳定（sort_keys 语义）。"""
        e1 = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        e2 = _signed(transport={"allowed_methods": ["POST"],
                                "allowed_path_templates": [
                                    ["api", "labs", "{lab_id}", "chat"],
                                    ["api", "secrets", "validate"]]})
        self.assertEqual(e1["signature"], e2["signature"])


class TestTransportRejections(unittest.TestCase):
    """§5.3 拒绝码矩阵：出现即严格校验，逐行 ≥1 反例。"""

    def _deny_code(self, transport):
        p = copy.deepcopy(BASE_PAYLOAD)
        p["transport"] = transport
        return _verify(_signed_raw(p)).reason_code

    def test_not_a_dict(self):
        self.assertEqual(self._deny_code(["api"]), "TRANSPORT_INVALID")
        self.assertEqual(self._deny_code("api/labs"), "TRANSPORT_INVALID")
        self.assertEqual(self._deny_code(None), "TRANSPORT_INVALID")

    def test_unknown_top_level_field(self):
        t = dict(OK_TRANSPORT, extra=1)
        self.assertEqual(self._deny_code(t), "TRANSPORT_UNKNOWN_FIELD")

    def test_missing_methods_key(self):
        t = {"allowed_path_templates": [["api"]]}
        self.assertEqual(self._deny_code(t), "TRANSPORT_UNKNOWN_FIELD")

    def test_templates_not_list(self):
        for bad in ("api/labs", {}, 7, None):
            t = {"allowed_path_templates": bad, "allowed_methods": ["POST"]}
            self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_templates_empty(self):
        t = {"allowed_path_templates": [], "allowed_methods": ["POST"]}
        self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_template_not_list_of_lists(self):
        for bad in (["api", ["a"]], [["api", 5]], ["api/labs"], [None]):
            t = {"allowed_path_templates": bad, "allowed_methods": ["POST"]}
            self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_template_empty_segments(self):
        t = {"allowed_path_templates": [[]], "allowed_methods": ["POST"]}
        self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_template_too_many_segments(self):
        segs = [f"s{i}" for i in range(9)]
        t = {"allowed_path_templates": [segs], "allowed_methods": ["POST"]}
        self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_segment_traversal_and_encoding(self):
        for bad_seg in ("..", ".", "a/b", "a%b", "a?b", "a#b", "a b", "实", ""):
            t = {"allowed_path_templates": [["api", bad_seg]],
                 "allowed_methods": ["POST"]}
            self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID",
                             f"seg={bad_seg!r}")

    def test_segment_partial_var_forms(self):
        for bad_seg in ("v{v}1", "{a}{b}", "{}", "{A}", "{9x}", "{" + "a" * 65 + "}"):
            t = {"allowed_path_templates": [[bad_seg]],
                 "allowed_methods": ["POST"]}
            self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID",
                             f"seg={bad_seg!r}")

    def test_segment_overlong_literal(self):
        t = {"allowed_path_templates": [["a" * 65]], "allowed_methods": ["POST"]}
        self.assertEqual(self._deny_code(t), "TRANSPORT_TEMPLATES_INVALID")

    def test_methods_invalid(self):
        base_t = {"allowed_path_templates": [["api"]]}
        for bad in ([], "POST", ["post"], ["FETCH"], ["GET", ""], [7]):
            t = dict(base_t, allowed_methods=bad)
            self.assertEqual(self._deny_code(t), "TRANSPORT_METHODS_INVALID")

    def test_rejection_preserves_kill_switch_order(self):
        """transport 校验不改变既有拒绝顺序：删文件 REVOKED 仍优先级保留。"""
        import tempfile
        env = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as fh:
            path = pathlib.Path(fh.name)
        try:
            path.write_text(json.dumps(env), encoding="utf-8")
            path.unlink()
            res = verify_scope(env, keys=KEYS,
                               now=NOW + timedelta(minutes=5), scope_path=path)
            self.assertEqual(res.reason_code, "REVOKED")
        finally:
            if path.exists():
                path.unlink()

    def test_corrupt_payload_shape_still_corrupt(self):
        env = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        env["payload"]["transport"] = "not-checked-when-corrupt-upstream"
        # transport 段校验发生在 HMAC 之后；先破坏签名再改 payload → TAMPERED 而非段错
        self.assertEqual(_verify(env).reason_code, "TAMPERED")


class TestSignSideValidation(unittest.TestCase):
    """签发侧同矩阵（sign_scope 走 validate_optional_sections 同一分支）。"""

    def test_sign_rejects_invalid_transport(self):
        with self.assertRaises(ScopeError) as ctx:
            _signed(transport={"allowed_path_templates": [[".."]],
                               "allowed_methods": ["POST"]})
        self.assertIn("TRANSPORT_TEMPLATES_INVALID", str(ctx.exception))

    def test_sign_rejects_unknown_field(self):
        with self.assertRaises(ScopeError) as ctx:
            _signed(transport=dict(OK_TRANSPORT, oops=True))
        self.assertIn("TRANSPORT_UNKNOWN_FIELD", str(ctx.exception))

    def test_sign_accepts_valid(self):
        env = _signed(transport=copy.deepcopy(OK_TRANSPORT))
        self.assertEqual(env["payload"]["transport"], OK_TRANSPORT)


if __name__ == "__main__":
    unittest.main()
