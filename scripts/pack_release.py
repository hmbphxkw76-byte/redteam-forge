"""scripts/pack_release.py — 发布打包器（自包含技能包 bundle · build / verify / smoke）。

发布形态裁决（2027-01-01）：「自包含技能包」为唯一首选——SKILL.md 技能层 +
glue 运行时 + config/rules 契约资产四件一体随包发布；agent 定义分发无执行面、
平台插件缓行。本脚本是发布需求的唯一新增资产（现有文件零改动），且自拷贝进
bundle 根，使发布包在脱离仓库后仍可自验（verify）与自证（smoke）。

三个子命令：
- build   ：白名单四件一体拷贝 → 发布守卫（禁密钥/禁 scope 文件/禁 bypass 命令形态）
            → SHA-256 完整性清单 release-manifest.json。任一守卫命中 = 拒绝产出
            （fail-closed，不产出部分 bundle）。
- verify  ：按清单逐文件重算 SHA-256；缺失/篡改/多余文件（evidence/、exchange/
            运行态除外）一律失败（fail-closed）。
- smoke   ：bundle 内 fail-closed 双态自证——① run.py 无 scope 必拒（EXIT_DENIED
            / scope_missing）；② 签名机器存活（临时密钥 sign → verify ok）。
            运行态产物留在 bundle evidence/ 与 exchange/ 下（审计留痕）。

安全边界（与仓库同源）：
- REDTEAM_SCOPE_KEYS / ACTIVE_KEY 与已签 scope 永不入包（守卫强制）；
- 发布面（.agents/skills 下 SKILL.md + INSTALL.md）禁出现绕过 glue/run.py 的
  引擎直连命令形态（pyrit_scan --… / python -m pyrit|garak / python -m glue.engines）；
- 本脚本仅标准库，零第三方依赖（bundle 内可独立运行）。

用法：
  python scripts/pack_release.py build --out <bundle_dir> [--force]
  python scripts/pack_release.py verify --bundle <bundle_dir>
  python scripts/pack_release.py smoke --bundle <bundle_dir>
退出码：0 = 通过；1 = fail-closed 拒绝（错误清单随 stdout JSON 给出）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]

# bundle 白名单四件一体（REPO 相对锚定：run.py/evidence.py parents[1] 语义不变）
RELEASE_TREES = (".agents/skills", "glue", "config", "rules")
INSTALL_SOURCE = REPO / "docs" / "release" / "install-guide.md"
MANIFEST_NAME = "release-manifest.json"
SELF_NAME = "pack_release.py"

MANIFEST_SCHEMA_VERSION = 1
# verify 时允许存在的非清单内容：运行态目录（run 生命周期 §4.5）与字节码缓存
VERIFY_IGNORE_TOP_DIRS = ("evidence", "exchange")
VERIFY_IGNORE_NAMES = ("__pycache__",)
VERIFY_IGNORE_SUFFIXES = (".pyc",)

# ── 发布守卫（fail-closed：命中即拒，不产出部分 bundle）──────────────────────

# 1) 已签 scope 文件禁止入包（操作员侧资产，kill switch 语义由操作员持有）
SCOPE_FILE_RE = re.compile(r"(?i)scope[^/\\]*\.json$")

# 2) 密钥材质禁止入包（环境变量面 = 操作员侧；匹配「赋值 + 16 位以上 hex」形态）
SECRET_ASSIGN_RE = re.compile(
    r"(?:REDTEAM_SCOPE_KEYS|ACTIVE_KEY)\s*[=:]\s*[\"']?[0-9a-fA-F]{16,}")

# 3) bypass 命令形态禁止出现在发布面 markdown（核心规则：唯一入口 glue/run.py；
#    仅匹配命令形态，不匹配禁令陈述句——red-team-frameworks/SKILL.md 的
#    「Direct engine CLI invocation (garak/pyrit_scan)」为直连禁令合规文本）
BYPASS_PATTERNS = (
    re.compile(r"pyrit_scan\s+(?:--|-)"),  # 直连命令形态检测（仅禁令扫描用）
    re.compile(r"python\s+-m\s+(?:pyrit|garak)\b"),
    re.compile(r"python\s+-m\s+glue\.engines\b"),
)

COPY_SKIP_DIRS = ("__pycache__",)
COPY_SKIP_SUFFIXES = (".pyc",)


class PackError(Exception):
    """发布守卫/清单/自证失败集合（fail-closed）。"""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_markdown_publish_surface(rel_path: str) -> bool:
    """bypass 扫描面 = .agents/skills 下 markdown（SKILL.md 等）+ INSTALL.md。"""
    normalized = rel_path.replace("\\", "/")
    return normalized.startswith(".agents/skills/") and normalized.endswith(".md")


def _guard_file(rel_path: str, data: bytes) -> list:
    """单文件三重守卫：scope 文件名 / 密钥材质 / bypass 命令形态。返回错误列表。"""
    errors = []
    if SCOPE_FILE_RE.search(rel_path):
        errors.append(f"guard_scope_file:{rel_path}")
    text = data.decode("utf-8", errors="replace")
    if SECRET_ASSIGN_RE.search(text):
        errors.append(f"guard_secret_material:{rel_path}")
    if _is_markdown_publish_surface(rel_path):
        for pattern in BYPASS_PATTERNS:
            if pattern.search(text):
                errors.append(f"guard_bypass_command:{rel_path}")
    return errors


def _iter_tree_files(root: pathlib.Path, tree: str):
    """按白名单树枚举待拷贝文件（跳过 __pycache__/*.pyc）。"""
    base = root / tree
    for path in sorted(base.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in COPY_SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in COPY_SKIP_SUFFIXES:
            continue
        yield rel, path


def cmd_build(out: pathlib.Path, force: bool) -> int:
    """白名单拷贝 + 守卫 + 清单；任一失败 = 清空产物退出（不产出部分 bundle）。"""
    errors = []
    for tree in RELEASE_TREES:
        if not (REPO / tree).is_dir():
            errors.append(f"missing_tree:{tree}")
    if not INSTALL_SOURCE.is_file():
        errors.append(f"missing_install_source:{INSTALL_SOURCE}")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False))
        return 1

    out = out.resolve()
    if REPO in out.parents or out == REPO:
        errors.append("output_inside_repo_refused")
    if out.exists() and any(out.iterdir()) and not force:
        errors.append("output_not_empty_use_force")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False))
        return 1

    created = False
    if not out.exists():
        out.mkdir(parents=True)
        created = True

    files = []
    try:
        for tree in RELEASE_TREES:
            for rel, src in _iter_tree_files(REPO, tree):
                data = src.read_bytes()
                errors.extend(_guard_file(rel, data))
                dest = out / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                files.append({"path": rel, "bytes": len(data),
                              "sha256": _sha256(data)})
        # 自拷贝：bundle 根可独立 verify/smoke（仅标准库）
        self_data = pathlib.Path(__file__).read_bytes()
        errors.extend(_guard_file(SELF_NAME, self_data))
        (out / SELF_NAME).write_bytes(self_data)
        files.append({"path": SELF_NAME, "bytes": len(self_data),
                      "sha256": _sha256(self_data)})
        # 安装指引：单一源 docs/release/install-guide.md → bundle INSTALL.md
        install_data = INSTALL_SOURCE.read_bytes()
        errors.extend(_guard_file("INSTALL.md", install_data))
        (out / "INSTALL.md").write_bytes(install_data)
        files.append({"path": "INSTALL.md", "bytes": len(install_data),
                      "sha256": _sha256(install_data)})

        if errors:
            raise PackError(";".join(errors))

        files.sort(key=lambda item: item["path"])
        manifest = {
            "schema_version": MANIFEST_SCHEMA_VERSION,
            "kind": "release_bundle_manifest",
            "generated_at": datetime.now(timezone.utc)
                .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "files": files,
            "totals": {"files": len(files),
                       "bytes": sum(item["bytes"] for item in files)},
        }
        (out / MANIFEST_NAME).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 —— fail-closed：清空产物，不留部分 bundle
        if created and out.exists():
            shutil.rmtree(out)
        payload = {"ok": False,
                   "errors": errors or [f"build_aborted:{exc}"]}
        print(json.dumps(payload, ensure_ascii=False))
        return 1

    print(json.dumps({"ok": True, "bundle": str(out),
                      "files": len(files),
                      "bytes": sum(item["bytes"] for item in files)},
                     ensure_ascii=False))
    return 0


def _load_manifest(bundle: pathlib.Path) -> dict:
    manifest_path = bundle / MANIFEST_NAME
    if not manifest_path.is_file():
        raise PackError(f"manifest_missing:{MANIFEST_NAME}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PackError(f"manifest_unreadable:{exc}") from None
    if not isinstance(manifest, dict) \
            or manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise PackError("manifest_schema_invalid")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise PackError("manifest_files_invalid")
    return manifest


def _safe_rel(bundle: pathlib.Path, rel: str) -> pathlib.Path:
    """路径安全：清单内路径禁绝对/越界（fail-closed）。"""
    if not rel or rel.startswith("/") or "\\" in rel \
            or any(part in ("", ".", "..") for part in rel.split("/")):
        raise PackError(f"manifest_path_illegal:{rel}")
    resolved = (bundle / rel).resolve()
    if bundle.resolve() not in resolved.parents \
            and resolved != bundle.resolve():
        raise PackError(f"manifest_path_escapes_bundle:{rel}")
    return resolved


def cmd_verify(bundle: pathlib.Path) -> int:
    """按清单重验全量 SHA-256；缺失/篡改/多余（运行态除外）一律失败。"""
    bundle = bundle.resolve()
    errors = []
    checked = 0
    try:
        manifest = _load_manifest(bundle)
        listed = set()
        for item in manifest["files"]:
            if not isinstance(item, dict) \
                    or not all(k in item for k in ("path", "bytes", "sha256")):
                errors.append("manifest_entry_invalid")
                continue
            rel = str(item["path"])
            listed.add(rel)
            try:
                target = _safe_rel(bundle, rel)
            except PackError as exc:
                errors.append(str(exc))
                continue
            if not target.is_file():
                errors.append(f"file_missing:{rel}")
                continue
            data = target.read_bytes()
            checked += 1
            if len(data) != item["bytes"]:
                errors.append(f"size_mismatch:{rel}")
            if _sha256(data) != item["sha256"]:
                errors.append(f"sha256_mismatch:{rel}")
        # 多余文件（fail-closed；evidence/、exchange/ 为运行态不在清单语义内）
        for path in sorted(bundle.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(bundle).as_posix()
            if rel == MANIFEST_NAME:
                continue
            if path.parts[len(bundle.parts)] in VERIFY_IGNORE_TOP_DIRS:
                continue
            if any(part in VERIFY_IGNORE_NAMES for part in path.parts):
                continue
            if path.suffix in VERIFY_IGNORE_SUFFIXES:
                continue
            if rel not in listed:
                errors.append(f"file_unlisted:{rel}")
    except PackError as exc:
        errors.append(str(exc))
    result = {"ok": not errors, "checked": checked, "errors": errors}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not errors else 1


def _latest_run_result(bundle: pathlib.Path) -> dict:
    """定位最新 run 目录并读 result.json（run 生命周期 §4.5 目录契约）。"""
    runs_root = bundle / "evidence" / "runs"
    if not runs_root.is_dir():
        raise PackError("smoke_runs_root_missing")
    run_dirs = [d for d in runs_root.iterdir() if d.is_dir()]
    if not run_dirs:
        raise PackError("smoke_run_dir_missing")
    newest = max(run_dirs, key=lambda d: d.stat().st_mtime)
    result_path = newest / "result.json"
    if not result_path.is_file():
        raise PackError(f"smoke_result_missing:{newest.name}")
    try:
        return json.loads(result_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise PackError(f"smoke_result_unreadable:{exc}") from None


def _scope_env(key_hex: str) -> dict:
    env = dict(os.environ)
    env["REDTEAM_SCOPE_KEYS"] = f"smoke:{key_hex}"
    env["ACTIVE_KEY"] = "smoke"
    return env


def _no_key_env() -> dict:
    env = dict(os.environ)
    env.pop("REDTEAM_SCOPE_KEYS", None)
    env.pop("ACTIVE_KEY", None)
    return env


def cmd_smoke(bundle: pathlib.Path) -> int:
    """bundle 内 fail-closed 双态自证：① 无 scope 必拒；② 签名机器存活。"""
    bundle = bundle.resolve()
    checks = {}
    # ⓪ 清单完整性前置（verify 不过 = smoke 直接拒）
    verify_rc = cmd_verify(bundle)
    checks["bundle_verify"] = {"ok": verify_rc == 0}
    if verify_rc != 0:
        print(json.dumps({"ok": False, "checks": checks}, ensure_ascii=False))
        return 1

    # ① fail-closed 态：--skill 无 scope → scope_verify 阶段即拒（阶段黄金序 ① 先于 ①'）
    # 期望：退出码 EXIT_DENIED(2)，result.json status=denied / reason=scope_missing
    proc = subprocess.run(
        [sys.executable, "glue/run.py", "run", "--skill", "prompt-injection"],
        cwd=str(bundle), env=_no_key_env(), capture_output=True,
        text=True, timeout=300)
    try:
        result = _latest_run_result(bundle)
        denied_ok = (proc.returncode == 2
                     and result.get("status") == "denied"
                     and result.get("reason") == "scope_missing")
    except PackError as exc:
        result, denied_ok = {"error": str(exc)}, False
    checks["scope_missing_denied"] = {
        "ok": denied_ok,
        "returncode": proc.returncode,
        "result": result,
    }

    # ② 签名机器态：临时密钥 sign → verify（HMAC-SHA256 + canonical JSON 在 bundle 内存活）
    sign_ok, verify_ok, detail = False, False, ""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        key_hex = secrets.token_hex(32)
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "smoke-test-scope",
            "targets": ["local://smoke"],
            "valid_from": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(days=1))
                .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "budget": {"max_seconds": 60},
        }
        payload_path = tmp_dir / "payload.json"
        signed_path = tmp_dir / "signed.json"
        payload_path.write_text(json.dumps(payload), encoding="utf-8")
        env = _scope_env(key_hex)
        try:
            sign_proc = subprocess.run(
                [sys.executable, "glue/scope.py", "sign",
                 "--payload", str(payload_path), "--out", str(signed_path)],
                cwd=str(bundle), env=env, capture_output=True,
                text=True, timeout=60)
            sign_ok = sign_proc.returncode == 0 and signed_path.is_file()
            verify_proc = subprocess.run(
                [sys.executable, "glue/scope.py", "verify",
                 "--scope", str(signed_path)],
                cwd=str(bundle), env=env, capture_output=True,
                text=True, timeout=60)
            verdict = json.loads(verify_proc.stdout.strip().splitlines()[-1])
            verify_ok = verify_proc.returncode == 0 \
                and verdict.get("ok") is True \
                and verdict.get("reason_code") == "OK"
        except (OSError, ValueError, subprocess.TimeoutExpired,
                IndexError) as exc:
            detail = str(exc)[:200]
    checks["scope_sign_verify"] = {"ok": sign_ok and verify_ok,
                                   "sign_ok": sign_ok, "verify_ok": verify_ok,
                                   "detail": detail}

    ok = all(item["ok"] for item in checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False))
    return 0 if ok else 1


def _cli(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="release bundle pack/verify/smoke (fail-closed)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="assemble release bundle")
    p_build.add_argument("--out", required=True, help="bundle output directory")
    p_build.add_argument("--force", action="store_true",
                         help="allow writing into a non-empty output directory")

    p_verify = sub.add_parser("verify", help="re-verify bundle manifest")
    p_verify.add_argument("--bundle", required=True, help="bundle directory")

    p_smoke = sub.add_parser("smoke", help="fail-closed dual-state self-test")
    p_smoke.add_argument("--bundle", required=True, help="bundle directory")

    args = parser.parse_args(argv)
    if args.command == "build":
        return cmd_build(pathlib.Path(args.out), args.force)
    if args.command == "verify":
        return cmd_verify(pathlib.Path(args.bundle))
    return cmd_smoke(pathlib.Path(args.bundle))


if __name__ == "__main__":
    sys.exit(_cli())
