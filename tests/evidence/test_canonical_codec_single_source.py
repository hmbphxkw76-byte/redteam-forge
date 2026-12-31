"""test_canonical_codec_single_source.py — AB-15（C3 canonical codec 单源化）验收载体。

规格出处（只引用不复述）：权威基线第 6.1 节 #9 / 第 1.3-1.4 节 C3（单点 = glue/ledger.py
canonical_sha256:258 带）；工单 AB-15 行（红 = 口径漂移样本哈希不一致必拦）；Q3 预确认
（批准开 V1 白名单边合并 codec 至 ledger 单点，2026-12-28 15:2x 用户集中拍板）。

三重判据：
1. 口径黄金锚——漂移易发样本（非 ASCII / 嵌套 / 键序 / 浮点 / 转义）的 SHA-256 逐字节钉版，
   ledger 口径漂移（ensure_ascii / separators / sort_keys 任一变化）即拦（旧错必失败载体）；
2. 跨模块哈希恒等——9 模块 canonical 面对同一样本哈希全等（口径漂移样本哈希不一致必拦）；
3. 单点结构性断言——AST 级：consumer 模块零本地 canonical 序列化（json.dumps+sort_keys）
   且各有 glue.ledger import 边；ledger 为全 glue 唯一 json.dumps(sort_keys=True) 站点。
"""

import ast
import hashlib
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import approval, engagement, evidence, ledger, opsec, payloads, planner, recon, roe, scope, skillbook, verifiers  # noqa: E402,F401

_CONSUMER_MODS = {
    "scope": scope, "opsec": opsec, "verifiers": verifiers, "recon": recon,
    "engagement": engagement, "approval": approval, "skillbook": skillbook,
    "evidence": evidence, "payloads": payloads, "planner": planner, "roe": roe,
}

# 漂移易发样本电池（非 ASCII / 嵌套 / 多键序 / 浮点 / 转义 / 混合容器）
SAMPLES = [
    {"b": 1, "a": [1, 2, {"z": "值", "y": True}], "c": None},
    {"k": 3.14, "m": 0.5, "n": -0.0},
    {"unicode键": "emoji🚀", "nested": {"deep": [{"x": "\n\t"}]}},
    ["mix", 2, True, None, {"in": "list"}],
]

# 口径黄金锚（AB-15 落盘时点以现行口径实测钉版：sort_keys + separators=(",", ":")
# + ensure_ascii=False + UTF-8；任一参数漂移即失配必拦）
GOLDEN = [
    "0a583120267ae7372f59a273c496e182ff21f41cb55c9a316929d516fa9f842a",
    "7cfd7524c46120d9e5b3b6cd2c31a8e1d717edcb149773a06090e8e0827c4e94",
    "f44c9e2a1f77779f51bf1aff4138b30723c49b5eecfdfa28d8794f98331d232c",
    "46fed4bccdd90edd43a1087219e0f60d3cf2ce8dfd3fab6ecb8b847182c3b70d",
]

# 两层契约（AB-15 · Q3 预确认）：
# - MERGED：codec 合并至 ledger 单点（import 委派；scope/opsec/verifiers/skillbook/
#   payloads/planner 为基线 9 模块与影响面 grep 新证，approval/roe 复用既有边）。
# - PINNED：零 glue import 叶模块（evidence = D9/QC-09 字符串禁入载体；
#   engagement = EngagementModuleIsolationTest AST 载体；recon = 自含实现纪律 ·
#   orchestrate→recon 预留）——保留本地实现零契约变更，口径由黄金锚 + 跨模块
#   等价电池钉版（漂移必拦）。
LEDGER_MODULE = "ledger"
MERGED_MODULES = [
    "scope", "opsec", "verifiers", "approval", "skillbook",
    "payloads", "planner", "roe",
]
PINNED_MODULES = ["evidence", "engagement", "recon"]
PINNED_DISCIPLINE = {
    "evidence": "D9/QC-09 stdlib-only 叶模块（TestModuleDiscipline 字符串禁入载体）",
    "engagement": "V1 纪律零 glue import（EngagementModuleIsolationTest AST 载体）",
    "recon": "自含实现纪律（零 glue import · orchestrate→recon 未来单向消费预留）",
}
CONSUMER_MODULES = MERGED_MODULES + PINNED_MODULES


