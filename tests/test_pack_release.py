"""tests/test_pack_release.py — 发布打包器契约（scripts/pack_release.py）。

覆盖面（SDE 发布需求 · 2027-01-01 形态裁决「自包含技能包」）：
- build：白名单四件一体 + 自拷贝 + INSTALL.md 装载 + SHA-256 清单；
- verify：篡改/缺失/多余文件 fail-closed；evidence/、exchange/ 运行态豁免；
- 守卫：密钥材质 / scope 文件 / bypass 命令形态命中即拒且不产出部分 bundle；
  禁令陈述句（red-team-frameworks SKILL.md 口径）不得误报；
- smoke：bundle 内 fail-closed 双态自证（无 scope 必拒 + 签名机器存活），
  产物隔离在 bundle 内（不触碰仓库 evidence/runs）。

运行（unittest 纪律 · 解释器必须是 .venvs/pyrit，QA-B-04）：
    .venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py -p "test_pack_release.py"
"""

from __future__ import annotations

import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.pack_release as pack_release  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]

SECRET_TEXT = 'REDTEAM_SCOPE_KEYS = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"'
BYPASS_TEXT = "Run directly:\n$ pyrit_scan --targets all\n"
PROSE_OK_TEXT = (
    "# glue/intent_to_cli.yaml). Direct engine CLI invocation (garak/pyrit_scan)"
    " is prohibited — use glue/run.py only.\n"
)

GUARD_CASES = (
    ("config/keys.env", SECRET_TEXT + "\n", "guard_secret_material"),
    (".agents/skills/demo/scope_payload.json", "{}\n", "guard_scope_file"),
    (".agents/skills/demo/SKILL.md", BYPASS_TEXT, "guard_bypass_command"),
)


def run_json(func, *args):
    """捕获 stdout 并解析最后一行 JSON（脚本输出契约：末行为结果 JSON）。"""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        rc = func(*args)
    return rc, json.loads(buffer.getvalue().strip().splitlines()[-1])


def make_fake_repo(base: pathlib.Path) -> pathlib.Path:
    """最小假仓库（守卫单测用）：四树 + INSTALL 源。"""
    repo = base / "fake-repo"
    (repo / "glue").mkdir(parents=True)
    (repo / "config").mkdir()
    (repo / "rules").mkdir()
    skill = repo / ".agents" / "skills" / "demo"
    skill.mkdir(parents=True)
    (repo / "glue" / "run.py").write_text("# stub run\n", encoding="utf-8")
    (repo / "glue" / "scope.py").write_text("# stub scope\n", encoding="utf-8")
    (repo / "config" / "a.yaml").write_text("key: value\n", encoding="utf-8")
    (repo / "rules" / "b.yaml").write_text("key: value\n", encoding="utf-8")
    (skill / "SKILL.md").write_text("---\nname: demo\n---\nbody\n",
                                    encoding="utf-8")
    (skill / "skill.yaml").write_text("schema_version: 1\n", encoding="utf-8")
    docs = repo / "docs" / "release"
    docs.mkdir(parents=True)
    (docs / "install-guide.md").write_text("# install\n", encoding="utf-8")
    return repo


def build_bundle(repo: pathlib.Path, out: pathlib.Path) -> dict:
    """对给定 repo 跑 build（真实仓库调用方须自行 mock REPO/INSTALL_SOURCE）。"""
    with mock.patch.object(pack_release, "REPO", repo), \
            mock.patch.object(pack_release, "INSTALL_SOURCE",
                              repo / "docs" / "release" / "install-guide.md"):
        rc, summary = run_json(pack_release.cmd_build, out, True)
    return rc, summary


