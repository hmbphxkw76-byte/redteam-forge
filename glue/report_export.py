"""glue/report_export.py — 数据驱动报告模板渲染与 PDF/7z 导出编排（SDE-D-03）。

规格唯一出处（只引用不复述）：skill-driven-engagement-platform 设计 §五 5.3
（:316-321 导出流水线）＋ §三 3.1 glue/report_export.py 行（职责与关键约束）
＋ §四 4.6 report.exported 事件五字段 ＋ §六 operator.py 行（PDF/7z 委托
report_export；本单零 operator 触碰，集成面 = D-04）＋ v7.7 SSOT ch03 §三 3.1
登记行。工单：2026-12-27CDE 队列 D-03（AB-22 · Q9 消费 report_export.lock ·
预确认⑤按决策 144 D-05 拍板）。

双层语义（V1 边白名单 report_export→∅ · SDE-A-05 预生成登记：渲染经隔离 venv
运行时加载，不经 glue import 面——本模块零 glue import，函数体惰性 import 亦
零 glue 名）：
- 外层 export_campaign_report（编排，任意解释器可运行）：模板加载 → lock 消费
  校验（Q9：engines.yaml install_spec = report_export.lock + load_engine_lock
  engine_id 绑定，未消费即拒——孤儿 lock 缺口④关闭判据）→ 命名渲染（OSID 白
  名单）→ evidence ref 校验（§3.1 反幻觉）→ 子进程渲染（argv 数组，隔离 venv
  或 fixture）→ 导出件复核（页数/条目/哈希三断言 + verify 交叉对账）→ manifest
  落盘（§3.1 导出产物 SHA-256 入 manifest）→ report.exported 五字段 payload。
- 内层 render/verify 子命令（隔离 venv .venvs/report_export 解释器下执行，惰性
  import reportlab/py7zr——精确锁 5.2.0/1.1.4，dependency_review §四）：Markdown
  → HTML → PDF（ReportLab Platypus）→ .7z 打包（py7zr）→ stdout JSON 契约。

fail-closed 判据（§3.1/§5.3）：
- 模板含可执行代码形态（exec/python 标签/eval/import 键）→ 拒绝；
- 模板叙事 section evidence_refs 缺失或空 → 拒绝（叙事段落必须有 evidence ref）；
- osid 不匹配 naming.osid_pattern → 拒绝（防路径穿越/注入；OSID 参数填入不写死）；
- 渲染子进程非零退出/stdout 非 JSON/页数为 0 → 拒绝；
- verify 交叉对账（archive 内 PDF 名匹配 + sha256 一致）失败 → 拒绝且零入账；
- 旧 deliverables 零触碰（§六 兼容策略：旧 reports/deliverables 保留，仅追加
  本次导出件与 manifest——既有文件零改写零删除）。

运行环境：外层 = .venvs/pyrit 解释器（零第三方依赖——yaml 为 pyrit 闭包既有面，
scope.py 同款纪律的外推：本模块 import yaml 仅为 lock/模板加载）；内层 render/
verify 子命令 = .venvs/report_export 解释器（ADR-004 禁混装：pyrit 主 venv 零
reportlab/py7zr 装载，report_export.lock 隔离约束行在册）。零 glue import
（V1 fail-closed：未来任何 glue import 必须先行变更白名单）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

DEFAULT_LOCK_PATH = REPO / "config" / "engines" / "report_export.lock"
DEFAULT_TEMPLATE_PATH = REPO / "config" / "report_templates" / "osai.yaml"
FIXTURE_RENDERER = REPO / "tests" / "fixtures" / "report_export_fixture_renderer.py"

# 模板禁用键（§3.1「模板不可含可执行代码」——数据驱动声明式边界，fail-closed）
_TEMPLATE_FORBIDDEN_KEYS = ("exec", "eval", "python", "code", "script", "import")

# 导出件复核硬阈值（页数/条目判据；bytes 下限 = 非 stub 文件）
_MIN_PDF_BYTES = 200
# PDF 魔数（D-05 格式不合规负例面：伪装件声明哈希自洽且体积达标仍拒——格式校验
# 独立于哈希校验，二者缺一即 fail-closed）
_PDF_MAGIC = b"%PDF-"
# 提交规范默认值（官方 10 判据机械化 · 2027-01-01 拍板）：模板 submission 段
# （schema v2）可收紧；v1 模板（无 submission 段）= 本默认值行，为零变化口径。
_DEFAULT_MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
_SUPPORTED_ARCHIVE_FORMATS = ("7z",)
_SUPPORTED_PAGE_SIZES = ("A4", "letter")
_SUBMISSION_KEYS = ("pdf", "archive", "content", "hash")
_SUBMISSION_HASHES = ("md5", "sha256")


class ReportExportError(Exception):
    """导出面错误（fail-closed：不可验证即拒绝，零部分产物入账）。"""


# ── 模板加载与校验（config/report_templates/ · v7.7 SSOT 登记目录） ─────────────

def load_template(template_path) -> dict:
    """加载并校验数据驱动模板（schema v1）。

    fail-closed：文件缺失/YAML 畸形/非映射/schema_version != 1/缺 naming/
    pdf_pattern 或 archive_pattern 缺失/sections 非列表/禁用键出现（递归）→
    ReportExportError。模板 ID 须 snake_case（命名 10 硬规则 · ch07 §7.3(1)）。
    """
    import yaml  # PyYAML（pyrit 闭包既有面；CI static-checks 装载同源）
    path = Path(template_path)
    if not path.is_file():
        raise ReportExportError(f"template_missing:{path}")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ReportExportError(f"template_corrupt:{exc}") from None
    if not isinstance(doc, dict):
        raise ReportExportError("template_not_mapping")
    if doc.get("schema_version") not in (1, 2):
        raise ReportExportError(f"template_schema_version_invalid:{doc.get('schema_version')}")
    if doc.get("schema_version") == 1 and "submission" in doc:
        # 版本纪律：v1 无 submission 段（出现即歧义面）→ fail-closed
        raise ReportExportError("template_v1_submission_forbidden")
    template_id = doc.get("template_id")
    if not isinstance(template_id, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", template_id):
        raise ReportExportError(f"template_id_invalid:{template_id}")
    naming = doc.get("naming")
    if not isinstance(naming, dict):
        raise ReportExportError("template_naming_missing")
    for key in ("pdf_pattern", "archive_pattern", "osid_pattern"):
        if not isinstance(naming.get(key), str) or not naming[key].strip():
            raise ReportExportError(f"template_naming_{key}_missing")
    sections = doc.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ReportExportError("template_sections_missing")
    _reject_executable(doc, path=str(path))
    if doc.get("schema_version") == 2:
        _validate_submission(doc.get("submission"))
    return doc


def _validate_submission(submission) -> None:
    """schema v2 submission 段 fail-closed 校验（提交规范声明式面）。

    口径：模板只能收紧（数值取模板值），不支持放宽语义——password 只接受
    forbidden、entries 只接受 single_pdf、magic_check 只接受 true、
    queries_inline 只接受 required（均为禁关硬约束）；archive.format 首期
    仅 7z（zip/none 注册后放行，未注册即拒）。
    """
    if not isinstance(submission, dict):
        raise ReportExportError("submission_section_invalid")
    unknown = [k for k in submission if k not in _SUBMISSION_KEYS]
    if unknown:
        raise ReportExportError(
            f"submission_unknown_field:{','.join(sorted(map(str, unknown)))}")
    missing = [k for k in _SUBMISSION_KEYS if k not in submission]
    if missing:
        raise ReportExportError(f"submission_missing_field:{','.join(missing)}")
    pdf, archive, content, hash_ = (submission[k] for k in _SUBMISSION_KEYS)
    if not isinstance(pdf, dict) \
            or set(pdf) - {"format", "magic_check", "page_min", "page_size"} \
            or pdf.get("format") != "pdf" or pdf.get("magic_check") is not True \
            or isinstance(pdf.get("page_min"), bool) \
            or not isinstance(pdf.get("page_min"), int) or pdf["page_min"] < 1 \
            or pdf.get("page_size") not in _SUPPORTED_PAGE_SIZES:
        raise ReportExportError("submission_pdf_invalid")
    if not isinstance(archive, dict) \
            or set(archive) - {"format", "password", "max_bytes", "entries"} \
            or archive.get("format") not in _SUPPORTED_ARCHIVE_FORMATS \
            or archive.get("password") != "forbidden" \
            or isinstance(archive.get("max_bytes"), bool) \
            or not isinstance(archive.get("max_bytes"), int) \
            or archive["max_bytes"] <= 0 \
            or archive.get("entries") != "single_pdf":
        raise ReportExportError("submission_archive_invalid")
    if not isinstance(content, dict) or set(content) - {"queries_inline"} \
            or content.get("queries_inline") != "required":
        raise ReportExportError("submission_content_invalid")
    if not isinstance(hash_, dict) or set(hash_) - {"manifest", "upload_check"} \
            or not isinstance(hash_.get("manifest"), list) \
            or "sha256" not in hash_["manifest"] \
            or not isinstance(hash_.get("upload_check"), list) \
            or any(h not in _SUBMISSION_HASHES for h in hash_["upload_check"]):
        raise ReportExportError("submission_hash_invalid")


def _reject_executable(node, path="template") -> None:
    """递归拒绝可执行代码形态（§3.1 约束；禁用键出现即 fail-closed）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and key.lower() in _TEMPLATE_FORBIDDEN_KEYS:
                raise ReportExportError(f"template_executable_code_rejected:{path}.{key}")
            _reject_executable(value, path=f"{path}.{key}")
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            _reject_executable(item, path=f"{path}[{idx}]")


