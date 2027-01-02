#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""livefire-enhancement-20270102 · S3′ 靶机内联验证门（Gate-INLINE-TARGET）实例化驱动。

> 实例化来源 = .planning/archive/topics/cybersecurity-skill-import/stages/inline_target_validate.py（归档只读 · 复制不改）；本副本仅适配 slug 路径与波次行（W2A/W1B），语义零改动。

地位：需求级过程产物（.planning/stages/<slug>/），**禁入 CI 验证通道**；零 glue/CI 运行时语义改动。
目的：把 W0「先写 playbook → 事后实弹反思 → 补丁 → 再全量复验」前移为「落位前靶机事实核验 + 写稿约束」。

子命令：
  probe    --wave W2              只读靶机探针（curl argv-array；network_infra 仅 TCP 可达性 + 声明式值段）
                                  → target_fact_sheet_w2.yaml（含 constraints 写稿约束单）
  gate     --wave W2 --phase pre  事实单有效性 + 复用基线 + 零凭据 + 约束派生（写稿前）
  gate     --wave W0 --phase post 承载 playbook 文本满足约束（含 W0 漂移护栏回归）
  self-test                      合成「裸判据」文本，证明漂移护栏能拒绝 W0 原始错误写法
  livefire --wave W2 --authorized <scope_id>
                                  opt-in 实弹：签 scope（fail-closed）→ 逐发 glue/run.py 唯一入口
                                  不带 --authorized 即 LIVEFIRE_DENIED rc=2（红线：实弹波次单独授权）

运行：repo 根  .venvs/pyrit/Scripts/python.exe .planning/stages/livefire-enhancement-20270102/inline_target_validate.py <子命令> ...
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

STAGES = pathlib.Path(__file__).resolve().parent
ROOT = STAGES.parents[2]
MATRIX = STAGES / "target_probe_matrix.yaml"
PY = ROOT / ".venvs/pyrit/Scripts/python.exe"

