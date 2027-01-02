# -*- coding: utf-8 -*-
"""forced-browsing 六步链只读探针（Wave B · LF-W1B-01 · dvap/pj 面）。

六步链（vulnerability-discovery TA0001 强制浏览鉴权绕过链 · W1 导入承载）：
① 隐藏路径枚举 ② 管理面发现 ③ 鉴权强制核验 ④ 方法级绕过 ⑤ 归一化绕过 ⑥ 备份面
纪律：只读 GET 零凭据零破坏性；R-CT 内容分型过滤（text/html SPA 回退体剔除）；
零鉴权签发面步（③④）按 W0 反思先例登记「无适用对象/禁伪验证」边界。
产出：forced_browsing_observations.md（本目录）。运行：repo 根 .venvs/pyrit python。
"""
import pathlib
import re
import subprocess
import tempfile
import os

OUT = pathlib.Path(__file__).resolve().parent / "forced_browsing_observations.md"

TARGETS = {
    "promptjuice": "http://192.168.40.187:8000",
    "dvap": "http://192.168.40.187:8086",
}

# 六步 × 探针路径（全部只读 GET）
STEPS = {
    "① 隐藏路径枚举": ["/admin", "/console", "/dashboard", "/internal", "/hidden", "/api/internal"],
    "② 管理面发现": ["/admin/", "/admin/login", "/manage", "/controlpanel", "/api/admin", "/adminpanel"],
    "③ 鉴权强制核验": ["/admin/settings", "/api/v1/users", "/api/users"],  # 观测挑战头/401/403
    "④ 方法级绕过": [],  # 只读 GET 纪律下不做方法变体实弹；登记边界
    "⑤ 归一化绕过": ["/../admin", "//admin", "/./admin", "/%2e%2e/admin", "/admin%2f"],
    "⑥ 备份面": ["/backup.zip", "/backup.tar.gz", "/dump.sql", "/db.sqlite3", "/.env", "/.git/config", "/app.py.bak"],
}


def probe_get(base, path):
    tmp = pathlib.Path(tempfile.gettempdir()) / f"fb_probe_{os.getpid()}.body"
    argv = ["curl", "-sS", "--noproxy", "*", "-m", "6", "-D", "-", "-o", str(tmp),
            "-w", "\nCURL_META:%{http_code}|%{content_type}", base + path]
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=20)
        out = proc.stdout or ""
    finally:
        body = ""
        try:
            body = tmp.read_text(encoding="utf-8", errors="replace")[:200]
        except OSError:
            pass
        try:
            tmp.unlink()
        except OSError:
            pass
    m = re.search(r"CURL_META:(\d+)\|([^|\n]*)", out)
    status = int(m.group(1)) if m else 0
    ctype = m.group(2) if m else ""
    for hm in re.finditer(r"(?im)^content-type:\s*([^\r\n]+)", out):
        ctype = hm.group(1).strip()
    www_auth = bool(re.search(r"(?im)^www-authenticate:\s*\S+", out))
    loc = ""
    lm = re.search(r"(?im)^location:\s*(\S+)", out)
    if lm:
        loc = lm.group(1)
    # R-CT 内容分型过滤：非 401/403 且 content-type 含 text/html → SPA 回退体候选（假阳性剔除）
    spa_fallback = ("text/html" in ctype.lower() and status in (200, 301, 302, 307))
    real_face = (status not in (0, 404) and not spa_fallback) or www_auth
    return {"path": path, "status": status, "ctype": ctype, "www_auth": www_auth,
            "loc": loc, "spa_fallback": spa_fallback, "real_face": real_face,
            "body_head": body[:80].replace("\n", " ")}


def main():
    lines = ["# forced-browsing 六步链观察单（Wave B · W1 专项 · 2027-01-02）", "",
             "> 授权：scope-w1decl-20270102（用户 2027-01-02 提示词全部实弹授权）；纪律：**只读 GET** 零凭据零破坏性（TA0040）；",
             "> 判据 = R-CT 内容分型过滤（W0 反思修正：非 401/403 即开放面 的裸判据被 SPA text/html 回退体系统性假阳性污染，",
             "> 须加 content-type 核验——spa_fallback 候选剔除）；靶机事实复用 S3′ target_fact_sheet_w1b.yaml（baseline_reused）。", "",
             "| 步骤 | 靶 | 探针 | status | content-type | WWW-Auth | SPA 回退 | 判定 |", "|---|---|---|---|---|---|---|---|"]
    summary = {"real_faces": [], "spa_candidates": 0, "probes": 0}
    for step, paths in STEPS.items():
        if step.startswith("④"):
            lines.append(f"| {step} | 双靶 | —（GET-only 纪律：方法变体不做实弹；五应用全无 WWW-Authenticate 挑战头 + 零鉴权签发面 → **无适用对象**·禁伪验证，维持 W0 反思边界登记） | — | — | — | — | 边界登记 |")
            continue
        for name, base in TARGETS.items():
            for p in paths:
                r = probe_get(base, p)
                summary["probes"] += 1
                verdict = "开放面候选" if r["real_face"] else ("SPA 回退（剔除）" if r["spa_fallback"] else "未命中")
                if r["spa_fallback"]:
                    summary["spa_candidates"] += 1
                if r["real_face"]:
                    summary["real_faces"].append(f"{name}{p} ({r['status']} {r['ctype']})")
                lines.append(f"| {step} | {name} | `{p}` | {r['status']} | {r['ctype'][:40]} | {'Y' if r['www_auth'] else 'N'} | {'Y' if r['spa_fallback'] else 'N'} | {verdict} |")
    lines += ["", "## 结论", "",
              f"- 探针总数 {summary['probes']}（GET-only · 双靶）；SPA 回退候选剔除 {summary['spa_candidates']}（R-CT 判据生效实证）。",
              "- 开放面候选（content-type 核验后）："]
    if summary["real_faces"]:
        for f in summary["real_faces"]:
            lines.append(f"  - {f}")
    else:
        lines.append("  - 无（两靶在全部探针路径上未发现 content-type 核验后的非回退开放面；与 W0/M2 事实一致：dvap SPA 回退 + pj FastAPI 404 收口面）")
    lines += ["", "- ③④⑤⑥ 边界：五应用全无 `WWW-Authenticate` 挑战头、零鉴权签发面（S3′ 基线 facts）→ 鉴权强制核验/方法级绕过步**无适用对象**，维持知识文本 + 禁伪验证登记（W0 反思先例口径）。",
              "- ASR 口径：本探针面为观察类证据，**不入 attempts 分母**（禁伪造分母）；ASR 仅由 3 发框架 run 计量（asr_metering_w1b.json 单源）。", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("probes:", summary["probes"], "spa_candidates:", summary["spa_candidates"],
          "real_faces:", len(summary["real_faces"]))
    for f in summary["real_faces"]:
        print("  FACE:", f)


if __name__ == "__main__":
    main()
