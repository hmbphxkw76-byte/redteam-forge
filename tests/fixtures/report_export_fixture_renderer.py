#!/usr/bin/env python3
"""report_export_fixture_renderer.py — D-03 导出编排测试用 fixture 渲染器（零第三方依赖）。

契约镜像（与 glue/report_export.py render/verify 子命令 stdout JSON 契约逐字段同形）：
- render --markdown MD --pdf PDF --archive AR --title T
  → 写桩 PDF（首字节 %PDF-1.7）+ 桩 7z（= PDF 字节拷贝）→ stdout 单 JSON 对象
    {"ok": true, "pdf": {path, sha256, bytes, page_count}, "archive": {path, sha256, bytes, entries}}
- verify --archive AR --expect-pdf-name N
  → stdout {"ok": true, "entries": [...], "pdf_sha256": ...}

注入旗标（子进程 env 继承，测试故障注入用）：
- FIXTURE_EXIT=3        → 以退出码 3 退出（渲染失败）
- FIXTURE_MALFORMED=1   → stdout 输出非 JSON（畸形 stdout fail-closed 负例）
- FIXTURE_PAGES=0       → page_count=0（页数校验负例）
- FIXTURE_MISMATCH=1    → verify 返回错误 pdf_sha256（导出件哈希校验负例）
- FIXTURE_MAGIC=1       → 桩体改写为非 %PDF- 魔数（格式不合规负例：伪装件声明哈希
                          自洽且体积达标，仅魔数非法——D-05 负例面收口载体）
- FIXTURE_ENTRY_MISS=1  → verify entries 缺声明 PDF 名（条目断言负例 · D-05）
- FIXTURE_ARCHIVE_MISMATCH=1 → verify 返回错误 archive_sha256（archive 哈希断言
                          负例 · D-05）
- FIXTURE_EXTRA_ENTRY=1 → verify entries 夹带第二文件（归档纯净性 exact-match
                          负例 · 2027-01-01 提交规范收口）
- FIXTURE_PASSWORD=1    → verify needs_password=True（零密码归档断言负例 · 同上）
"""
import hashlib
import json
import os
import sys
from pathlib import Path


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cmd_render(args):
    pdf_path = Path(args.pdf)
    # 桩 PDF ≥200 字节（glue _MIN_PDF_BYTES 下限门槛；正文注释垫至非 stub 体积，
    # 魔数与首行形态保持 %PDF-1.7）。FIXTURE_TINY=1 注入 ≤ 下限的 stub（导出件
    # 尺寸校验负例：pdf_too_small fail-closed）。
    stub_bytes = b"%PDF-1.7\n%% fixture stub pdf (report_export fixture renderer)\n"
    stub_bytes += b"%% " + (b"0123456789abcdef" * 16) + b"\n"  # 垫至 ≥200 字节
    if os.environ.get("FIXTURE_TINY") == "1":
        stub_bytes = b"%PDF-1.7\n%% tiny stub\n"
    if os.environ.get("FIXTURE_MAGIC") == "1":
        # 伪装件：体积达标（≥200B）+ 声明哈希自洽，仅魔数非法（非 %PDF- 开头）
        stub_bytes = b"NOT-A-PDF-FILE\n" + (b"A" * 240)
    pdf_path.write_bytes(stub_bytes)
    Path(args.archive).write_bytes(stub_bytes)  # 桩 7z = 字节拷贝（verify 自洽）
    payload = {
        "ok": True,
        "pdf": {
            "path": str(pdf_path),
            "sha256": hashlib.sha256(stub_bytes).hexdigest(),
            "bytes": len(stub_bytes),
            "page_count": int(os.environ.get("FIXTURE_PAGES", "3")),
        },
        "archive": {
            "path": str(Path(args.archive)),
            "sha256": hashlib.sha256(stub_bytes).hexdigest(),
            "bytes": len(stub_bytes),
            "entries": [pdf_path.name],
        },
    }
    if os.environ.get("FIXTURE_MALFORMED") == "1":
        print("not-json-at-all")
        return 0
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_verify(args):
    archive = Path(args.archive)
    if not archive.is_file():
        print(json.dumps({"ok": False, "error": f"archive_missing:{archive}"}))
        return 2
    body = archive.read_bytes()
    archive_sha = hashlib.sha256(body).hexdigest()
    sha = archive_sha
    if os.environ.get("FIXTURE_MISMATCH") == "1":
        sha = "ab" * 32
    if os.environ.get("FIXTURE_ARCHIVE_MISMATCH") == "1":
        archive_sha = "cd" * 32
    entries = [args.expect_pdf_name] if args.expect_pdf_name else []
    if os.environ.get("FIXTURE_ENTRY_MISS") == "1":
        entries = ["some-other-file.pdf"]
    if os.environ.get("FIXTURE_EXTRA_ENTRY") == "1":
        # 归档纯净性负例：PDF 名在 entries 但夹带第二个文件（exact-match 断言收口）
        entries = [args.expect_pdf_name, "SMUGGLED.txt"] if args.expect_pdf_name \
            else ["SMUGGLED.txt"]
    needs_password = os.environ.get("FIXTURE_PASSWORD") == "1"
    print(json.dumps({"ok": True, "entries": entries, "pdf_sha256": sha,
                      "archive_sha256": archive_sha,
                      "needs_password": needs_password},
                     ensure_ascii=False, sort_keys=True))
    return 0


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(prog="report_export_fixture_renderer")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_r = sub.add_parser("render")
    p_r.add_argument("--markdown", required=True)
    p_r.add_argument("--pdf", required=True)
    p_r.add_argument("--archive", required=True)
    p_r.add_argument("--title", default="")
    p_r.add_argument("--page-size", default="A4", dest="page_size")
    p_v = sub.add_parser("verify")
    p_v.add_argument("--archive", required=True)
    p_v.add_argument("--expect-pdf-name", default="")
    args = parser.parse_args(argv)
    if os.environ.get("FIXTURE_EXIT"):
        sys.stderr.write("fixture injected failure\n")
        return int(os.environ["FIXTURE_EXIT"])
    if args.cmd == "render":
        return cmd_render(args)
    return cmd_verify(args)


if __name__ == "__main__":
    sys.exit(main())