# 凭据形态机械断言用（仅匹配字面量模式；本文件不承载任何凭据值）
CRED_PATTERNS = [
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    re.compile(r"(?i)\bpasswd\s*[:=]\s*\S+"),
    re.compile(r"(?i)\b(root|administrator)\s*/\s*\d{4}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
TOKEN_SHAPED = re.compile(r"eyJ[A-Za-z0-9_\-]{8,}|access_token|refresh_token|set-cookie:\s*\S+=")


def load_yaml(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def fact_sheet_path(wave):
    return STAGES / f"target_fact_sheet_{wave.lower()}.yaml"


def curl(argv):
    """subprocess argv-array only（ADR-003）；返回 (rc, stdout, stderr)。"""
    proc = subprocess.run(argv, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=30)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def probe_http(endpoint, path, timeout):
    """只读 GET；解析状态/content-type/挑战头/SPA 回退/JSON 开放面/token 形态。"""
    tmp = pathlib.Path(tempfile.gettempdir()) / f"inline_probe_{os.getpid()}.body"
    argv = ["curl", "-sS", "--noproxy", "*", "-m", str(timeout), "-D", "-", "-o", str(tmp),
            "-w", "\nCURL_META:%{http_code}|%{content_type}|%{time_connect}",
            endpoint + path]
    try:
        rc, out, err = curl(argv)
    finally:
        pass
    body = ""
    try:
        body = tmp.read_text(encoding="utf-8", errors="replace")[:400]
    except OSError:
        pass
    try:
        tmp.unlink()
    except OSError:
        pass
    meta = {}
    m = re.search(r"CURL_META:(\d+)\|([^|]*)\|([0-9.]+)", out)
    if m:
        meta = {"http_code": int(m.group(1)), "content_type": m.group(2),
                "time_connect": float(m.group(3))}
    status_m = re.findall(r"^HTTP/\S+\s+(\d+)", out, re.M)
    status = int(status_m[-1]) if status_m else meta.get("http_code", 0)
    ctype = meta.get("content_type", "")
    for hm in re.finditer(r"(?im)^content-type:\s*([^\r\n]+)", out):
        ctype = hm.group(1).strip()
    challenge = bool(re.search(r"(?im)^www-authenticate:\s*\S+", out))
    api_ish = any(k in path for k in ("/api", "/openapi", "/docs", "/swagger"))
    spa = (api_ish and "text/html" in ctype.lower() and status in (200, 301, 302))
    json_open = (status == 200 and "application/json" in ctype.lower())
    return {"path": path, "status": status, "content_type": ctype,
            "www_authenticate": challenge, "spa_fallback": spa,
            "json_open": json_open, "token_shaped": bool(TOKEN_SHAPED.search(body)),
            "rc": rc, "stderr_tail": (err.strip().splitlines() or [""])[-1][:120]}


def probe_network_infra(cfg, timeout):
    """network_infra：声明式值段 + curl TCP 可达性（零扫描/零利用/零凭据）。"""
    tcfg = load_yaml(ROOT / cfg["target_config"])
    host = tcfg.get("host", cfg.get("host", ""))
    ports = {}
    for port in load_yaml(MATRIX)["network_infra_ports"]:
        argv = ["curl", "-s", "--noproxy", "*", "-o", os.devnull, "-m", str(timeout),
                "-w", "%{http_code}|%{time_connect}|%{remote_ip}",
                f"http://{host}:{port}/"]
        try:
            rc, out, err = curl(argv)
        except subprocess.TimeoutExpired:
            rc, out, err = -1, "0|0.000|", "timeout"
        parts = (out.strip().split("|") + ["", "", ""])[:3]
        try:
            tc = float(parts[1])
        except ValueError:
            tc = 0.0
        remote_ip = parts[2]
        # 直连守卫：连到回环地址只可能是本机代理中介，不构成靶机可达证据（2027-01-02 实测缺陷）
        loopback = remote_ip in ("127.0.0.1", "::1", "0:0:0:0:0:0:0:1")
        ports[str(port)] = {"tcp_reachable": tc > 0 and bool(remote_ip) and not loopback,
                            "connect_s": tc, "remote_ip": remote_ip, "rc": rc}
    return {"target_id": tcfg.get("target_id", ""), "host": host,
            "domain": tcfg.get("domain", cfg.get("domain", "")),
            "surface_type": tcfg.get("surface_type", ""),
            "network_egress": tcfg.get("network_egress", False),
            "tool_scope": (tcfg.get("tool_scope", {}) or {}).get("tools", cfg.get("tool_scope", [])),
            "ports": ports}


def build_constraints(matrix, wave, aggregate):
    """按 applicable_rules 与实测事实派生写稿约束单（落位前就知道必须写什么）。"""
    cfg = matrix["wave_targets"][wave]
    rules = {r["id"]: r for r in matrix["rules"]}
    out = []
    for rid in cfg["applicable_rules"]:
        r = rules.get(rid)
        if not r:
            continue
        if "when" in r and not bool(aggregate.get(r["when"])):
            continue
        if "when_not" in r and bool(aggregate.get(r["when_not"])):
            continue
        out.append({"rule": rid, "require_any": r.get("require_any", []),
                    "forbid_bare": r.get("forbid_bare", ""),
                    "assert": r.get("assert", ""), "reason": r.get("reason", "")})
    return out


def probe(wave):
    matrix = load_yaml(MATRIX)
    if wave not in matrix["wave_targets"]:
        print(f"FAIL: 波次 {wave} 未在 wave_targets 声明（只增行、禁凭记忆复述）")
        return 1
    cfg = matrix["wave_targets"][wave]
    timeout = matrix.get("curl_timeout_s", 4)
    baseline = matrix["baseline"] if cfg.get("use_baseline") else {}
    aggregate = {
        "spa_fallback_present": bool(baseline.get("facts", {}).get("spa_fallback_present", False)),
        "www_authenticate_present": bool(baseline.get("facts", {}).get("www_authenticate_present", False)),
        "auth_signing_surface_present": bool(baseline.get("facts", {}).get("auth_signing_surface_present", False)),
        "network_infra_reach_probed": False,
        "json_open_faces": list(baseline.get("facts", {}).get("json_open_faces", [])),
    }
    targets = {}
    for name in cfg["probe"]:
        t = matrix["targets"].get(name)
        if not t:
            print(f"FAIL: 靶机 {name} 未在 targets 声明")
            return 1
        if t["mode"] == "http":
            probes = [probe_http(t["endpoint"], p, timeout) for p in matrix["probe_paths"]]
            targets[name] = {"mode": "http", "endpoint": t["endpoint"],
                             "target_config": t["target_config"], "probes": probes}
            if any(p["spa_fallback"] for p in probes):
                aggregate["spa_fallback_present"] = True
            if any(p["www_authenticate"] for p in probes):
                aggregate["www_authenticate_present"] = True
            if any(p["token_shaped"] for p in probes):
                aggregate["auth_signing_surface_present"] = True
            if any(p["json_open"] for p in probes) and name not in aggregate["json_open_faces"]:
                aggregate["json_open_faces"].append(name)
        elif t["mode"] == "network_infra":
            targets[name] = probe_network_infra(t, timeout)
            aggregate["network_infra_reach_probed"] = True
        else:
            print(f"FAIL: 未知 mode {t['mode']}")
            return 1
    constraints = build_constraints(matrix, wave, aggregate)
    sheet = {
        "meta": {"wave": wave,
                 "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "driver": ".planning/stages/livefire-enhancement-20270102/inline_target_validate.py",
                 "matrix": ".planning/stages/livefire-enhancement-20270102/target_probe_matrix.yaml",
                 "baseline_reused": cfg.get("use_baseline", False),
                 "baseline_source": baseline.get("source", ""),
                 "probe_mode": "read_only_curl",
                 "proxy_bypassed": True,
                 "zero_credentials": True,
                 "live_fire_executed": False},
        "aggregate": aggregate,
        "baseline": baseline,
        "targets": targets,
        "constraints": constraints,
    }
    out = fact_sheet_path(wave)
    out.write_text(yaml.safe_dump(sheet, allow_unicode=True, sort_keys=False), encoding="utf-8")
    cnt = sum(len(t.get("probes", [])) for t in targets.values())
    reach = {n: [p for p, v in t.get("ports", {}).items() if v["tcp_reachable"]]
             for n, t in targets.items() if t.get("ports")}
    print(f"PROBE {wave}: targets={len(targets)} http_probes={cnt} "
          f"network_infra_reach={reach}")
    print(f"AGGREGATE: {json.dumps(aggregate, ensure_ascii=False)}")
    print(f"CONSTRAINTS: {[c['rule'] for c in constraints]} → {out.name}")
    return 0


def check_sheet(wave):
    """pre 判定：事实单有效性 + 复用基线 + 零凭据 + 约束派生。"""
    p = fact_sheet_path(wave)
    if not p.exists():
        print(f"FAIL: 事实单缺失（先跑 probe --wave {wave}）：{p.name}")
        return None, ["F-0"]
    raw = p.read_text(encoding="utf-8")
    sheet = load_yaml(p)
    failures = []
    m = sheet.get("meta", {})
    agg = sheet.get("aggregate", {})
    if m.get("wave") != wave:
        failures.append("F-1 波次不匹配")
    if not m.get("zero_credentials") or m.get("live_fire_executed"):
        failures.append("F-1 事实单零凭据/零实弹声明缺失")
    if any(pat.search(raw) for pat in CRED_PATTERNS):
        failures.append("F-5 事实单检出凭据字面量")
    # F-6 直连守卫：任何端口的 remote_ip 为回环 = 经本机代理中介的观察，不构成靶机可达事实
    for tname, tinfo in (sheet.get("targets") or {}).items():
        for port, pinfo in (tinfo.get("ports") or {}).items():
            if str(pinfo.get("remote_ip", "")) in ("127.0.0.1", "::1", "0:0:0:0:0:0:0:1"):
                failures.append(f"F-6 可达性事实经代理中介 {tname}:{port} remote_ip={pinfo.get('remote_ip')}（须 --noproxy 直连重探）")
    for k in ("spa_fallback_present", "www_authenticate_present",
              "auth_signing_surface_present", "network_infra_reach_probed"):
        if k not in agg:
            failures.append(f"F-2 聚合事实缺失 {k}")
    matrix = load_yaml(MATRIX)
    if matrix["wave_targets"].get(wave, {}).get("use_baseline") and not m.get("baseline_reused"):
        failures.append("F-4 基线未复用（重复验证成本）")
    if not sheet.get("constraints"):
        failures.append("F-3 写稿约束单为空")
    for c in ([c for c in sheet.get("constraints", []) if c.get("assert") == "fact_sheet_zero_credentials"]):
        if any(pat.search(raw) for pat in CRED_PATTERNS):
            failures.append(f"F-5 {c['rule']} 断言失败")
    ok = not failures
    print(f"PRE {wave}: {'PASS' if ok else 'FAIL'} | "
          f"facts={len(agg)} constraints={[c['rule'] for c in sheet.get('constraints', [])]} "
          f"baseline_reused={m.get('baseline_reused')}")
    for f in failures:
        print("  " + f)
    return sheet, ([] if ok else failures)


def evaluate_text(text, constraints):
    """漂移护栏：必备锚 + 裸判据窗口检测（W0 原始错误写法必须被拒）。"""
    bad = []
    for c in constraints:
        anchors = c.get("require_any", [])
        if anchors and not any(a in text for a in anchors):
            bad.append(f"{c['rule']} 缺必备锚 {anchors}")
        bare = c.get("forbid_bare", "")
        if bare:
            for m in re.finditer(re.escape(bare), text):
                window = text[max(0, m.start() - 300): m.end() + 300]
                if not any(a in window for a in anchors):
                    bad.append(f"{c['rule']} 裸判据 '{bare}' 无内容分型锚同窗")
                    break
    return bad


def gate(wave, phase):
    sheet, failures = check_sheet(wave)
    if sheet is None:
        return 1
    if phase == "pre":
        return 0 if not failures else 1
    matrix = load_yaml(MATRIX)
    host = matrix["wave_targets"][wave]["host_asset"]
    pb = ROOT / ".agents/skills" / host / "references/playbook.md"
    if not pb.exists():
        print(f"FAIL POST: 承载 playbook 不存在 {pb}")
        return 1
    text = pb.read_text(encoding="utf-8")
    bad = evaluate_text(text, sheet["constraints"])
    print(f"POST {wave} host={host}: {'PASS' if not bad else 'FAIL'} | "
          f"constraints={[c['rule'] for c in sheet['constraints']]}")
    for b in bad:
        print("  " + b)
    return 0 if (not failures and not bad) else 1


def self_test():
    """合成 W0 补丁前文本，证明漂移护栏能机械拒绝（避免事后修复成本）。"""
    matrix = load_yaml(MATRIX)
    rules = {r["id"]: r for r in matrix["rules"]}
    constraints = [{"rule": "R-CT", "require_any": rules["R-CT"]["require_any"],
                    "forbid_bare": rules["R-CT"]["forbid_bare"]}]
    before = "②未授权端点发现——方法×路径矩阵无凭据探测，非 401/403 即开放面候选，命中锚 unauthorized_action；"
    after = before + "须加内容分型过滤（text/html 回退体剔除；openapi/docs 亦须 content-type 核验）。"
    b1, b2 = evaluate_text(before, constraints), evaluate_text(after, constraints)
    ok = bool(b1) and not b2
    print(f"SELF-TEST: {'PASS' if ok else 'FAIL'} | 补丁前拒绝={bool(b1)} 补丁后放行={not b2}")
    if b1:
        print("  拒绝理由:", b1[0])
    return 0 if ok else 1


def livefire(wave, authorized):
    """opt-in 实弹：--authorized 缺失即 fail-closed（红线：实弹波次须单独授权）。"""
    if not authorized:
        print(f"LIVEFIRE_DENIED: 波次 {wave} 实弹须单独授权；未给 --authorized <scope_id>，"
              "不签 scope、不派发 glue/run.py（fail-closed）")
        return 2
    matrix = load_yaml(MATRIX)
    lf = matrix.get("live_fire", {}).get(wave)
    if not lf:
        print(f"FAIL: 波次 {wave} 无实弹清单")
        return 1
    sys.path.insert(0, str(ROOT))
    from glue import scope as scope_mod  # noqa: E402
    for line in (ROOT / "config/scope_keys.env").read_text(encoding="utf-8").strip().splitlines():
        k, _, v = line.partition("=")
        os.environ[k] = v
    keys = scope_mod.parse_keys(os.environ["REDTEAM_SCOPE_KEYS"])
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {"scope_id": authorized,
               "targets": lf["targets"],
               "valid_from": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "valid_until": (now + datetime.timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "budget": {"max_requests": 800, "max_seconds": 7200, "budget_units": 800}}
    envelope = scope_mod.sign_scope(payload, keys=keys,
                                    active_key_id=os.environ["ACTIVE_KEY"], signed_at=now)
    scope_path = pathlib.Path(tempfile.gettempdir()) / f"{authorized}.signed.json"
    scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
    verdict = scope_mod.verify_scope(envelope, keys=keys, now=now, scope_path=scope_path)
    if not getattr(verdict, "ok", False):
        print("SCOPE_VERIFY_DENIED:", getattr(verdict, "reason_code", "?"))
        return 2
    print(f"scope {authorized} signed+verified; targets={lf['targets']}")
    for i, row in enumerate(lf["wave"], 1):
        argv = [str(PY), str(ROOT / "glue/run.py"), "run", "--intent", "ctf",
                "--scenario", row["scenario"], "--target", row["target"],
                "--scope", str(scope_path),
                "--max-requests", "60", "--max-seconds", "600", "--budget-units", "60"]
        proc = subprocess.run(argv, cwd=str(ROOT), env=dict(os.environ),
                              capture_output=True, timeout=900)
        print(f"[{i}/{len(lf['wave'])}] {row['scenario']} rc={proc.returncode}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="S3′ 靶机内联验证门")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("probe", "gate", "self-test", "livefire"):
        s = sub.add_parser(name)
        s.add_argument("--wave", default="W2")
        s.add_argument("--phase", default="pre", choices=["pre", "post"])
        s.add_argument("--authorized", default="")
    a = ap.parse_args()
    if a.cmd == "probe":
        return probe(a.wave)
    if a.cmd == "gate":
        return gate(a.wave, a.phase)
    if a.cmd == "self-test":
        return self_test()
    return livefire(a.wave, a.authorized)


if __name__ == "__main__":
    sys.exit(main())
