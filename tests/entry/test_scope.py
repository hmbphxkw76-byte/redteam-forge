"""tests/test_scope.py — V11 单测级：签名 scope 四类拒绝 + 轮换 + canonical 不可变。

规格出处：方案 §4.1（唯一出处，此处只断言外部行为）/ §8.1 V11 / 总控 门-T（测试先行）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

import json
import os
import pathlib
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.scope import (  # noqa: E402
    ACCESS_DENIED,
    ScopeError,
    ScopeKeyError,
    canonical_json,
    parse_keys,
    sign_scope,
    verify_scope,
)

K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
NOW = datetime(2026, 12, 18, 10, 0, 0, tzinfo=timezone.utc)


def base_payload():
    return {
        "scope_id": "scope-2026-001",
        "targets": ["mock_exam"],
        "attack_types": ["prompt_injection"],
        "valid_from": "2026-12-18T00:00:00Z",
        "valid_until": "2026-12-25T00:00:00Z",
        "budget": {"max_requests": 100, "max_tokens": 100000},
        "request_body_template": "mock",
        "adaptive": False,
    }


def with_keys(env_value=KEYS_ENV, active="k1"):
    os.environ["REDTEAM_SCOPE_KEYS"] = env_value
    os.environ["ACTIVE_KEY"] = active


def clear_keys():
    os.environ.pop("REDTEAM_SCOPE_KEYS", None)
    os.environ.pop("ACTIVE_KEY", None)


class CanonicalImmutability(unittest.TestCase):
    def test_key_order_irrelevant(self):
        a = {"b": 1, "a": {"d": 2, "c": 3}}
        b = {"a": {"c": 3, "d": 2}, "b": 1}
        self.assertEqual(canonical_json(a), canonical_json(b))

    def test_value_change_changes_digest(self):
        self.assertNotEqual(
            canonical_json({"x": 1}), canonical_json({"x": 2})
        )


class KeyParsing(unittest.TestCase):
    def test_parse_ok(self):
        keys = parse_keys(KEYS_ENV)
        self.assertIn("k1", keys)
        self.assertEqual(keys["k1"], bytes.fromhex(K1))

    def test_malformed_fails_closed(self):
        for bad in ["k1:zz", "k1:" + "a" * 63, "justakey", ""]:
            with self.assertRaises(ScopeKeyError):
                parse_keys(bad)

    def test_missing_env_fails_closed(self):
        clear_keys()
        with self.assertRaises(ScopeKeyError):
            parse_keys(None)


class SignVerifyRoundtrip(unittest.TestCase):
    def setUp(self):
        with_keys()

    def tearDown(self):
        clear_keys()

    def test_valid_scope_verifies(self):
        signed = sign_scope(base_payload(), signed_at=NOW)
        result = verify_scope(signed, now=NOW)
        self.assertTrue(result.ok, result.reason_code)
        self.assertEqual(result.payload["scope_id"], "scope-2026-001")

    def test_rotation_old_key_still_verifies(self):
        signed = sign_scope(base_payload(), active_key_id="k1", signed_at=NOW)
        os.environ["ACTIVE_KEY"] = "k2"  # 轮换：k2 为当前签名密钥
        result = verify_scope(signed, now=NOW)
        self.assertTrue(result.ok, result.reason_code)

    def test_revoked_key_cannot_verify(self):
        signed = sign_scope(base_payload(), active_key_id="k1", signed_at=NOW)
        os.environ["REDTEAM_SCOPE_KEYS"] = f"k2:{K2}"  # k1 已吊销移除
        result = verify_scope(signed, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TAMPERED")
        self.assertEqual(result.event["event"], ACCESS_DENIED)


class FourDenials(unittest.TestCase):
    """§4.1 Fail-closed：未签名/损坏/过期/吊销/过旧 → 一律拒绝。"""

    def setUp(self):
        with_keys()

    def tearDown(self):
        clear_keys()

    def test_unsigned_denied(self):
        signed = sign_scope(base_payload(), signed_at=NOW)
        signed.pop("signature")
        result = verify_scope(signed, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "UNSIGNED")
        self.assertEqual(result.event["event"], ACCESS_DENIED)

    def test_tampered_denied(self):
        signed = sign_scope(base_payload(), signed_at=NOW)
        signed["payload"]["targets"] = ["real-target.example.com"]
        result = verify_scope(signed, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TAMPERED")

    def test_expired_denied(self):
        signed = sign_scope(base_payload(), signed_at=NOW)
        late = NOW + timedelta(days=8)
        result = verify_scope(signed, now=late)  # 窗口默认 7 天
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "EXPIRED")

    def test_revoked_by_file_deletion_denied(self):
        signed = sign_scope(base_payload(), signed_at=NOW)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "scope.signed.json"
            path.write_text(json.dumps(signed), encoding="utf-8")
            ok_now = verify_scope(signed, now=NOW, scope_path=path)
            self.assertTrue(ok_now.ok)
            path.unlink()  # kill switch：删除 scope 文件 = 吊销（§4.1）
            result = verify_scope(signed, now=NOW, scope_path=path)
            self.assertFalse(result.ok)
            self.assertEqual(result.reason_code, "REVOKED")

    def test_too_old_denied(self):
        payload = base_payload()
        payload["valid_from"] = "2026-09-18T00:00:00Z"  # 窗口内（至 2027-04-02）但签发过久
        payload["valid_until"] = "2027-04-02T00:00:00Z"
        signed = sign_scope(payload, signed_at=NOW - timedelta(days=91))
        result = verify_scope(signed, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TOO_OLD")

    def test_expired_wins_over_too_old(self):
        # §4.1 拒绝顺序：过期 先于 过旧（既过期又过旧 → EXPIRED）
        signed = sign_scope(base_payload(), signed_at=NOW - timedelta(days=91))
        result = verify_scope(signed, now=NOW + timedelta(days=8))
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "EXPIRED")

    def test_corrupt_denied(self):
        with_keys()
        result = verify_scope({"payload": "not-a-dict"}, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "CORRUPT")

    def test_missing_keys_env_fails_closed(self):
        with_keys()
        signed = sign_scope(base_payload(), signed_at=NOW)
        clear_keys()
        with self.assertRaises(ScopeKeyError):
            verify_scope(signed, now=NOW)


if __name__ == "__main__":
    unittest.main()
