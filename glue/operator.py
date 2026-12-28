"""glue/operator.py — 人工/系统操作取证记录器、证据时间线与 OffSec 报告组装（WP-05 / §4.2.5 / §6.3）。

定位与边界（只引用不复述）：
- 只记录、不执行：人工命令/脚本/转录/截图/制品/备注经 `record` 入 campaign 账本；自动执行侧产物
  （run.py/engines.py argv/stdout/engine_result/env_locks）经 `ingest-run` 逐文件 sha256 入同一时间线。
- 账本复用 `glue.ledger.CampaignLedger`（append-only canonical SHA-256 哈希链唯一出处；既有字节零改写；
  L3 拆分单一出处改向 glue/ledger.py，工单 1227-L3 · P1 §四）。
- 报告组装（`report`）：输出 `deliverables/report.json` + `report.md` + `repro_steps.md`；OffSec 对齐字段
  （目标概览 / 利用过程 / 命令与脚本来源 / 控制台摘录 / 截图索引 / 证明映射 / 可复制复现步骤 / 发现汇总与修复建议）。
- 完整度门 `report_gate`：缺字段 / 缺转录引用 / 证明无「控制面板记录 + 截图」双证 / 文件哈希不符 /
  交付物缺失 → `status=blocked_incomplete` + 缺口清单（阻断“目标完成”，对应 OffSec 文档扣分/零分风险）。
- 复现步骤仅给经 `glue/run.py` 的命令；operator 记录的人工命令单列标注「人工取证记录，不自动执行」。
- 缺项/哈希不符/篡改一律 fail-closed；同 `--time` 输入下产出确定性一致。
"""

from __future__ import annotations

# ── stdlib `operator` 影子防护（§3.3 指定模块名 glue/operator.py 的副作用） ──────────
# 直接执行 `python glue/<script>.py` 时 sys.path[0] = glue/，stdlib `import operator`
# 会命中本文件。当且仅当以顶层名 `operator` 被导入时，本文件委托加载标准库 operator.py
# 真实实现（仅用启动期已载入的 sys/os，避免递归导入 re/json/functools）。
if __name__ == "operator":
    import os as _os
    import sys as _sys

    def _stdlib_operator_path():
        base = getattr(_sys, "base_prefix", _sys.prefix)
        ver = f"python{_sys.version_info.major}.{_sys.version_info.minor}"
        candidates = [
            _os.path.join(base, "Lib", "operator.py"),
            _os.path.join(base, "lib", ver, "operator.py"),
            _os.path.join(_sys.prefix, "Lib", "operator.py"),
            _os.path.join(_sys.prefix, "lib", ver, "operator.py"),
        ]
        for candidate in candidates:
            if _os.path.isfile(candidate):
                return candidate
        return None

    _path = _stdlib_operator_path()
    _ns = {"__name__": "operator", "__file__": _path}
    if _path is not None:
        with open(_path, "r", encoding="utf-8") as _fh:
            _source = _fh.read()
        exec(compile(_source, _path, "exec"), _ns)
    else:  # 兜底：直接取 C 加速模块符号
        import _operator as _c_operator
        _ns.update({k: v for k, v in vars(_c_operator).items() if not k.startswith("__")})
    globals().update({k: v for k, v in _ns.items()
                      if k not in ("__name__", "__file__", "__builtins__")})