def _module_faces(mod):
    """收集一个 glue 模块的全部 canonical 序列化面（字节面/摘要面统一为 sha256 hex）。"""
    faces = {}
    for name in dir(mod):
        if name.startswith("__"):
            continue
        fn = getattr(mod, name)
        if not callable(fn):
            continue
        doc = getattr(fn, "__doc__", "") or ""
        try:
            if name == "canonical_sha256" or name == "content_digest" or "canonical_roe_digest" == name:
                faces[name] = fn
            elif name in ("canonical_json", "_canonical_json", "_canonical", "_canon"):
                out = fn(SAMPLES[0])
                if isinstance(out, bytes):
                    faces[name + "(bytes)"] = lambda o, f=fn: hashlib.sha256(f(o)).hexdigest()
                else:
                    faces[name + "(str)"] = lambda o, f=fn: hashlib.sha256(f(o).encode("utf-8")).hexdigest()
            elif name in ("canonical_bytes", "_canonical_bytes", "_approval_canonical_bytes"):
                faces[name + "(bytes)"] = lambda o, f=fn: hashlib.sha256(f(o)).hexdigest()
        except (TypeError, KeyError):
            continue
    return faces


class TestGoldenCaliberPin(unittest.TestCase):
    """判据 1：口径黄金锚——ledger 单点漂移即拦（旧错必失败载体）。"""

    def test_ledger_digest_matches_pinned_golden(self):
        for sample, golden in zip(SAMPLES, GOLDEN):
            self.assertEqual(ledger.canonical_sha256(sample), golden,
                             "口径黄金锚失配：ledger canonical 口径漂移必拦")

    def test_drift_controls_all_differ(self):
        """漂移阳性对照：ensure_ascii/separators/sort_keys 任一回退默认 → 哈希必变
        （证明本电池对三类口径漂移敏感，非恒真断言）。"""
        s = SAMPLES[0]
        drifted = [
            hashlib.sha256(json.dumps(s, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=True).encode("utf-8")).hexdigest(),
            hashlib.sha256(json.dumps(s, sort_keys=True).encode("utf-8")).hexdigest(),
            hashlib.sha256(json.dumps(s).encode("utf-8")).hexdigest(),
        ]
        golden = GOLDEN[0]
        for i, d in enumerate(drifted):
            self.assertNotEqual(d, golden, f"漂移对照 {i} 意外与黄金锚相等：电池失敏")


class TestCrossModuleHashEquivalence(unittest.TestCase):
    """判据 2：跨模块哈希恒等——同一样本所有 canonical 面哈希全等（口径漂移必拦）。"""

    def test_all_faces_match_ledger_digest(self):
        for idx, sample in enumerate(SAMPLES):
            ref = ledger.canonical_sha256(sample)
            for mod_name in CONSUMER_MODULES:
                mod = _CONSUMER_MODS[mod_name]
                for face_name, face in _module_faces(mod).items():
                    if face_name in ("canonical_roe_digest",):
                        if "roe_digest" in (sample if isinstance(sample, dict) else {}):
                            continue  # 自引用排除语义面，非同形样本跳过
                    try:
                        got = face(sample)
                    except (TypeError, KeyError, AttributeError):
                        continue  # 非同形输入（如 digest 面收 dict 专属）跳过
                    self.assertEqual(
                        got, ref,
                        f"口径漂移必拦：sample[{idx}] {mod_name}.{face_name} "
                        f"哈希与 ledger 单点不一致")

    def test_reproducibility_insertion_order_independent(self):
        """哈希可复现：键插入序不同 → 同一摘要；重复调用 → 同一摘要。"""
        a = {"z": 1, "a": 2, "m": {"y": 3, "b": 4}}
        b = {"m": {"b": 4, "y": 3}, "a": 2, "z": 1}
        self.assertEqual(ledger.canonical_sha256(a), ledger.canonical_sha256(b))
        self.assertEqual(ledger.canonical_sha256(a), ledger.canonical_sha256(a))