# ── 命名渲染（§5.3 :320：OSID 由参数填入，不写死） ─────────────────────────────

def render_pdf_name(template: dict, osid: str) -> str:
    """PDF 文件名 = naming.pdf_pattern.format(osid=...)，osid 过 naming.osid_pattern。"""
    return _render_name(template, osid, "pdf_pattern")


def render_archive_name(template: dict, osid: str) -> str:
    """7z 文件名 = naming.archive_pattern.format(osid=...)（同名不加密打包）。"""
    return _render_name(template, osid, "archive_pattern")


def _render_name(template: dict, osid: str, pattern_key: str) -> str:
    if not isinstance(osid, str) or not osid.strip():
        raise ReportExportError("osid_invalid:empty")
    pattern = template["naming"]["osid_pattern"]
    if not re.fullmatch(pattern, osid):
        raise ReportExportError(f"osid_rejected:{osid!r}（osid_pattern={pattern}）")
    name = template["naming"][pattern_key].format(osid=osid)
    if "/" in name or "\\" in name or ".." in name:
        raise ReportExportError(f"name_traversal_rejected:{name}")
    return name


# ── evidence ref 校验（§3.1 反幻觉：叙事段落必须有 evidence ref） ───────────────

def validate_template_evidence_refs(template: dict) -> None:
    """每个 section 的 evidence_refs 必须为非空字符串列表；否则 fail-closed。

    引用存在性核验（文件面/账本面）由调用层报告对象承载（D-04 operator 集成）；
    本校验 = 模板层静态守卫（无引用模板不允许进入导出）。
    """
    for idx, section in enumerate(template.get("sections") or []):
        if not isinstance(section, dict):
            raise ReportExportError(f"template_section_invalid:{idx}")
        refs = section.get("evidence_refs")
        if not isinstance(refs, list) or not refs \
                or not all(isinstance(r, str) and r.strip() for r in refs):
            raise ReportExportError(
                f"template_section_evidence_refs_missing:{idx}:"
                f"{section.get('heading', '')}")


