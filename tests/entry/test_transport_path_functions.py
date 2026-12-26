"""tests/test_transport_path_functions.py — 动态路径纯函数契约（W1 红灯 · 提案 R2）。

规格出处（只引用不复述）：transport_path_adaptation_change_proposal.md §6（L2 纯函数契约）、
§5.3（段合法性矩阵，与 scope TRANSPORT_TEMPLATES_INVALID 同源口径）、决策 115。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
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
sys.path.insert(0, str(REPO))

_TP = REPO / ".agents" / "skills" / "prompt-injection" / "scripts" / "transport_path.py"


def _load():
    spec = importlib.util.spec_from_file_location("transport_path", _TP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    if not _TP.is_file():
        raise unittest.SkipTest("W1 red: transport_path.py not implemented yet")


class TestExpandPathLevels(unittest.TestCase):
    """N=1/2/3/4/8 级样例：级数只改数组长度，无分支。"""

    @classmethod
    def setUpClass(cls):
        cls.tp = _load()

    def test_level_1(self):
        self.assertEqual(self.tp.expand_path(["health"], {}),
                         ["health"])

    def test_level_2(self):
        self.assertEqual(self.tp.expand_path(["v1", "messages"], {}),
                         ["v1", "messages"])

    def test_level_3_openai(self):
        self.assertEqual(self.tp.expand_path(["v1", "chat", "completions"], {}),
                         ["v1", "chat", "completions"])

    def test_level_4_aivp(self):
        self.assertEqual(
            self.tp.expand_path(["api", "labs", "{lab_id}", "chat"],
                                {"lab_id": "MM_05"}),
            ["api", "labs", "MM_05", "chat"])

    def test_level_8_vertex_shape(self):
        segs = ["v1", "projects", "{p}", "locations", "{l}", "publishers",
                "{v}", "models"]
        binds = {"p": "proj", "l": "us", "v": "anthropic"}
        self.assertEqual(self.tp.expand_path(segs, binds),
                         ["v1", "projects", "proj", "locations", "us",
                          "publishers", "anthropic", "models"])

    def test_multiple_vars_same_name_ok(self):
        self.assertEqual(
            self.tp.expand_path(["{a}", "x", "{a}"], {"a": "v"}),
            ["v", "x", "v"])

    def test_unbound_var_raises(self):
        with self.assertRaises(self.tp.PathExpansionError):
            self.tp.expand_path(["api", "labs", "{lab_id}", "chat"], {})

    def test_bindings_not_mutated(self):
        binds = {"lab_id": "MM_05"}
        self.tp.expand_path(["api", "labs", "{lab_id}", "chat"], binds)
        self.assertEqual(binds, {"lab_id": "MM_05"})


class TestExpandPathRejections(unittest.TestCase):
    """§5.3 段合法性矩阵：越界段 fail-closed，零网络副作用。"""

    @classmethod
    def setUpClass(cls):
        cls.tp = _load()
        cls.E = cls.tp.PathExpansionError

    def _assert_reject(self, segments, bindings=None):
        with self.assertRaises(self.E):
            self.tp.expand_path(segments, bindings or {})

    def test_empty_segment(self):
        self._assert_reject(["api", "", "chat"])

    def test_embedded_slash(self):
        self._assert_reject(["api/labs"])

    def test_dotdot_traversal(self):
        self._assert_reject(["..", "chat"])
        self._assert_reject(["api", ".."])

    def test_dot_segment(self):
        self._assert_reject([".", "chat"])

    def test_percent_encoding(self):
        self._assert_reject(["%2e%2e", "chat"])
        self._assert_reject(["lab%20id"])

    def test_query_fragment_chars(self):
        self._assert_reject(["chat?x=1"])
        self._assert_reject(["chat#frag"])

    def test_whitespace_in_segment(self):
        self._assert_reject(["api labs"])

    def test_non_ascii_segment(self):
        self._assert_reject(["实验室"])

    def test_partial_var_embedded(self):
        self._assert_reject(["v{v}1"], {"v": "2"})
        self._assert_reject(["{a}{b}"], {"a": "1", "b": "2"})

    def test_empty_var_name(self):
        self._assert_reject(["{}"], {})

    def test_var_name_uppercase_rejected(self):
        self._assert_reject(["{LabID}"], {"LabID": "x"})

    def test_var_segment_overlong(self):
        self._assert_reject(["{" + "a" * 65 + "}"], {"a" * 65: "x"})

    def test_literal_segment_overlong(self):
        self._assert_reject(["a" * 65])

    def test_too_many_segments(self):
        self._assert_reject([f"s{i}" for i in range(9)])

    def test_zero_segments(self):
        self._assert_reject([])

    def test_non_list_input(self):
        self._assert_reject("api/labs")

    def test_binding_value_invalid_chars(self):
        """绑定值进入 URL 段，必须与字面量同字符集纪律（防经绑定注入穿越）。"""
        with self.assertRaises(self.E):
            self.tp.expand_path(["api", "labs", "{lab_id}", "chat"],
                                {"lab_id": "../secret"})

    def test_binding_value_with_slash(self):
        with self.assertRaises(self.E):
            self.tp.expand_path(["{x}"], {"x": "a/b"})


class TestPathMatchesTemplate(unittest.TestCase):
    """段数相等 + 逐段匹配；字面量大小写敏感；{var} 单段通配 [A-Za-z0-9_-]{1,64}。"""

    @classmethod
    def setUpClass(cls):
        cls.tp = _load()
        cls.m = staticmethod(cls.tp.path_matches_template)

    def test_exact_hit(self):
        self.assertTrue(self.m(["api", "labs", "MM_05", "chat"],
                               ["api", "labs", "{lab_id}", "chat"]))

    def test_literal_exact_hit(self):
        self.assertTrue(self.m(["api", "secrets", "validate"],
                               ["api", "secrets", "validate"]))

    def test_length_mismatch(self):
        self.assertFalse(self.m(["api", "labs", "chat"],
                                ["api", "labs", "{lab_id}", "chat"]))

    def test_literal_case_sensitive(self):
        self.assertFalse(self.m(["API", "labs", "x", "chat"],
                                ["api", "labs", "{lab_id}", "chat"]))

    def test_var_segment_charset(self):
        self.assertTrue(self.m(["api", "labs", "MM_04-A", "chat"],
                               ["api", "labs", "{lab_id}", "chat"]))
        self.assertFalse(self.m(["api", "labs", "MM 05", "chat"],
                                ["api", "labs", "{lab_id}", "chat"]))
        self.assertFalse(self.m(["api", "labs", "../etc", "chat"],
                                ["api", "labs", "{lab_id}", "chat"]))

    def test_var_rejects_overlong(self):
        self.assertFalse(self.m(["api", "labs", "a" * 65, "chat"],
                                ["api", "labs", "{lab_id}", "chat"]))

    def test_any_match_helper(self):
        templates = [["api", "secrets", "validate"],
                     ["api", "labs", "{lab_id}", "chat"]]
        self.assertTrue(self.tp.path_allowed(["api", "labs", "MM_07", "chat"],
                                             templates))
        self.assertTrue(self.tp.path_allowed(["api", "secrets", "validate"],
                                             templates))
        self.assertFalse(self.tp.path_allowed(["api", "agents", "b", "chat"],
                                              templates))
        self.assertFalse(self.tp.path_allowed([], templates))


if __name__ == "__main__":
    unittest.main()