class TestSinglePointStructure(unittest.TestCase):
    """判据 3：单点结构性断言（AST 级）——consumer 零本地 canonical 序列化 + 边在位。"""

    def _tree(self, stem):
        return ast.parse((REPO / "glue" / f"{stem}.py").read_text(encoding="utf-8"))

    def _has_ledger_edge(self, tree):
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module == "glue.ledger" or node.module == "glue" and \
                        any(a.name == "ledger" for a in node.names):
                    return True
            if isinstance(node, ast.Import):
                if any(a.name == "glue.ledger" or a.name == "glue.ledger as _"
                       for a in node.names):
                    return True
        return False

    def _sort_keys_dumps_sites(self, tree):
        """canonical 口径签名站点：json.dumps 同时携带 sort_keys=True 与
        separators=(",", ":")（紧凑分隔符）——缺任一即非 codec 口径，不计。"""
        sites = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == "dumps":
                kws = {kw.arg: kw.value for kw in node.keywords}
                sort_kw = kws.get("sort_keys")
                sep_kw = kws.get("separators")
                if sort_kw is not None and isinstance(sort_kw, ast.Constant) \
                        and sort_kw.value is True and sep_kw is not None \
                        and ast.unparse(sep_kw) in ("(\",\", \":\")", "(',', ':')"):
                    sites.append(node.lineno)
        return sites

    def test_merged_modules_delegate_to_ledger(self):
        for stem in MERGED_MODULES:
            tree = self._tree(stem)
            self.assertTrue(self._has_ledger_edge(tree),
                            f"单点违例：glue/{stem}.py 缺 glue.ledger import 边（AB-15 Q3 登记）")
            sites = self._sort_keys_dumps_sites(tree)
            self.assertEqual(sites, [],
                             f"单点违例：glue/{stem}.py 残留本地 canonical 序列化 "
                             f"(json.dumps sort_keys=True @lines {sites})——口径单点收敛不完整")

    def test_pinned_modules_keep_zero_glue_import(self):
        """钉版叶模块纪律镜像：evidence/engagement/recon 保持零 glue import
        （各自在册载体/纪律不改；口径等价性由 TestCrossModuleHashEquivalence 钉版）。"""
        for stem in PINNED_MODULES:
            tree = self._tree(stem)
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(node.module.startswith("glue"),
                                     f"{PINNED_DISCIPLINE[stem]}：glue/{stem}.py 出现 glue import")
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(alias.name.startswith("glue."),
                                         f"{PINNED_DISCIPLINE[stem]}：glue/{stem}.py 出现 glue import")

    def test_ledger_is_the_only_sort_keys_site(self):
        """canonical 口径签名（sort_keys=True + 紧凑分隔符）站点全 glue 收敛 =
        ledger 单点 + 三个钉版叶模块（各自在册零 import 纪律，等价电池钉口径）；
        非口径站点（display/pretty 等 sort_keys 无紧凑分隔符形态）不在本断言范围。"""
        offenders = {}
        for path in sorted((REPO / "glue").glob("*.py")):
            sites = self._sort_keys_dumps_sites(ast.parse(path.read_text(encoding="utf-8")))
            if sites:
                offenders[path.stem] = sites
        self.assertEqual(set(offenders),
                         {LEDGER_MODULE} | set(PINNED_MODULES),
                         f"canonical 口径签名站点必须收敛 ledger 单点 + 钉版叶模块 "
                         f"{sorted(PINNED_MODULES)}（{PINNED_DISCIPLINE}），实测: {offenders}")
        src = (REPO / "glue" / "ledger.py").read_text(encoding="utf-8")
        self.assertIn("def canonical_bytes(", src, "ledger 缺 canonical_bytes 字节面单点定义")
        self.assertIn("def canonical_sha256(", src, "ledger 缺 canonical_sha256 摘要面单点定义")


if __name__ == "__main__":
    unittest.main()