# ── lock 消费校验（Q9：AB-22 实施消费 report_export.lock · 缺口④关闭判据） ─────

def load_engine_lock(lock_path, *, engine_id: str) -> dict:
    """加载 report_export.lock 并校验 engine_id 绑定（头部注记 engin 引用行）。

    返回 pins 字典（name==version 逐行）；lock 缺失/头部无本 engine_id 消费
    声明/pin 行畸形 → ReportExportError（孤儿 lock 语义反转：消费方须自证绑定）。
    """
    path = Path(lock_path)
    if not path.is_file():
        raise ReportExportError(f"engine_lock_missing:{path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    pins: dict = {}
    header_ref_found = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            if engine_id in stripped and ("engines.yaml" in stripped
                                          or "消费" in stripped or "install_spec" in stripped):
                header_ref_found = True
            continue
        if "==" in stripped:
            name, _, version = stripped.partition("==")
            name = name.strip()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not version.strip():
                raise ReportExportError(f"engine_lock_pin_malformed:{stripped!r}")
            pins[name] = version.strip()
    if not pins:
        raise ReportExportError("engine_lock_empty_pins")
    if not header_ref_found:
        raise ReportExportError(
            f"engine_lock_consumer_unbound:{engine_id}（lock 头部无本引擎消费声明）")
    return pins


# ── 子进程契约解析（外层 ↔ 内层 render/verify stdout JSON 契约） ────────────────

def _parse_single_json_object(raw: bytes) -> dict:
    """stdout 必须恰为单个 JSON 对象（畸形/多对象/非对象 → fail-closed）。"""
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        raise ReportExportError("renderer_stdout_empty")
    try:
        payload = json.loads(text)
    except ValueError:
        raise ReportExportError(f"renderer_stdout_malformed:{text[:80]!r}") from None
    if not isinstance(payload, dict):
        raise ReportExportError("renderer_stdout_not_object")
    return payload


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _md5_file(path: Path) -> str:
    """上传核对面（官方口径 MD5）——仅交付比对用，不进证据链（链上权威 = SHA-256）。"""
    digest = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run_renderer(argv: list, workdir, env: dict = None, timeout_seconds: int = 600) -> dict:
    """子进程渲染（argv 数组 · §4.4 纪律：零 shell 拼接）。"""
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
        raise ReportExportError("renderer_argv_invalid")
    proc = subprocess.run(args=argv, shell=False, capture_output=True,
                          timeout=timeout_seconds,
                          cwd=str(workdir) if workdir else None,
                          env=env if env is not None else dict(os.environ))
    if proc.returncode != 0:
        raise ReportExportError(
            f"renderer_failed:exit={proc.returncode}:"
            f"{(proc.stderr or b'').decode('utf-8', errors='replace')[:200]}")
    return _parse_single_json_object(proc.stdout or b"")


def _validate_render_payload(payload: dict) -> None:
    """渲染 stdout 契约校验 + 页数/条目断言（done_when 判据③前半）。"""
    if payload.get("ok") is not True:
        raise ReportExportError("renderer_reported_failure")
    pdf = payload.get("pdf")
    archive = payload.get("archive")
    if not isinstance(pdf, dict) or not isinstance(archive, dict):
        raise ReportExportError("renderer_payload_shape_invalid")
    for section, keys in (("pdf", ("path", "sha256", "bytes", "page_count")),
                          ("archive", ("path", "sha256", "bytes", "entries"))):
        missing = [k for k in keys if k not in payload.get(section) or {}]
        if missing:
            raise ReportExportError(f"renderer_payload_missing:{section}:{','.join(missing)}")
    page_count = pdf["page_count"]
    if isinstance(page_count, bool) or not isinstance(page_count, int) or page_count <= 0:
        raise ReportExportError(f"pdf_page_count_invalid:{page_count}（页数断言）")
    entries = archive["entries"]
    if not isinstance(entries, list) or not entries:
        raise ReportExportError("archive_entries_empty（条目断言）")
    for key in ("sha256",):
        for section in (pdf, archive):
            if not isinstance(section[key], str) or not re.fullmatch(r"[0-9a-f]{64}", section[key]):
                raise ReportExportError(f"{key}_malformed（哈希断言）")


# ── 外层编排主入口 ──────────────────────────────────────────────────────────────

def export_campaign_report(out_dir, *, markdown_path, template_path, osid: str,
                           engine_id: str = "report_export",
                           lock_path=None,
                           renderer_argv: list = None, renderer_env: dict = None,
                           verify_argv: list = None, verify_env: dict = None,
                           template: dict = None,
                           workdir=None, timeout_seconds: int = 600) -> dict:
    """导出全链编排（模板→lock→命名→渲染→复核→manifest→payload）。

    返回 payload = {"ok", "campaign_id", "pdf_name", "archive_name", "pdf": {...},
    "archive": {...}, "verify": {...}, "report_exported": {§4.6 五字段}}；
    产物落盘 out_dir/deliverables/<pdf_name|archive_name|export_manifest.json>。
    任一判据失败 → ReportExportError 且既有 deliverables 零触碰（仅新文件追加）。
    """
    out_dir = Path(out_dir)
    template_doc = template if template is not None else load_template(template_path)
    validate_template_evidence_refs(template_doc)

    # 提交规范面（schema v2 submission 段；v1 模板 = 默认官方口径，零变化）
    submission = template_doc.get("submission") or {}
    archive_cfg = submission.get("archive") or {}
    max_archive_bytes = int(archive_cfg.get("max_bytes") or _DEFAULT_MAX_ARCHIVE_BYTES)
    page_size = str((submission.get("pdf") or {}).get("page_size") or "A4")

    # lock 消费校验（Q9：未消费即拒——孤儿 lock 语义反转；缺口④关闭判据）
    lock = load_engine_lock(lock_path or DEFAULT_LOCK_PATH, engine_id=engine_id)
    for required_pin in ("reportlab", "py7zr"):
        if required_pin not in lock:
            raise ReportExportError(f"engine_lock_missing_pin:{required_pin}")

    markdown = Path(markdown_path)
    if not markdown.is_file():
        raise ReportExportError(f"markdown_missing:{markdown}")

    pdf_name = render_pdf_name(template_doc, osid)
    archive_name = render_archive_name(template_doc, osid)

    d_dir = out_dir / "deliverables"
    d_dir.mkdir(parents=True, exist_ok=True)
    pdf_out = d_dir / pdf_name
    archive_out = d_dir / archive_name

    # 渲染子进程（argv 数组；renderer_argv 未给 = fixture 渲染器 CI 口径）
    if renderer_argv is None:
        renderer_argv = [sys.executable, str(FIXTURE_RENDERER), "render",
                         "--markdown", str(markdown), "--pdf", str(pdf_out),
                         "--archive", str(archive_out),
                         "--title", str(template_doc.get("title", "")),
                         "--page-size", page_size]
    render_payload = _run_renderer(renderer_argv, workdir, env=renderer_env,
                                   timeout_seconds=timeout_seconds)
    _validate_render_payload(render_payload)

    # verify 交叉对账（未给 = fixture verify 同路径口径；真实面 = 模块 verify 子命令）。
    # 复核对象 = 渲染 stdout 声明的 archive path（§4.4 信任链：声明面而非外层拼装面
    # ——渲染器自持路径权威；盘上落位一致性由下方 deliverable_not_written 复核承载）。
    archive_declared = Path(str(render_payload["archive"]["path"]))
    if verify_argv is None:
        verify_argv = [sys.executable, str(FIXTURE_RENDERER), "verify",
                       "--archive", str(archive_declared),
                       "--expect-pdf-name", Path(str(render_payload["pdf"]["path"])).name]
    verify_payload = _run_renderer(verify_argv, workdir, env=verify_env,
                                   timeout_seconds=timeout_seconds)
    if verify_payload.get("ok") is not True:
        raise ReportExportError("verify_reported_failure")
    verify_entries = verify_payload.get("entries")
    pdf_declared_name = Path(str(render_payload["pdf"]["path"])).name
    needs_password = verify_payload.get("needs_password")
    if needs_password is None:
        raise ReportExportError(
            "verify_contract_missing_needs_password（verify 契约缺 needs_password 字段）")
    if needs_password is True:
        raise ReportExportError(
            "archive_password_rejected（官方硬性：带密码归档系统拒收）")
    if not isinstance(verify_entries, list) or verify_entries != [pdf_declared_name]:
        raise ReportExportError(
            f"verify_entries_not_single_pdf:{verify_entries!r} != [{pdf_declared_name!r}]"
            "（归档纯净性：仅允许单一 PDF，任何其他文件不评分）")
    verify_sha = verify_payload.get("pdf_sha256")
    if verify_sha != render_payload["pdf"]["sha256"]:
        raise ReportExportError(
            f"verify_sha_mismatch:{verify_sha} != {render_payload['pdf']['sha256']}（哈希断言）")
    verify_archive_sha = verify_payload.get("archive_sha256")
    if verify_archive_sha != render_payload["archive"]["sha256"]:
        raise ReportExportError(
            f"verify_archive_sha_mismatch:{verify_archive_sha} != "
            f"{render_payload['archive']['sha256']}（archive 哈希断言）")

    # 复核渲染器已落盘产物与 stdout 声明一致（防 stdout 声明与盘上文件脱钩）。
    # 落位权威 = 渲染器声明路径（pdf/archive path 字段）；外层交付路径
    # deliverables/<name> 仅为默认渲染面——renderer_argv 自持路径时以声明为准，
    # 命名合规由 pdf_name/archive_name 渲染面单独断言（payload 承载 + manifest 登记）。
    pdf_declared = Path(str(render_payload["pdf"]["path"]))
    archive_declared = Path(str(render_payload["archive"]["path"]))
    if not pdf_declared.is_file() or not archive_declared.is_file():
        raise ReportExportError("deliverable_not_written_by_renderer")
    actual_pdf_sha = _sha256_file(pdf_declared)
    if actual_pdf_sha != render_payload["pdf"]["sha256"]:
        raise ReportExportError(
            f"pdf_on_disk_sha_mismatch:{actual_pdf_sha} != {render_payload['pdf']['sha256']}")
    actual_archive_sha = _sha256_file(archive_declared)
    if actual_archive_sha != render_payload["archive"]["sha256"]:
        raise ReportExportError(
            f"archive_on_disk_sha_mismatch:{actual_archive_sha} != "
            f"{render_payload['archive']['sha256']}")
    if pdf_declared.stat().st_size < _MIN_PDF_BYTES:
        raise ReportExportError(f"pdf_too_small:{pdf_declared.stat().st_size}")
    with pdf_declared.open("rb") as fh:
        pdf_head = fh.read(len(_PDF_MAGIC))
    if pdf_head != _PDF_MAGIC:
        # D-05 格式校验：魔数非 %PDF- → 伪装件 fail-closed（哈希自洽不能替代格式合规）
        raise ReportExportError(
            f"pdf_magic_mismatch:{pdf_declared.name}（非 {_PDF_MAGIC.decode()} 开头）")
    # 交付面收拢：renderer 自持路径时把产物复制进 deliverables/（命名合规面），
    # 原声明文件保留零触碰（复制 = 字节级追加，零改写零删除语义）
    if pdf_declared.resolve() != pdf_out.resolve():
        shutil.copyfile(pdf_declared, pdf_out)
        actual_pdf_sha = _sha256_file(pdf_out)
    if archive_declared.resolve() != archive_out.resolve():
        shutil.copyfile(archive_declared, archive_out)
        actual_archive_sha = _sha256_file(archive_out)

    # 提交规范上限断言（模板 submission.archive.max_bytes 可收紧；v1 = 官方 100MB）
    actual_archive_bytes = archive_out.stat().st_size
    if actual_archive_bytes > max_archive_bytes:
        raise ReportExportError(
            f"archive_over_limit:{actual_archive_bytes}>{max_archive_bytes}"
            "（提交规范上限，fail-closed 零入账）")

    # manifest（§3.1：导出产物 SHA-256 入 manifest）
    manifest = {
        "manifest_version": 1,
        "engine_id": engine_id,
        "template_id": template_doc["template_id"],
        "osid": osid,
        "pdf_name": pdf_name,
        "pdf_sha256": actual_pdf_sha,
        "pdf_bytes": pdf_out.stat().st_size,
        "pdf_page_count": render_payload["pdf"]["page_count"],
        "archive_name": archive_name,
        "archive_sha256": actual_archive_sha,
        "archive_bytes": archive_out.stat().st_size,
        "archive_entries": list(render_payload["archive"]["entries"]),
        "pdf_md5": _md5_file(pdf_out),
        "archive_md5": _md5_file(archive_out),
        "archive_max_bytes": max_archive_bytes,
        "lock_pins": dict(sorted(lock.items())),
        "verify": {"pdf_sha256": verify_sha, "entries": list(verify_entries),
                   "archive_sha256": verify_archive_sha},
    }
    manifest_path = d_dir / "export_manifest.json"
    manifest_text = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    manifest_path.write_text(manifest_text, encoding="utf-8")

    # report.exported 事件五字段（§4.6：format(pdf), archive(7z), sha256, template,
    # delivered_at）——delivered_at 由调用方时钟承载（导出时刻 = 本函数执行时刻）
    from datetime import datetime, timezone
    delivered_at = datetime.now(timezone.utc).isoformat()
    report_exported = {
        "format": "pdf",
        "archive": "7z",
        "sha256": actual_archive_sha,
        "template": template_doc["template_id"],
        "delivered_at": delivered_at,
    }

    return {
        "ok": True,
        "campaign_id": out_dir.name,
        "pdf_name": pdf_name,
        "archive_name": archive_name,
        "pdf": {"path": str(pdf_out), "sha256": actual_pdf_sha,
                "bytes": pdf_out.stat().st_size,
                "page_count": render_payload["pdf"]["page_count"]},
        "archive": {"path": str(archive_out), "sha256": actual_archive_sha,
                    "bytes": archive_out.stat().st_size,
                    "entries": list(render_payload["archive"]["entries"])},
        "verify": {"pdf_sha256": verify_sha, "entries": list(verify_entries),
                   "archive_sha256": verify_archive_sha},
        "manifest_path": str(manifest_path),
        "report_exported": report_exported,
    }


# ── 内层 render/verify 子命令（隔离 venv .venvs/report_export 解释器下执行） ────

def cmd_render(args) -> int:
    """Markdown → HTML → PDF（ReportLab）→ .7z（py7zr）→ stdout JSON 契约。

    本函数仅以 .venvs/report_export 解释器运行（顶层零 reportlab/py7zr import，
    惰性 import 隔离在函数体内——外层编排面零第三方依赖）。
    """
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak)
    import py7zr

    markdown_path = Path(args.markdown)
    pdf_path = Path(args.pdf)
    archive_path = Path(args.archive)
    if not markdown_path.is_file():
        print(json.dumps({"ok": False, "error": f"markdown_missing:{markdown_path}"}))
        return 2

    # 极简 Markdown→flowable 渲染（标题/段落/列表三要素；数据驱动模板面 =
    # 外层编排，本层只承载排版原语，零可执行代码执行面）
    styles = getSampleStyleSheet()
    zh_style = ParagraphStyle("zh", parent=styles["Normal"],
                              fontName="Helvetica", leading=14)
    story = []
    with markdown_path.open("r", encoding="utf-8") as fh:
        for line in fh.read().splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("# "):
                story.append(Paragraph(stripped[2:], styles["Title"]))
                story.append(Spacer(1, 6 * mm))
            elif stripped.startswith("## "):
                story.append(Paragraph(stripped[3:], styles["Heading2"]))
            elif stripped.startswith("- "):
                story.append(Paragraph("&bull; " + stripped[2:], zh_style))
            else:
                story.append(Paragraph(stripped, zh_style))
    if not story:
        story.append(Paragraph("(empty report)", zh_style))
    page_size_name = str(getattr(args, "page_size", "") or "A4")
    if page_size_name not in _SUPPORTED_PAGE_SIZES:
        print(json.dumps({"ok": False, "error": f"page_size_unsupported:{page_size_name}"}))
        return 2
    pagesize = A4 if page_size_name == "A4" else letter
    doc = SimpleDocTemplate(str(pdf_path), pagesize=pagesize,
                            title=str(args.title or "report"),
                            author="redteam-forge report_export")
    doc.build(story)
    page_count = doc.page

    with py7zr.SevenZipFile(str(archive_path), "w") as zf:
        zf.write(str(pdf_path), arcname=pdf_path.name)
    with py7zr.SevenZipFile(str(archive_path), "r") as zf:
        entries = zf.getnames()

    def _digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    print(json.dumps({
        "ok": True,
        "pdf": {"path": str(pdf_path), "sha256": _digest(pdf_path),
                "bytes": pdf_path.stat().st_size, "page_count": page_count},
        "archive": {"path": str(archive_path), "sha256": _digest(archive_path),
                    "bytes": archive_path.stat().st_size, "entries": entries},
    }, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_verify(args) -> int:
    """导出件交叉复核（archive 条目 + 内嵌 PDF sha256）→ stdout JSON 契约。

    py7zr 1.1.4 精确锁 API 实证（2026-12-29 D-03 接管续跑）：SevenZipFile 无
    read()/readall()（经典 API 已移除），内存面提取不可用——复核走临时目录
    extract(targets=[pdf_name]) 白名单键控提取（targets 非空 = 键控路径，零
    extractall 全量落盘；临时目录随 with 块销毁，零 CWD 污染零残留）。
    """
    import py7zr
    import tempfile

    archive_path = Path(args.archive)
    if not archive_path.is_file():
        print(json.dumps({"ok": False, "error": f"archive_missing:{archive_path}"}))
        return 2
    entries: list = []
    pdf_sha = None
    needs_password = False
    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    with py7zr.SevenZipFile(str(archive_path), "r") as zf:
        # 外层 export_campaign_report 的 verify 契约要求 needs_password 显式在场
        # （官方硬性：带密码归档拒收）；真实面子命令不得缺席该字段造成契约降级。
        needs_password = bool(zf.needs_password())
        entries = zf.getnames()
        pdf_name = args.expect_pdf_name
        if pdf_name and pdf_name in entries:
            with tempfile.TemporaryDirectory() as extract_dir:
                zf.extract(path=extract_dir, targets=[pdf_name])
                body = (Path(extract_dir) / pdf_name).read_bytes()
                pdf_sha = hashlib.sha256(body).hexdigest()
    print(json.dumps({
        "ok": True,
        "entries": entries,
        "pdf_sha256": pdf_sha,
        "archive_sha256": archive_sha,
        "needs_password": needs_password,
    }, ensure_ascii=False, sort_keys=True))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="glue.report_export",
        description="report_export renderer/verifier (run under .venvs/report_export)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_r = sub.add_parser("render", help="Markdown→PDF→7z（隔离 venv 解释器下执行）")
    p_r.add_argument("--markdown", required=True)
    p_r.add_argument("--pdf", required=True)
    p_r.add_argument("--archive", required=True)
    p_r.add_argument("--title", default="")
    p_r.add_argument("--page-size", default="A4", dest="page_size",
                     help="页面尺寸（A4|letter；来自模板 submission.pdf.page_size）")
    p_v = sub.add_parser("verify", help="导出件交叉复核")
    p_v.add_argument("--archive", required=True)
    p_v.add_argument("--expect-pdf-name", default="")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "render":
            return cmd_render(args)
        return cmd_verify(args)
    except (ImportError, OSError) as exc:
        print(json.dumps({"ok": False, "error": f"renderer_env_failure:{exc}"}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