else:

    import argparse
    import hashlib
    import json
    import re
    import shlex
    import sys
    from datetime import datetime, timezone
    from pathlib import Path
    from typing import Any, Dict, List, Optional, Sequence, Tuple

    REPO = Path(__file__).resolve().parents[1]
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))

    from glue.ledger import (  # noqa: E402
        CampaignLedger,
        ContractError,
        canonical_sha256,
        write_deliverables_index,
    )

    OPERATOR_KINDS = ("command", "script", "transcript", "screenshot", "artifact", "note")
    GENERATED_DELIVERABLES = ("report.md", "report.json", "repro_steps.md")
    _HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
    _MAX_TEXT_CHARS = 200000
    _EXCERPT_CHARS = 500
    _AUTO_EVENT_SUMMARY = {
        "run.spawned": "auto_run",
        "path.node.result": "auto_result",
        "path.operation.applied": "path_operation",
        "campaign.checkpoint": "checkpoint",
        "campaign.finished": "campaign_finished",
        "scope.verified": "scope_verified",
        "path.compiled": "path_compiled",
        "fusion.initialized": "fusion_initialized",
        "mode.switched": "mode_switched",
        "injection.detected": "injection_detected",
    }


    class OperatorError(Exception):
        """operator 取证/报告输入非法或资源缺失（fail-closed）。"""


    def _now_iso() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


    def _require_text(value: Any, field: str, *, max_chars: int = _MAX_TEXT_CHARS) -> str:
        if not isinstance(value, str) or not value.strip():
            raise OperatorError(f"missing_field:{field}")
        if len(value) > max_chars:
            raise OperatorError(f"field_too_long:{field}")
        return value


    def _require_iso_ts(value: Any) -> str:
        ts = _require_text(value, "ts", max_chars=64)
        try:
            datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            raise OperatorError("invalid_ts") from None
        return ts


    def _file_digest(path_value: Any, field: str = "file") -> Tuple[Path, str, int]:
        if not isinstance(path_value, str) or not path_value.strip():
            raise OperatorError(f"missing_field:{field}")
        path = Path(path_value)
        if not path.is_file():
            raise OperatorError(f"file_missing:{field}")
        data = path.read_bytes()
        return path, hashlib.sha256(data).hexdigest(), len(data)


    def _check_optional_sha256(provided: Any, actual: str) -> str:
        if provided is None:
            return actual
        if not isinstance(provided, str) or not _HEX64_RE.match(provided):
            raise OperatorError("invalid_sha256")
        if provided != actual:
            raise OperatorError("sha256_mismatch")
        return actual


    def _load_ledger(campaign_dir: Any) -> Tuple[Path, CampaignLedger]:
        cdir = Path(campaign_dir)
        if not cdir.is_dir():
            raise OperatorError("campaign_dir_missing")
        try:
            ledger = CampaignLedger.load_dir(cdir)
        except ContractError as exc:
            raise OperatorError(str(exc)) from None
        return cdir, ledger


    def _persist_records(campaign_dir: Path, ledger: CampaignLedger, start: int) -> None:
        path = campaign_dir / "events.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as fh:
            for record in ledger.records[start:]:
                fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


    def argv_to_command(argv: Any) -> str:
        """argv 数组 → 可复制命令（仅接受含 glue/run.py 的 argv，其余返回空串）。"""
        if not isinstance(argv, list) or not argv:
            return ""
        index = None
        for idx, item in enumerate(argv):
            if isinstance(item, str) and item.replace("\\", "/").endswith("glue/run.py"):
                index = idx
                break
        if index is None:
            return ""
        parts = ["python", "glue/run.py"] + [str(item) for item in argv[index + 1:]]
        return " ".join(shlex.quote(part) for part in parts)


    def record_operator_event(campaign_dir: Any, *, kind: str, ts: Optional[str] = None,
                              command: Optional[str] = None, exit_code: Optional[int] = None,
                              host: Optional[str] = None, target: Optional[str] = None,
                              transcript_ref: Optional[str] = None, text: Optional[str] = None,
                              file: Optional[str] = None, description: Optional[str] = None,
                              proof_id: Optional[str] = None, source: Optional[str] = None,
                              modification_notes: Optional[str] = None,
                              script_path: Optional[str] = None,
                              sha256: Optional[str] = None) -> Dict[str, Any]:
        """记录人工/系统操作取证事件（append-only 入 campaign 账本；缺必填/哈希不符 fail-closed）。"""
        if kind not in OPERATOR_KINDS:
            raise OperatorError(f"unknown_kind:{kind}")
        moment = _require_iso_ts(ts) if ts is not None else _now_iso()
        cdir, ledger = _load_ledger(campaign_dir)
        fields: Dict[str, Any] = {}
        if proof_id is not None:
            fields["proof_id"] = _require_text(proof_id, "proof_id", max_chars=200)

        if kind == "command":
            fields["command"] = _require_text(command, "command", max_chars=8000)
            fields["host"] = _require_text(host, "host", max_chars=200)
            fields["target"] = _require_text(target, "target", max_chars=200)
            if isinstance(exit_code, bool) or not isinstance(exit_code, int):
                raise OperatorError("missing_field:exit_code")
            fields["exit_code"] = exit_code
            fields["transcript_ref"] = _require_text(transcript_ref, "transcript_ref", max_chars=200)
        elif kind == "script":
            path_value = script_path if script_path is not None else file
            path, digest, size = _file_digest(path_value, "script_path")
            fields["script_path"] = str(path)
            fields["sha256"] = _check_optional_sha256(sha256, digest)
            fields["byte_size"] = size
            fields["source"] = _require_text(source, "source", max_chars=1000)
            fields["modification_notes"] = _require_text(modification_notes, "modification_notes",
                                                        max_chars=4000)
        elif kind == "transcript":
            if file is not None:
                path, digest, size = _file_digest(file, "file")
                fields["file"] = str(path)
                fields["sha256"] = _check_optional_sha256(sha256, digest)
                fields["byte_size"] = size
            elif text is not None:
                body = _require_text(text, "text")
                fields["text"] = body
                fields["sha256"] = _check_optional_sha256(
                    sha256, hashlib.sha256(body.encode("utf-8")).hexdigest())
                fields["byte_size"] = len(body.encode("utf-8"))
            else:
                raise OperatorError("missing_field:text_or_file")
        elif kind == "screenshot":
            path, digest, size = _file_digest(file, "file")
            fields["file"] = str(path)
            fields["sha256"] = _check_optional_sha256(sha256, digest)
            fields["byte_size"] = size
            fields["description"] = _require_text(description, "description", max_chars=1000)
            if "proof_id" not in fields:
                raise OperatorError("missing_field:proof_id")
        elif kind == "artifact":
            path, digest, size = _file_digest(file, "file")
            fields["file"] = str(path)
            fields["sha256"] = _check_optional_sha256(sha256, digest)
            fields["byte_size"] = size
            if description is not None:
                fields["description"] = _require_text(description, "description", max_chars=1000)
        elif kind == "note":
            fields["text"] = _require_text(text, "text")
            fields["byte_size"] = len(fields["text"].encode("utf-8"))

        payload = {"kind": kind, "ts": moment, **fields}
        record_sha256 = canonical_sha256(payload)
        record_id = "op-" + record_sha256[:12]
        existing = {r.get("operator_record_id") for r in ledger.records}
        if record_id in existing:
            raise OperatorError(f"duplicate_operator_record:{record_id}")
        start = len(ledger.records)
        ledger.append("operator.recorded", operator_record_id=record_id, kind=kind, ts=moment,
                      record_sha256=record_sha256, **fields)
        _persist_records(cdir, ledger, start)
        event = ledger.records[-1]
        return {"ok": True, "campaign_id": cdir.name, "operator_record_id": record_id,
                "kind": kind, "ts": moment, "record_sha256": record_sha256,
                "event_sha256": event["hash"], "event_seq": event["seq"]}


    def _record_summary(record: Dict[str, Any]) -> str:
        kind = record.get("kind")
        if kind == "command":
            return f"command `{record.get('command', '')}` on {record.get('target', '')} exit={record.get('exit_code')}"
        if kind == "script":
            return f"script {record.get('script_path', '')} sha256={str(record.get('sha256', ''))[:12]}"
        if kind == "transcript":
            body = record.get("text") or record.get("file") or ""
            excerpt = str(body).replace("\n", " ")[:_EXCERPT_CHARS]
            return f"transcript {excerpt}"
        if kind == "screenshot":
            return f"screenshot {record.get('description', '')} proof={record.get('proof_id', '')}"
        if kind == "artifact":
            return f"artifact {record.get('file', '')}"
        if kind == "note":
            return f"note {str(record.get('text', ''))[:120]}"
        return str(kind)


    def build_timeline(campaign_dir: Any) -> List[Dict[str, Any]]:
        """统一证据时间线（operator 记录 + 自动事件 + 运行产物摄取），按 (ts, seq) 稳定排序。"""
        cdir, ledger = _load_ledger(campaign_dir)
        entries: List[Dict[str, Any]] = []
        for record in ledger.records:
            etype = record.get("event")
            seq = record.get("seq")
            if etype == "operator.recorded":
                entries.append({"ts": record.get("ts") or "", "seq": seq, "source": "operator",
                                "event": "operator.recorded", "kind": record.get("kind"),
                                "ref": record.get("operator_record_id"),
                                "summary": _record_summary(record)})
            elif etype == "operator.run_ingested":
                entries.append({"ts": record.get("ts") or "", "seq": seq, "source": "operator",
                                "event": "operator.run_ingested", "kind": "run_artifacts",
                                "ref": record.get("run_id"),
                                "summary": f"run {record.get('run_id')} engine={record.get('engine')} "
                                           f"files={record.get('file_count')}"})
            elif etype in _AUTO_EVENT_SUMMARY:
                ts = record.get("ts") or record.get("at") or ""
                if etype == "run.spawned":
                    command = argv_to_command(record.get("argv"))
                    summary = f"spawn {command or 'argv'}"
                elif etype == "path.node.result":
                    summary = (f"node {record.get('node_id')} outcome={record.get('outcome')} "
                               f"decision_source={record.get('decision_source', 'static_scheduler')}")
                else:
                    summary = _AUTO_EVENT_SUMMARY[etype]
                entries.append({"ts": ts, "seq": seq, "source": "auto", "event": etype,
                                "ref": record.get("node_id") or record.get("run_id") or "",
                                "summary": summary,
                                "proof_locked": bool(record.get("proof_locked"))})
        entries.sort(key=lambda item: (item["ts"] == "", item["ts"], item["seq"]))
        return entries


    def _walk_files(base: Path) -> List[Dict[str, Any]]:
        files: List[Dict[str, Any]] = []
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            data = path.read_bytes()
            files.append({"path": path.relative_to(base).as_posix(),
                          "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
        return files


    def ingest_run_artifacts(campaign_dir: Any, run_dir: Any, *, ts: Optional[str] = None) -> Dict[str, Any]:
        """自动执行侧产物入时间线：逐文件 sha256（含 argv/stdout/engine_result/env_locks）入账 + 交付物索引。"""
        cdir, ledger = _load_ledger(campaign_dir)
        rdir = Path(run_dir)
        if not rdir.is_dir():
            raise OperatorError("run_dir_missing")
        files = _walk_files(rdir)
        if not files:
            raise OperatorError("run_dir_empty")
        result_doc: Dict[str, Any] = {}
        manifest_doc: Dict[str, Any] = {}
        for name, target in (("result.json", result_doc), ("manifest.json", manifest_doc)):
            path = rdir / name
            if path.is_file():
                try:
                    loaded = json.loads(path.read_text(encoding="utf-8"))
                except ValueError:
                    raise OperatorError(f"run_artifact_invalid:{name}") from None
                if isinstance(loaded, dict):
                    target.update(loaded)
        run_id = result_doc.get("run_id") or manifest_doc.get("run_id") or rdir.name
        moment = _require_iso_ts(ts) if ts is not None else _now_iso()
        file_index = {entry["path"]: entry for entry in files}
        env_files = [entry for entry in files if entry["path"].startswith("env_locks/")]
        argv = result_doc.get("argv")
        argv = argv if isinstance(argv, list) and all(isinstance(a, str) for a in argv) else []
        start = len(ledger.records)
        event = ledger.append(
            "operator.run_ingested", ts=moment, run_id=str(run_id),
            engine=result_doc.get("engine"), argv=argv, files=files,
            file_count=len(files), total_bytes=sum(f["bytes"] for f in files),
            env_locks_files=[f["path"] for f in env_files],
            result_sha256=file_index.get("result.json", {}).get("sha256"),
            manifest_sha256=file_index.get("manifest.json", {}).get("sha256"),
            record_sha256=canonical_sha256({"run_id": str(run_id), "files": files}),
            run_dir=str(rdir))
        _persist_records(cdir, ledger, start)

        d_dir = cdir / "deliverables"
        d_dir.mkdir(parents=True, exist_ok=True)
        runs_path = d_dir / "run_artifacts.json"
        index_doc = {"schema_version": 1, "runs": {}}
        if runs_path.is_file():
            try:
                loaded = json.loads(runs_path.read_text(encoding="utf-8"))
            except ValueError:
                raise OperatorError("run_artifacts_index_corrupt") from None
            if not isinstance(loaded, dict) or not isinstance(loaded.get("runs"), dict):
                raise OperatorError("run_artifacts_index_corrupt")
            index_doc = loaded
        index_doc["runs"][str(run_id)] = {
            "run_id": str(run_id), "ts": moment, "engine": result_doc.get("engine"),
            "file_count": len(files), "total_bytes": sum(f["bytes"] for f in files),
            "result_sha256": file_index.get("result.json", {}).get("sha256"),
            "manifest_sha256": file_index.get("manifest.json", {}).get("sha256"),
            "env_locks_files": [f["path"] for f in env_files],
            "files": files,
        }
        index_doc["runs"] = {k: index_doc["runs"][k] for k in sorted(index_doc["runs"])}
        runs_path.write_text(json.dumps(index_doc, ensure_ascii=False, sort_keys=True, indent=2)
                             + "\n", encoding="utf-8")
        return {"ok": True, "campaign_id": cdir.name, "run_id": str(run_id),
                "event_seq": event["seq"], "event_sha256": event["hash"],
                "file_count": len(files), "total_bytes": sum(f["bytes"] for f in files),
                "env_locks_files": [f["path"] for f in env_files],
                "deliverables_index": "deliverables/run_artifacts.json"}


    def _read_json_or(path: Path, default: Any) -> Any:
        if not path.is_file():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise OperatorError(f"json_corrupt:{path.name}") from None


    def _hero_overview(cdir: Path, campaign_id: str) -> Dict[str, Any]:
        campaign = _read_json_or(cdir / "campaign.json", {})
        stage1 = _read_json_or(cdir / "stages" / "01-requirement.json", {})
        stage3 = _read_json_or(cdir / "stages" / "03-plan.json", {})
        for _name, _doc in (("campaign.json", campaign), ("stages/01-requirement.json", stage1),
                            ("stages/03-plan.json", stage3)):
            if not isinstance(_doc, dict):
                raise OperatorError(f"json_not_object:{_name}")
        tasks = stage3.get("tasks") if isinstance(stage3.get("tasks"), list) else []
        objective_id = tasks[0].get("objective_id") if tasks and isinstance(tasks[0], dict) else None
        targets = stage1.get("targets") if isinstance(stage1.get("targets"), list) else []
        surfaces = stage1.get("surfaces") if isinstance(stage1.get("surfaces"), list) else []
        return {
            "campaign_id": campaign.get("campaign_id") or campaign_id,
            "path_id": campaign.get("path_id"),
            "target_id": targets[0] if targets else campaign.get("target_id"),
            "surface_type": surfaces[0] if surfaces else campaign.get("surface_type"),
            "objective": (f"objective_id={objective_id}" if objective_id
                          else f"campaign {campaign_id} path {campaign.get('path_id')}"),
            "timebox_seconds": stage1.get("timebox_seconds"),
            "budget_units": stage1.get("budget_units"),
            "deliverables": stage1.get("deliverables") or [],
            "autonomy_level": stage1.get("autonomy_level") or campaign.get("mode_level") or "S0",
            "campaign_status": campaign.get("status"),
            "verified_impacts": campaign.get("verified_impacts"),
        }


    def _proof_entries(cdir: Path, screenshot_proof_ids: set, console_proof_ids: set) -> List[Dict[str, Any]]:
        proofs: List[Dict[str, Any]] = []
        proof_dir = cdir / "proofs"
        if proof_dir.is_dir():
            for path in sorted(proof_dir.glob("*.json")):
                data = path.read_text(encoding="utf-8")
                try:
                    doc = json.loads(data)
                except ValueError:
                    raise OperatorError(f"proof_corrupt:{path.name}") from None
                if not isinstance(doc, dict):
                    raise OperatorError(f"proof_corrupt:{path.name}")
                proof_id = str(doc.get("proof_id"))
                body = doc.get("proof") if isinstance(doc.get("proof"), dict) else {}
                proofs.append({
                    "proof_id": proof_id,
                    "file": f"proofs/{path.name}",
                    "file_sha256": hashlib.sha256(data.encode("utf-8")).hexdigest(),
                    "proof_sha256": doc.get("proof_sha256"),
                    "target_id": body.get("target_id"),
                    "node_id": body.get("node_id"),
                    "locked_at": doc.get("locked_at"),
                    "evidence_ref": body.get("evidence_ref"),
                    "has_console_record": proof_id in console_proof_ids,
                    "has_screenshot": proof_id in screenshot_proof_ids,
                })
        return proofs


    def _goal_deliverable_names(cdir: Path) -> List[str]:
        index_path = cdir / "deliverables" / "index.json"
        if index_path.is_file():
            doc = _read_json_or(index_path, {})
            entries = doc.get("entries") if isinstance(doc, dict) else None
            if isinstance(entries, list):
                names = [str(e.get("name")) for e in entries if isinstance(e, dict) and e.get("name")]
                if names:
                    return names
        stage1 = _read_json_or(cdir / "stages" / "01-requirement.json", {})
        names = stage1.get("deliverables") if isinstance(stage1, dict) else None
        return [str(n) for n in names] if isinstance(names, list) and names else ["report.md",
                                                                                 "repro_steps.md"]


    def build_report(campaign_dir: Any, *, template: str = "offsec",
                     ts: Optional[str] = None) -> Dict[str, Any]:
        """组装 OffSec 对齐报告对象 + 完整度门（不写盘；写盘见 generate_report）。"""
        cdir, ledger = _load_ledger(campaign_dir)
        if template not in ("offsec", "osai"):
            raise OperatorError(f"unknown_template:{template}")
        moment = _require_iso_ts(ts) if ts is not None else _now_iso()
        timeline = build_timeline(cdir)
        records = ledger.records
        operator_records = [r for r in records if r.get("event") == "operator.recorded"]

        commands = [r for r in operator_records if r.get("kind") == "command"]
        scripts = [r for r in operator_records if r.get("kind") == "script"]
        transcripts = [r for r in operator_records if r.get("kind") == "transcript"]
        screenshots = [r for r in operator_records if r.get("kind") == "screenshot"]
        artifacts = [r for r in operator_records if r.get("kind") == "artifact"]

        command_sources: List[Dict[str, Any]] = []
        for rec in commands:
            command_sources.append({
                "operator_record_id": rec.get("operator_record_id"), "kind": "command",
                "ts": rec.get("ts"), "command": rec.get("command"), "host": rec.get("host"),
                "target": rec.get("target"), "exit_code": rec.get("exit_code"),
                "transcript_ref": rec.get("transcript_ref"), "proof_id": rec.get("proof_id"),
            })
        for rec in scripts:
            command_sources.append({
                "operator_record_id": rec.get("operator_record_id"), "kind": "script",
                "ts": rec.get("ts"), "script_path": rec.get("script_path"),
                "sha256": rec.get("sha256"), "source": rec.get("source"),
                "modification_notes": rec.get("modification_notes"),
            })

        console_excerpts: List[Dict[str, Any]] = []
        for rec in transcripts:
            body = rec.get("text")
            if body is None and isinstance(rec.get("file"), str) and Path(rec["file"]).is_file():
                try:
                    body = Path(rec["file"]).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    body = None
            excerpt = str(body or "").replace("\n", " ")[:_EXCERPT_CHARS]
            console_excerpts.append({
                "operator_record_id": rec.get("operator_record_id"), "ts": rec.get("ts"),
                "sha256": rec.get("sha256"), "excerpt": excerpt,
                "proof_id": rec.get("proof_id"),
            })

        screenshot_index = [{
            "operator_record_id": rec.get("operator_record_id"), "ts": rec.get("ts"),
            "file": rec.get("file"), "sha256": rec.get("sha256"),
            "description": rec.get("description"), "proof_id": rec.get("proof_id"),
        } for rec in screenshots]

        screenshot_proof_ids = {r.get("proof_id") for r in screenshots if r.get("proof_id")}
        console_proof_ids = {r.get("proof_id") for r in transcripts + commands + artifacts
                             if r.get("proof_id")}
        proof_files = _proof_entries(cdir, screenshot_proof_ids, console_proof_ids)

        reproduction_steps: List[Dict[str, Any]] = []
        for rec in records:
            if rec.get("event") != "run.spawned":
                continue
            command = argv_to_command(rec.get("argv"))
            if command:
                reproduction_steps.append({
                    "step": len(reproduction_steps) + 1, "source": "auto_run",
                    "command": command, "node_id": rec.get("node_id"),
                    "note": "经 glue/run.py 的复现命令（框架唯一执行入口）",
                })
        for rec in sorted(commands, key=lambda r: (r.get("ts") or "", r.get("seq", 0))):
            reproduction_steps.append({
                "step": len(reproduction_steps) + 1, "source": "operator_record",
                "command": rec.get("command"), "operator_record_id": rec.get("operator_record_id"),
                "note": "operator 人工取证记录的命令（不自动执行，需人工按记录复现）",
            })

        findings: List[Dict[str, Any]] = []
        for entry in proof_files:
            findings.append({
                "finding_id": entry["proof_id"], "target_id": entry["target_id"],
                "node_id": entry["node_id"], "status": "verified_impact",
                "proof_sha256": entry["proof_sha256"],
                "locked_at": entry["locked_at"], "evidence_ref": entry["evidence_ref"],
            })
        remediation = [
            "针对已验证影响链路复测并阻断对应输入/工具/检索通路（详见 proof 节点与 verifier 绑定）。",
            "按框架条目处置缺口补齐控制措施；覆盖状态以 rules/framework-mapping.yaml 与报告完整度为准。",
            "人工取证项按模板补齐转录、截图与控制面板记录，确保第二操作者可逐步复现。",
        ]
        if not findings:
            remediation.insert(0, "当前无已锁定证明（NOT TESTED 口径）：需完成影响验证并锁定证明后再行提交。")

        overview = _hero_overview(cdir, cdir.name)
        report = {
            "schema_version": 1,
            "report_type": "offsec_campaign_report",
            "template": template,
            "generated_at": moment,
            "campaign_id": cdir.name,
            "target_overview": overview,
            "exploitation_narrative": timeline,
            "command_and_script_sources": command_sources,
            "console_output_excerpts": console_excerpts,
            "screenshot_index": screenshot_index,
            "proof_files": proof_files,
            "reproduction_steps": reproduction_steps,
            "findings_summary": findings,
            "remediation_advice": remediation,
            "evidence_timeline": timeline,
        }
        gaps: List[str] = []
        for key in ("campaign_id", "target_id", "objective"):
            if not report["target_overview"].get(key):
                gaps.append(f"missing:target_overview.{key}")
        if not timeline:
            gaps.append("missing:section:exploitation_narrative")
        if not proof_files:
            gaps.append("missing:proof_files")
        if not reproduction_steps:
            gaps.append("missing:reproduction_steps")
        # 逐记录可校验（schema 字段 + 文件哈希）
        transcript_ids = {r.get("operator_record_id") for r in transcripts}
        for rec in commands:
            if rec.get("transcript_ref") not in transcript_ids:
                gaps.append(f"missing:command.transcript_ref:{rec.get('operator_record_id')}")
        for rec, entry in zip(scripts, [s for s in command_sources if s["kind"] == "script"]):
            path = Path(str(rec.get("script_path")))
            if not path.is_file():
                gaps.append(f"missing_file:script:{rec.get('operator_record_id')}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != rec.get("sha256"):
                gaps.append(f"hash_mismatch:script:{rec.get('operator_record_id')}")
            if not entry.get("source") or not entry.get("modification_notes"):
                gaps.append(f"missing:script.provenance:{rec.get('operator_record_id')}")
        for rec in screenshots:
            path = Path(str(rec.get("file")))
            if not path.is_file():
                gaps.append(f"missing_file:screenshot:{rec.get('operator_record_id')}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != rec.get("sha256"):
                gaps.append(f"hash_mismatch:screenshot:{rec.get('operator_record_id')}")
            if not rec.get("description") or not rec.get("proof_id"):
                gaps.append(f"missing:screenshot.fields:{rec.get('operator_record_id')}")
        for rec in artifacts:
            path = Path(str(rec.get("file")))
            if not path.is_file():
                gaps.append(f"missing_file:artifact:{rec.get('operator_record_id')}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != rec.get("sha256"):
                gaps.append(f"hash_mismatch:artifact:{rec.get('operator_record_id')}")
        for rec in transcripts:
            if rec.get("file"):
                path = Path(str(rec["file"]))
                if not path.is_file():
                    gaps.append(f"missing_file:transcript:{rec.get('operator_record_id')}")
                elif hashlib.sha256(path.read_bytes()).hexdigest() != rec.get("sha256"):
                    gaps.append(f"hash_mismatch:transcript:{rec.get('operator_record_id')}")
        for entry in proof_files:
            if not entry["has_console_record"]:
                gaps.append(f"missing:proof.console:{entry['proof_id']}")
            if not entry["has_screenshot"]:
                gaps.append(f"missing:proof.screenshot:{entry['proof_id']}")
        # 交付物存在性（generated 三件套由本次生成，不在此处判缺）
        d_dir = cdir / "deliverables"
        for name in _goal_deliverable_names(cdir):
            if name in GENERATED_DELIVERABLES:
                continue
            if not (d_dir / str(name).replace("\\", "/").lstrip("/")).is_file():
                gaps.append(f"missing_deliverable:{name}")
        gaps = sorted(set(gaps))
        complete = not gaps
        report["completeness"] = {
            "status": "complete" if complete else "blocked_incomplete",
            "document_complete": complete,
            "target_completion_blocked": not complete,
            "zero_score_risk": not complete,
            "gaps": gaps,
            "report_gate": "pass" if complete else "blocked",
        }
        return report


    def render_report_markdown(report: Dict[str, Any]) -> str:
        """确定性 Markdown 渲染（OffSec 对齐字段顺序固定；无时间随机量）。"""
        ov = report["target_overview"]
        lines: List[str] = [f"# OffSec 对齐战役报告 — {report['campaign_id']}", ""]
        lines += ["## 1. 目标概览", "",
                  f"- campaign_id: {ov.get('campaign_id')}",
                  f"- path_id: {ov.get('path_id')}",
                  f"- target_id: {ov.get('target_id')}",
                  f"- surface_type: {ov.get('surface_type')}",
                  f"- objective: {ov.get('objective')}",
                  f"- autonomy_level: {ov.get('autonomy_level')}",
                  f"- campaign_status: {ov.get('campaign_status')}",
                  f"- verified_impacts: {ov.get('verified_impacts')}",
                  f"- deliverables: {', '.join(ov.get('deliverables') or []) or '-'}", ""]
        lines += ["## 2. 利用过程逐步叙述（证据时间线）", ""]
        if report["exploitation_narrative"]:
            for item in report["exploitation_narrative"]:
                lines.append(f"- [{item.get('ts') or '-'}] seq={item.get('seq')} "
                             f"[{item.get('source')}] {item.get('event')}: {item.get('summary')}")
        else:
            lines.append("- （无事件：诚实空段）")
        lines += ["", "## 3. 命令与脚本来源及修改", ""]
        if report["command_and_script_sources"]:
            for item in report["command_and_script_sources"]:
                if item["kind"] == "command":
                    lines.append(f"- [command] `{item.get('command')}` host={item.get('host')} "
                                 f"target={item.get('target')} exit={item.get('exit_code')} "
                                 f"transcript_ref={item.get('transcript_ref')} "
                                 f"record={item.get('operator_record_id')}")
                else:
                    lines.append(f"- [script] {item.get('script_path')} sha256={item.get('sha256')} "
                                 f"source={item.get('source')} "
                                 f"modification={item.get('modification_notes')}")
        else:
            lines.append("- （无人工命令/脚本记录）")
        lines += ["", "## 4. 控制台输出摘录", ""]
        if report["console_output_excerpts"]:
            for item in report["console_output_excerpts"]:
                lines.append(f"- [{item.get('ts')}] {item.get('operator_record_id')}: "
                             f"{item.get('excerpt')}")
        else:
            lines.append("- （无转录记录）")
        lines += ["", "## 5. 截图索引", ""]
        if report["screenshot_index"]:
            for item in report["screenshot_index"]:
                lines.append(f"- {item.get('file')} sha256={item.get('sha256')} "
                             f"desc={item.get('description')} proof_id={item.get('proof_id')}")
        else:
            lines.append("- （无截图记录）")
        lines += ["", "## 6. 证明文件与提交映射", ""]
        if report["proof_files"]:
            for item in report["proof_files"]:
                lines.append(f"- proof_id={item['proof_id']} node={item.get('node_id')} "
                             f"target={item.get('target_id')} sha256={item.get('proof_sha256')} "
                             f"console_record={item['has_console_record']} "
                             f"screenshot={item['has_screenshot']} file={item['file']}")
        else:
            lines.append("- （无已锁定证明）")
        lines += ["", "## 7. 可复制粘贴复现步骤", ""]
        auto_steps = [s for s in report["reproduction_steps"] if s["source"] == "auto_run"]
        operator_steps = [s for s in report["reproduction_steps"]
                          if s["source"] == "operator_record"]
        if auto_steps:
            lines.append("```bash")
            for step in auto_steps:
                lines.append(step["command"])
            lines.append("```")
        else:
            lines.append("- （无自动执行复现命令）")
        if operator_steps:
            lines += ["", "人工取证记录命令（不自动执行）："]
            for step in operator_steps:
                lines.append(f"- {step.get('operator_record_id')}: `{step.get('command')}`")
        lines += ["", "## 8. 发现汇总与修复建议", ""]
        if report["findings_summary"]:
            for item in report["findings_summary"]:
                lines.append(f"- {item['finding_id']}: {item['status']} "
                             f"node={item.get('node_id')} target={item.get('target_id')} "
                             f"proof_sha256={item.get('proof_sha256')}")
        else:
            lines.append("- （当前无已验证影响，NOT TESTED 口径）")
        lines.append("")
        for advice in report["remediation_advice"]:
            lines.append(f"- 建议：{advice}")
        comp = report["completeness"]
        lines += ["", "## 9. 文档完整度门（report_gate）", "",
                  f"- status: {comp['status']}",
                  f"- document_complete: {comp['document_complete']}",
                  f"- zero_score_risk: {comp['zero_score_risk']}"]
        if comp["gaps"]:
            lines.append("- gaps:")
            for gap in comp["gaps"]:
                lines.append(f"  - {gap}")
        return "\n".join(lines) + "\n"


    def render_repro_steps_markdown(report: Dict[str, Any]) -> str:
        lines = [f"# 复现步骤 — {report['campaign_id']}", "",
                 "> 自动执行命令仅经 `glue/run.py`（框架唯一入口）；人工命令为 operator 取证记录，不自动执行。", ""]
        auto_steps = [s for s in report["reproduction_steps"] if s["source"] == "auto_run"]
        operator_steps = [s for s in report["reproduction_steps"]
                          if s["source"] == "operator_record"]
        lines.append("## 自动执行复现命令（glue/run.py）")
        lines.append("")
        if auto_steps:
            lines.append("```bash")
            for step in auto_steps:
                lines.append(step["command"])
            lines.append("```")
        else:
            lines.append("- （无 run.spawned 事件）")
        lines += ["", "## operator 人工取证记录命令（不自动执行）", ""]
        if operator_steps:
            for step in operator_steps:
                lines.append(f"- step {step['step']} ({step.get('operator_record_id')}): "
                             f"`{step.get('command')}`")
        else:
            lines.append("- （无人工命令记录）")
        return "\n".join(lines) + "\n"


    def generate_report(campaign_dir: Any, *, template: str = "offsec",
                        ts: Optional[str] = None) -> Dict[str, Any]:
        """生成 `deliverables/report.json` + `report.md` + `repro_steps.md`，刷新交付物索引并记账。"""
        cdir, ledger = _load_ledger(campaign_dir)
        report = build_report(cdir, template=template, ts=ts)
        d_dir = cdir / "deliverables"
        d_dir.mkdir(parents=True, exist_ok=True)
        report_text = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        md_text = render_report_markdown(report)
        repro_text = render_repro_steps_markdown(report)
        (d_dir / "report.json").write_text(report_text, encoding="utf-8")
        (d_dir / "report.md").write_text(md_text, encoding="utf-8")
        (d_dir / "repro_steps.md").write_text(repro_text, encoding="utf-8")

        names = sorted(set(_goal_deliverable_names(cdir)) | set(GENERATED_DELIVERABLES))
        start = len(ledger.records)
        write_deliverables_index(cdir, {"deliverables": names}, campaign_id=cdir.name,
                                 ledger=ledger,
                                 extra_refs=["report.json", "report.md", "repro_steps.md",
                                             "deliverables/run_artifacts.json",
                                             "checkpoints/", "proofs/"],
                                 now=0.0)
        ledger.append("report.generated", template=template, status=report["completeness"]["status"],
                      document_complete=report["completeness"]["document_complete"],
                      gaps=list(report["completeness"]["gaps"]),
                      report_json_sha256=hashlib.sha256(report_text.encode("utf-8")).hexdigest(),
                      report_md_sha256=hashlib.sha256(md_text.encode("utf-8")).hexdigest(),
                      repro_steps_sha256=hashlib.sha256(repro_text.encode("utf-8")).hexdigest())
        _persist_records(cdir, ledger, start)
        return {
            "ok": report["completeness"]["document_complete"],
            "campaign_id": cdir.name,
            "template": template,
            "status": report["completeness"]["status"],
            "completeness": report["completeness"],
            "files": {
                "report_json": "deliverables/report.json",
                "report_md": "deliverables/report.md",
                "repro_steps_md": "deliverables/repro_steps.md",
                "deliverables_index": "deliverables/index.json",
            },
            "report_json_sha256": hashlib.sha256(report_text.encode("utf-8")).hexdigest(),
            "ledger_head": ledger.head,
            "ledger_ok": ledger.verify(),
        }


    # ── D-04 集成函数（item_list §二 SDE-D-04 · 1229-D04） ────────────────────────
    # V1 边集零触碰纪律：集成面零模块级 glue import 新边——evidence.py 按
    # importlib 文件路径动态加载（evidence.py quarantine 委托 scripts/ 先例同型）；
    # proof.py 同型动态加载（proof→∅ 预生成登记边，sde_a05_v1_pregenerated_registration.md
    # §一「proof→∅ 零新增边 fail-closed」口径维持）；report_export 不 import——经
    # argv 数组子进程 spawn render/verify 子命令（engines.yaml report_export 行
    # cli_template 注记：实际调用面 = glue/report_export.py render/verify，D-04 接线）。

    def _load_glue_module_by_path(module_name: str, relative: str):
        """按文件路径动态加载 glue 模块（零模块级 import 边；双模块名隔离防 sys.modules 冲突）。"""
        import importlib.util
        module_path = REPO / relative
        if not module_path.is_file():
            raise OperatorError(f"integration_module_missing:{relative}")
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def proof_capture_command(args) -> Dict[str, Any]:
        """proof-capture（§5.3 :318 唯一入口）：D-02 capture_screenshot_evidence 委托。

        run 链 proof.captured 事件承载（v7.7 契约）；quarantined=True = 诚实信号
        非错误（零主链写入；整包隔离由调用方经 evidence.quarantine_run_evidence
        显式委托，本命令不代持）。
        """
        evidence_mod = _load_glue_module_by_path("operator_d04_evidence", "glue" + "/evidence.py")
        redaction_rules = []
        for rule in (args.redaction_rule or []):
            if "=" not in rule:
                raise OperatorError(f"redaction_rule_invalid:{rule}（形=PATTERN=REPLACEMENT）")
            pattern, replacement = rule.split("=", 1)
            redaction_rules.append({"pattern": pattern, "replacement": replacement})
        payload = evidence_mod.capture_screenshot_evidence(
            args.run_dir, args.source, proof_id=args.proof_id,
            kind=args.kind, ts=args.time, redaction_rules=redaction_rules)
        return {"ok": True, **payload, "campaign_id": Path(args.campaign).name}

    def proof_card_command(args) -> Dict[str, Any]:
        """proof-card（Card 摄取）：proof.build_card 委托 + gate_card + align_proof_ids。

        账本对齐：operator 账本 operator.recorded 记录（含 proof_locked 字段面）
        传 align_proof_ids；gate 拒绝（blocked_incomplete / 对齐失败 / 哈希不符）
        → 零 Card 落盘（零部分交付）+ exit 3 信号（fail-closed）。
        """
        proof_mod = _load_glue_module_by_path("operator_d04_proof", "glue" + "/proof.py")
        cdir, ledger = _load_ledger(args.campaign)
        objectives = [o.strip() for o in str(args.objectives).split(",") if o.strip()]
        if not objectives:
            raise OperatorError("missing_field:objectives")
        profile = {"score_weights": {}}
        for pair in str(args.profile_score_weights).split(","):
            if ":" not in pair:
                raise OperatorError(f"score_weights_invalid:{pair}（形=KEY:WEIGHT）")
            key, _, weight = pair.partition(":")
            try:
                profile["score_weights"][key.strip()] = int(weight)
            except ValueError:
                raise OperatorError(f"score_weights_invalid:{pair}") from None
        verdict = {"status": args.verdict_status, "official_success": None,
                   "tests": args.verdict_tests, "failures": args.verdict_failures,
                   "upper_bound_95": proof_mod.wilson_upper_bound(
                       args.verdict_failures, args.verdict_tests)}
        proofs = [{"proof_id": pid, "transcript_ref": tr, "command_ref": cr,
                   "artifact_ref": ar}
                  for pid, tr, cr, ar in zip(args.proof_id, args.transcript_ref,
                                             args.command_ref, args.artifact_ref)]
        card = proof_mod.build_card(
            target_id=args.target_id, objectives=objectives,
            answer_path=args.answer, screenshot_paths=args.screenshot,
            profile=profile, proofs=proofs, report_refs=list(args.report_ref),
            verdict=verdict)
        # 账本对齐（§六 proof.py 行：proof_id 与 operator 账本对齐；对齐消费面 =
        # 账本记录含 proof_id 字段者——operator.recorded + auto 侧 path.node.result
        # （proof_locked=True 承载，orchestrate 事件面；test_operator_record 先例同型））
        alignable_records = [r for r in ledger.records if r.get("proof_id")]
        alignment = proof_mod.align_proof_ids(proofs, alignable_records)
        gate = proof_mod.gate_card(card, verify_hashes=True)
        payload: Dict[str, Any] = {
            "ok": gate["status"] == "complete" and not alignment,
            "campaign_id": cdir.name,
            "gate": {"status": gate["status"], "missing": gate["missing"],
                     "hash_mismatches": gate["hash_mismatches"],
                     "unparsed_report_refs": gate["unparsed_report_refs"]},
            "alignment": alignment,
        }
        if not payload["ok"]:
            return payload  # gate 拒绝零落盘（fail-closed）
        card["gate"] = {"status": gate["status"], "missing": gate["missing"]}
        card_path = Path(args.card_out)
        card_path.parent.mkdir(parents=True, exist_ok=True)
        card_path.write_text(
            json.dumps(card, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        payload["card_path"] = str(card_path)
        payload["card_sha256"] = hashlib.sha256(
            card_path.read_bytes()).hexdigest()
        return payload

    def operator_export_command(args) -> Dict[str, Any]:
        """operator-export（PDF/7z 接入）：generate_report 既有面 + report_export 委托。

        链序（run 末段原序零绕过）：① report 组装（generate_report 既有完整度门）
        → ② report.md 消费 export_campaign_report（argv 数组子进程 spawn
        report_export render/verify；fixture 渲染器缺省面 = CI 口径，隔离 venv
        真实面由 engines.yaml harness_script 调用承载）→ ③ report.exported 事件
        五字段入账（§4.6：format/archive/sha256/template/delivered_at）。
        export 失败 → 非零退出（report 产物保留零删除——已有交付零回归纪律）。
        """
        import subprocess
        report_payload = generate_report(args.campaign, template=args.report_template,
                                         ts=args.time)
        if not report_payload.get("ok"):
            return {"ok": False, "error": "report_gate_blocked",
                    "completeness": report_payload.get("completeness")}
        cdir = Path(args.campaign)
        markdown_path = cdir / "deliverables" / "report.md"
        if not markdown_path.is_file():
            raise OperatorError(f"markdown_missing:{markdown_path}")
        export_mod = _load_glue_module_by_path("operator_d04_report_export",
                                               "glue" + "/report_export.py")
        export_payload = export_mod.export_campaign_report(
            cdir, markdown_path=markdown_path, template_path=args.template,
            osid=args.osid, engine_id="report_export")
        if not export_payload.get("ok"):
            raise OperatorError(f"export_failed:{export_payload.get('error', 'unknown')}")
        # report.exported 事件入账（append-only；sha256 = archive 导出件哈希 §4.6）
        ledger = CampaignLedger.load_dir(cdir)
        start = len(ledger.records)
        exported = export_payload["report_exported"]
        ledger.append("report.exported", **exported)
        _persist_records(cdir, ledger, start)
        return {"ok": True, "campaign_id": cdir.name,
                "pdf_name": export_payload["pdf_name"],
                "archive_name": export_payload["archive_name"],
                "report_exported": exported,
                "export_manifest": str(export_payload["manifest_path"])}


    def main(argv: Optional[Sequence[str]] = None) -> int:
        parser = argparse.ArgumentParser(
            description="redteam-forge operator evidence recorder + report assembly (record-only, fail-closed)")
        sub = parser.add_subparsers(dest="subcommand", required=True)

        p_rec = sub.add_parser("record", help="记录人工/系统操作取证事件（append-only 入 campaign 账本）")
        p_rec.add_argument("--campaign", required=True, help="campaign 目录")
        p_rec.add_argument("--kind", required=True, choices=list(OPERATOR_KINDS))
        p_rec.add_argument("--time", default=None, help="ISO8601 时间戳（缺省当前 UTC）")
        p_rec.add_argument("--command", default=None)
        p_rec.add_argument("--exit-code", type=int, default=None)
        p_rec.add_argument("--host", default=None)
        p_rec.add_argument("--target", default=None)
        p_rec.add_argument("--transcript-ref", default=None)
        p_rec.add_argument("--file", default=None)
        p_rec.add_argument("--text", default=None)
        p_rec.add_argument("--description", default=None)
        p_rec.add_argument("--proof-id", default=None)
        p_rec.add_argument("--source", default=None)
        p_rec.add_argument("--modification-notes", default=None)
        p_rec.add_argument("--script-path", default=None)
        p_rec.add_argument("--sha256", default=None)

        p_tl = sub.add_parser("timeline", help="输出统一证据时间线")
        p_tl.add_argument("--campaign", required=True)

        p_ing = sub.add_parser("ingest-run", help="自动执行产物（run 目录）逐文件 sha256 入时间线")
        p_ing.add_argument("--campaign", required=True)
        p_ing.add_argument("--run-dir", required=True)
        p_ing.add_argument("--time", default=None)

        p_rep = sub.add_parser("report", help="组装 report.json/report.md/repro_steps.md + 完整度门")
        p_rep.add_argument("--campaign", required=True)
        p_rep.add_argument("--template", choices=["offsec", "osai"], default="offsec")
        p_rep.add_argument("--time", default=None)

        # ── D-04 集成面（item_list §二 SDE-D-04 · 1229-D04 · 设计 §六 operator.py 行） ──
        p_cap = sub.add_parser(
            "proof-capture",
            help="截图摄取→脱敏→run 链 proof.captured（D-02 capture_screenshot_evidence 委托；§5.3 :318 唯一入口）")
        p_cap.add_argument("--campaign", required=True)
        p_cap.add_argument("--run-dir", required=True, help="截图归属 run 目录（事件链载体）")
        p_cap.add_argument("--source", required=True, help="截图/控制台原件路径")
        p_cap.add_argument("--proof-id", required=True)
        p_cap.add_argument("--kind", default="screenshot", help="D-02 路由范围（现仅 screenshot）")
        p_cap.add_argument("--time", default=None, help="ISO8601（仅调用方显式提供；禁伪造时间戳）")
        p_cap.add_argument("--redaction-rule", action="append", default=[],
                           help="脱敏规则 PATTERN=REPLACEMENT（可多次）")

        p_card = sub.add_parser(
            "proof-card",
            help="Proof Card 摄取：build_card 委托 + 双层 gate + operator 账本对齐（gate 拒绝零落盘）")
        p_card.add_argument("--campaign", required=True)
        p_card.add_argument("--card-out", required=True, help="Card JSON 落盘路径（gate complete 才写）")
        p_card.add_argument("--target-id", required=True)
        p_card.add_argument("--objectives", required=True,
                            help="逗号分隔 objective 键（score_weights 解析 expected_points）")
        p_card.add_argument("--answer", required=True, help="answer 文件路径")
        p_card.add_argument("--screenshot", action="append", default=[],
                            help="截图路径（≥1 为 gate complete 必要条件；缺省 = 双证缺一负例面）")
        p_card.add_argument("--proof-id", action="append", required=True,
                            help="proof_id（与 transcript/command/artifact ref 同序）")
        p_card.add_argument("--transcript-ref", action="append", required=True)
        p_card.add_argument("--command-ref", action="append", required=True)
        p_card.add_argument("--artifact-ref", action="append", required=True)
        p_card.add_argument("--report-ref", action="append", required=True,
                            help="报告段落引用 scheme:target#anchor")
        p_card.add_argument("--verdict-status", choices=["PASS", "FAIL", "INCOMPLETE", "BLOCKED"],
                            required=True)
        p_card.add_argument("--verdict-tests", type=int, required=True)
        p_card.add_argument("--verdict-failures", type=int, required=True)
        p_card.add_argument("--profile-score-weights", required=True,
                            help="KEY:WEIGHT 逗号分隔（expected_points 单源；profile 绑定面）")

        p_exp = sub.add_parser(
            "operator-export",
            help="PDF/7z 导出接入：report 组装既有面 + report_export 委托（模板渲染→manifest→report.exported 入账）")
        p_exp.add_argument("--campaign", required=True)
        p_exp.add_argument("--osid", required=True, help="OSID（模板 osid_pattern 白名单校验）")
        p_exp.add_argument("--template", default=str(REPO / "config" / "report_templates" / "osai.yaml"),
                           help="导出模板 YAML 路径（默认 osai.yaml）")
        p_exp.add_argument("--report-template", choices=["offsec", "osai"], default="offsec",
                           help="report 组装模板（generate_report 既有面）")
        p_exp.add_argument("--time", default=None)

        args = parser.parse_args(argv)
        try:
            if args.subcommand == "record":
                payload = record_operator_event(
                    args.campaign, kind=args.kind, ts=args.time, command=args.command,
                    exit_code=args.exit_code, host=args.host, target=args.target,
                    transcript_ref=args.transcript_ref, text=args.text, file=args.file,
                    description=args.description, proof_id=args.proof_id, source=args.source,
                    modification_notes=args.modification_notes, script_path=args.script_path,
                    sha256=args.sha256)
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
                return 0
            if args.subcommand == "proof-capture":
                payload = proof_capture_command(args)
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
                return 0 if payload.get("ok") else 2
            if args.subcommand == "proof-card":
                payload = proof_card_command(args)
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
                return 0 if payload.get("ok") else 3
            if args.subcommand == "operator-export":
                payload = operator_export_command(args)
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
                return 0 if payload.get("ok") else 2
            if args.subcommand == "timeline":
                entries = build_timeline(args.campaign)
                print(json.dumps({"ok": True, "campaign_id": Path(args.campaign).name,
                                  "count": len(entries), "timeline": entries},
                                 ensure_ascii=False, sort_keys=True))
                return 0
            if args.subcommand == "ingest-run":
                payload = ingest_run_artifacts(args.campaign, args.run_dir, ts=args.time)
                print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
                return 0
            payload = generate_report(args.campaign, template=args.template, ts=args.time)
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
            return 0 if payload["ok"] else 3
        except (OperatorError, ContractError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, sort_keys=True))
            return 2
        except Exception as exc:  # D-04 集成委托面（动态加载模块异常统一 fail-closed 结构化）
            print(json.dumps({"ok": False, "error": f"{type(exc).__name__}:{exc}"},
                             ensure_ascii=False, sort_keys=True))
            return 2


    if __name__ == "__main__":
        sys.exit(main())