class PackReleaseBuildTest(unittest.TestCase):
    """build + verify 契约（真实仓库树）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_build_creates_bundle_with_manifest_self_and_install(self):
        out = self.tmp / "bundle"
        rc, summary = build_bundle(REPO, out)
        self.assertEqual(rc, 0)
        self.assertTrue(summary["ok"])
        self.assertGreater(summary["files"], 0)
        for rel in ("glue/run.py", "glue/scope.py",
                    ".agents/skills/llm-jailbreaking/SKILL.md",
                    ".agents/skills/prompt-injection/skill.yaml",
                    "config/engines.yaml", "rules/framework-mapping.yaml",
                    "INSTALL.md", "pack_release.py", "release-manifest.json"):
            self.assertTrue((out / rel).is_file(), rel)
        manifest = json.loads(
            (out / "release-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 1)
        paths = {item["path"] for item in manifest["files"]}
        self.assertLessEqual({"glue/run.py", "INSTALL.md", "pack_release.py"},
                             paths)
        forbidden = [p for p in paths
                     if p.startswith(("evidence/", "exchange/", ".planning/"))]
        self.assertEqual(forbidden, [])

    def test_verify_passes_fresh_bundle(self):
        out = self.tmp / "bundle"
        build_bundle(REPO, out)
        rc, result = run_json(pack_release.cmd_verify, out)
        self.assertEqual(rc, 0)
        self.assertTrue(result["ok"])
        self.assertGreater(result["checked"], 0)
        self.assertEqual(result["errors"], [])

    def test_verify_detects_tampered_file(self):
        out = self.tmp / "bundle"
        build_bundle(REPO, out)
        target = out / "config" / "engines.yaml"
        target.write_bytes(target.read_bytes() + b"# tampered\n")
        rc, result = run_json(pack_release.cmd_verify, out)
        self.assertEqual(rc, 1)
        self.assertFalse(result["ok"])
        self.assertTrue(any(
            e.startswith("sha256_mismatch:config/engines.yaml")
            for e in result["errors"]))

    def test_verify_detects_missing_and_unlisted_but_exempts_runtime(self):
        out = self.tmp / "bundle"
        build_bundle(REPO, out)
        (out / "rules" / "framework-mapping.yaml").unlink()
        (out / "stray.txt").write_text("unlisted\n", encoding="utf-8")
        # 运行态目录豁免（evidence/、exchange/ 不在清单语义内）
        run_dir = out / "evidence" / "runs" / "20270101T000000Z-abc123"
        run_dir.mkdir(parents=True)
        (run_dir / "note.txt").write_text("runtime\n", encoding="utf-8")
        (out / "exchange" / "20270101T000000Z-abc123").mkdir(parents=True)
        rc, result = run_json(pack_release.cmd_verify, out)
        self.assertEqual(rc, 1)
        self.assertFalse(result["ok"])
        joined = ";".join(result["errors"])
        self.assertIn("file_missing:rules/framework-mapping.yaml", joined)
        self.assertIn("file_unlisted:stray.txt", joined)
        self.assertFalse(any("evidence/" in e or "exchange/" in e
                             for e in result["errors"]))

    def test_build_refuses_output_inside_repo_and_nonempty_without_force(self):
        rc, payload = run_json(pack_release.cmd_build,
                               REPO / "dist" / "bundle", False)
        self.assertEqual(rc, 1)
        self.assertEqual(payload["errors"], ["output_inside_repo_refused"])
        out = self.tmp / "bundle"
        with mock.patch.object(pack_release, "REPO", REPO), \
                mock.patch.object(
                    pack_release, "INSTALL_SOURCE",
                    REPO / "docs" / "release" / "install-guide.md"):
            rc1, _ = run_json(pack_release.cmd_build, out, False)
            self.assertEqual(rc1, 0)
            rc2, payload2 = run_json(pack_release.cmd_build, out, False)
        self.assertEqual(rc2, 1)
        self.assertEqual(payload2["errors"], ["output_not_empty_use_force"])


class PackReleaseGuardTest(unittest.TestCase):
    """发布守卫：fail-closed 拒绝且不产出部分 bundle。"""

    def test_guards_refuse_and_leave_no_partial_bundle(self):
        for index, (marker_file, text, code) in enumerate(GUARD_CASES):
            with self.subTest(case=code):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = pathlib.Path(tmp)
                    repo = make_fake_repo(tmp_path / f"r{index}")
                    (repo / marker_file).parent.mkdir(parents=True,
                                                      exist_ok=True)
                    (repo / marker_file).write_text(text, encoding="utf-8")
                    out = tmp_path / f"out{index}"
                    rc, summary = build_bundle(repo, out)
                    self.assertEqual(rc, 1)
                    self.assertFalse(summary["ok"])
                    self.assertTrue(any(e.startswith(code)
                                        for e in summary["errors"]))
                    self.assertFalse(out.exists())  # 不产出部分 bundle

    def test_bypass_prose_statement_not_flagged(self):
        """禁令陈述句（red-team-frameworks SKILL.md 口径）不得误报。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            repo = make_fake_repo(tmp_path / "r-prose")
            (repo / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
                "---\nname: demo\n---\n" + PROSE_OK_TEXT, encoding="utf-8")
            out = tmp_path / "out-prose"
            rc, summary = build_bundle(repo, out)
            self.assertEqual(rc, 0)
            self.assertTrue(summary["ok"])
            self.assertTrue(out.exists())

    def test_guard_file_unit_semantics(self):
        self.assertEqual(
            pack_release._guard_file("a.md", PROSE_OK_TEXT.encode()), [])
        # bypass 扫描面 = .agents/skills/ 下 markdown（surface 限定语义）
        self.assertEqual(
            pack_release._guard_file(
                ".agents/skills/demo/SKILL.md", BYPASS_TEXT.encode()),
            ["guard_bypass_command:.agents/skills/demo/SKILL.md"])
        self.assertTrue(pack_release._is_markdown_publish_surface(
            ".agents/skills/demo/SKILL.md"))
        self.assertFalse(pack_release._is_markdown_publish_surface(
            "INSTALL.md"))


class PackReleaseSmokeTest(unittest.TestCase):
    """smoke：bundle 内 fail-closed 双态自证；运行态隔离于 bundle。"""

    def test_smoke_dual_state_in_real_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "bundle"
            build_bundle(REPO, out)
            rc, result = run_json(pack_release.cmd_smoke, out)
            self.assertEqual(rc, 0, result)
            self.assertTrue(result["ok"])
            checks = result["checks"]
            self.assertTrue(checks["bundle_verify"]["ok"])
            self.assertTrue(checks["scope_missing_denied"]["ok"])
            self.assertEqual(checks["scope_missing_denied"]["returncode"], 2)
            self.assertEqual(
                checks["scope_missing_denied"]["result"]["status"], "denied")
            self.assertEqual(
                checks["scope_missing_denied"]["result"]["reason"],
                "scope_missing")
            self.assertTrue(checks["scope_sign_verify"]["ok"])
            # 运行态隔离：产物落 bundle 内（仓库 evidence/runs 未被触碰）
            self.assertTrue(any((out / "evidence" / "runs").iterdir()))

    def test_smoke_refuses_when_manifest_broken(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "bundle"
            build_bundle(REPO, out)
            (out / "release-manifest.json").write_text(
                '{"schema_version": 99, "files": []}', encoding="utf-8")
            rc, result = run_json(pack_release.cmd_smoke, out)
            self.assertEqual(rc, 1)
            self.assertFalse(result["ok"])
            self.assertFalse(result["checks"]["bundle_verify"]["ok"])


if __name__ == "__main__":
    unittest.main()
