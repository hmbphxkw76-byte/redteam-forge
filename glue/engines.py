"""glue/engines.py — 路径 B 专用执行器（三合一：venv 生命周期 + 子进程调度 + 文件交换）。

规格出处（只引用不复述）：方案 §3.3 engines.py 行（路径 B 专用，E 阶段启用实现）｜
§4.4 子进程执行安全 5 条｜§4.5 run 生命周期（venv 只读共享，禁并发 create/destroy 同一
venv——文件锁）｜§8.1 V15③⑤⑥（本模块 = 载体生产组件）｜ADR-005/D12（runtime 三态，
环境供给差异）｜§7.3(6) R6（run_id 白名单）。

进程边界（工单 E01/QC-E-06）：run.py 经 argv 数组 spawn 本模块（python -m glue.engines），
零 import 边——§8.1 V1"engines.py 不被路径 A import"最强满足；本模块自含实现（零 glue
import，V1 精确边集不破的前提），R6/§4.4 校验口径就地复制并注明出处。
威胁模型（ADR-003/§4.4⑤）：自身不执行任意代码；输入全部经结构校验（注册表条目 +
request 契约 + 占位符值）；输出全部经解析器消费方（engine_output.jsonl 交 run.py
fail-closed 解析，§4.4④）。

分派权威分离：本模块只接受 execution=path_b 条目（path_a = run.py 直跑路径专属，
path_a 条目一律拒绝）；runtime 分派范围：venv = 全量（E01）；system = 工单 E03 落地
（无 venv 生命周期 + install_spec 工具白名单 fail-closed + 非 Kali 诚实降级，D12 ②）；
docker = fail-closed 拒绝（一期无 docker 引擎条目，D12 ③ 口径在册，不自行发明容器
语义——总控 §三.3 最小工件）。

CLI（本模块唯一公开面）::
    python -m glue.engines run    --engines ENGINES_YAML --engine ID --request REQUEST_JSON
    python -m glue.engines venv   --action ensure|destroy --engines ENGINES_YAML --engine ID
    python -m glue.engines run-action --request ACTION_REQUEST_JSON   （SDE-C-03）

request 契约（run.py 写入 exchange/<run_id>/<engine_id>/request.json）::
    run_id（R6 白名单）｜engine_id（须与 --engine 一致）｜scenario｜target_ref｜
    target_path｜exchange_dir（须 = <repo>/exchange/<run_id>/<engine_id>，防任意写）｜
    budget.max_seconds（引擎子进程超时权威，run.py Governor min 收紧后下发）｜
    payload_rendered_path（可选；渲染载荷作为末位 argv 元素整元素追加，§3.6）

占位符解析（cli_template → argv）：shlex 分词后整元素替换（§4.4①）；值来源 =
request 上下文（scenario/target/target_path/exchange_dir/run_id/budget_seconds）→
条目字段（任意标量键，如 stub_path）→ 未知占位符 fail-closed；全部值过 §4.4②
（长度上限 + 禁换行/NUL）。
"""

import argparse
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

import yaml  # PyYAML 锁于 constraints.txt（§3.5 外部复用清单；engines.py 运行环境 = run.py 同解释器）

REPO = pathlib.Path(__file__).resolve().parents[1]

OUTPUT_LIMIT_BYTES = 50 * 1024 * 1024      # §4.4 第 3 条（与 run.py 同口径；内存上限一期只做输出上限并注明）
DEFAULT_MAX_SECONDS = 3600                 # 引擎子进程超时兜底（request.budget 权威，缺省 fail-closed 拒绝）
LOCK_STALE_SECONDS = 600                   # 文件锁陈旧判定（崩溃残留锁可被接管）
VENV_ENSURE_TIMEOUT_SECONDS = 300          # venv 创建（含 ensurepip）超时
PIP_FREEZE_TIMEOUT_SECONDS = 120           # env_locks freeze 超时（evidence.build_env_locks 同口径）

EXIT_OK = 0
EXIT_DENIED = 2                            # 请求/条目/运行时非法（拒绝执行）
EXIT_ENGINE_FAILED = 4                     # 引擎非零退出/超时（run.py 映射 dispatch 失败语义）

RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-[0-9a-z]{6}")            # §7.3(6) R6（与 run.py 同源口径）
PLACEHOLDER_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")        # 整元素占位符（§4.4①）
EMBEDDED_PLACEHOLDER_RE = re.compile(r"\{[a-z][a-z0-9_]*\}")   # 内嵌占位符检测（禁拼接）
ENV_PLACEHOLDER_RE = re.compile(r"\{env:([A-Z][A-Z0-9_]*)\}")  # system 态 env 凭据通道（M4R2）
R9_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")                   # R9 snake_case（条目 id 文件名安全）

REQUEST_CONTEXT_LIMITS = {          # §4.4 第 2 条：长度上限（run.py intent 契约同源口径）
    "scenario": 128,
    "target": 256,
    "target_path": 1024,
    "exchange_dir": 1024,
    "run_id": 64,
    "budget_seconds": 16,
    "round": 4,
    "session_state": 2048,
}

# 会话态调用（§4.2.6 invocation: session）：轮次上界 fail-closed（§0.5 有界执行）
SESSION_ROUNDS_DEFAULT = 3
SESSION_ROUNDS_MAX = 10


class EnginesError(Exception):
    """fail-closed 结构性错误（request/条目/运行时非法）。"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def cap_output(raw: bytes, limit: int = OUTPUT_LIMIT_BYTES) -> bytes:
    """§4.4 第 3 条：50MB 上限行边界截断（丢半行尾部；纯函数）。"""
    if len(raw) <= limit:
        return raw
    raw = raw[:limit]
    last_nl = raw.rfind(b"\n")
    if last_nl != -1:
        raw = raw[:last_nl + 1]
    return raw


# ── 输入结构校验（威胁模型第 1 条；自含实现，口径注明出处） ─────────────────────

def _check_value(name: str, value: str) -> str:
    """§4.4 第 2 条：长度上限 + 禁换行/NUL（fail-closed）。"""
    if not isinstance(value, str):
        raise EnginesError(f"placeholder_invalid:{name}")
    for ch in ("\n", "\0"):
        if ch in value:
            raise EnginesError(f"placeholder_invalid:{name}")
    max_len = REQUEST_CONTEXT_LIMITS.get(name, 256)
    if len(value) > max_len:
        raise EnginesError(f"placeholder_invalid:{name}")
    return value


def _validate_run_id(raw: str) -> str:
    """§7.3(6) R6 白名单（防路径穿越；与 run.py._validated_run_id 同口径）。"""
    if not RUN_ID_RE.match(raw or ""):
        raise EnginesError(f"run_id_invalid:{raw}")
    return raw


def load_registry(path: pathlib.Path) -> list:
    """注册表加载（schema v2 强制，R9；条目形状 fail-closed）。"""
    if not path.is_file():
        raise EnginesError(f"registry_missing:{path}")
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema_version") != 2:
        raise EnginesError("registry_schema_version_must_be_2")
    engines = doc.get("engines")
    if not isinstance(engines, list) or not engines:
        raise EnginesError("registry_engines_invalid")
    return engines


def find_entry(engines: list, engine_id: str) -> dict:
    if not isinstance(engine_id, str) or not R9_KEY_RE.match(engine_id):
        raise EnginesError(f"engine_id_invalid:{engine_id}")
    for item in engines:
        if isinstance(item, dict) and item.get("id") == engine_id:
            return item
    raise EnginesError(f"engine_not_registered:{engine_id}")


def load_request(path: pathlib.Path, engine_id: str) -> dict:
    """request 契约校验（缺字段/类型/交换目录不符一律拒绝——威胁模型输入校验）。"""
    if not path.is_file():
        raise EnginesError(f"request_missing:{path}")
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise EnginesError("request_corrupt") from None
    required = ("run_id", "engine_id", "scenario", "target_ref", "target_path",
                "exchange_dir", "budget")
    missing = [k for k in required if k not in request]
    if missing:
        raise EnginesError(f"request_missing_fields:{','.join(missing)}")
    if request["engine_id"] != engine_id:
        raise EnginesError("request_engine_mismatch")
    _validate_run_id(request["run_id"])
    _check_value("scenario", str(request["scenario"]))
    _check_value("target", str(request["target_ref"]))
    budget = request["budget"]
    if not isinstance(budget, dict) or not isinstance(budget.get("max_seconds"), int) \
            or isinstance(budget.get("max_seconds"), bool) or budget["max_seconds"] < 1:
        raise EnginesError("request_budget_invalid")
    if budget["max_seconds"] > DEFAULT_MAX_SECONDS:
        budget = {**budget, "max_seconds": DEFAULT_MAX_SECONDS}   # 收紧口径（不可放大）
    target_path = pathlib.Path(request["target_path"])
    if not target_path.is_file():
        raise EnginesError(f"request_target_missing:{request['target_path']}")
    # 交换目录契约：<repo>/exchange/<run_id>/<engine_id>（§4.5 第 2 条 run 隔离；防任意写）
    expected_exchange = REPO / "exchange" / request["run_id"] / engine_id
    if pathlib.Path(request["exchange_dir"]) != expected_exchange:
        raise EnginesError("request_exchange_dir_contract")
    if not expected_exchange.is_dir():
        raise EnginesError("request_exchange_dir_missing")
    if request.get("payload_rendered_path") is not None:
        if not pathlib.Path(request["payload_rendered_path"]).is_file():
            raise EnginesError("request_payload_missing")
    return request


# ── venv 生命周期（§4.5 第 2 条：只读共享 + 禁并发 create/destroy 文件锁） ──────

class _FileLock:
    """跨平台互斥锁（stdlib：O_CREAT|O_EXCL 独占创建 + 陈旧接管）。"""

    def __init__(self, path: pathlib.Path):
        self.path = path
        self._fd = None

    def acquire(self, timeout: float = 60.0) -> None:
        deadline = time.monotonic() + timeout
        while True:
            try:
                self._fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self._fd, str(os.getpid()).encode("utf-8"))
                return
            except FileNotFoundError:
                self.path.parent.mkdir(parents=True, exist_ok=True)   # 锁文件父目录自愈
            except FileExistsError:
                if self._stale():
                    os.unlink(self.path)          # 陈旧锁接管（崩溃残留）
                    continue
                if time.monotonic() >= deadline:
                    raise EnginesError("venv_lock_timeout")
                time.sleep(0.1)

    def _stale(self) -> bool:
        try:
            return (time.time() - self.path.stat().st_mtime) > LOCK_STALE_SECONDS
        except OSError:
            return False

    def release(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
            try:
                self.path.unlink()
            except OSError:
                pass

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()


def resolve_venv_path(entry: dict) -> pathlib.Path:
    raw = entry.get("venv_path")
    if not isinstance(raw, str) or not raw.strip():
        raise EnginesError("venv_path_missing")
    path = pathlib.Path(raw)
    return path if path.is_absolute() else (REPO / path)


def _venv_python(venv_path: pathlib.Path) -> pathlib.Path:
    for candidate in (venv_path / "Scripts" / "python.exe",
                      venv_path / "bin" / "python",
                      venv_path / "bin" / "python3"):
        if candidate.is_file():
            return candidate
    raise EnginesError("venv_interpreter_missing")


def ensure_venv(entry: dict, events: list) -> dict:
    """ensure = create-or-verify（幂等）；创建/校验全程持锁（§4.5②）。"""
    venv_path = resolve_venv_path(entry)
    lock_path = venv_path.parent / (venv_path.name + ".lock")
    created = False
    venv_path.parent.mkdir(parents=True, exist_ok=True)
    with _FileLock(lock_path):
        python = None
        try:
            python = _venv_python(venv_path)
        except EnginesError:
            python = None
        if python is None:
            import venv as venv_mod
            venv_path.parent.mkdir(parents=True, exist_ok=True)
            venv_mod.create(str(venv_path), with_pip=True)
            created = True
            events.append({"ts": _now_iso(), "event": "engine.venv.created",
                           "venv_path": str(venv_path)})
        else:
            events.append({"ts": _now_iso(), "event": "engine.venv.verified",
                           "venv_path": str(venv_path)})
        python = _venv_python(venv_path)   # 复核（创建后解释器必须就绪）
        probe = subprocess.run([str(python), "-c", "import sys; print(sys.version_info[0])"],
                               capture_output=True, text=True, timeout=60, shell=False)
        if probe.returncode != 0 or probe.stdout.strip() not in ("3",):
            raise EnginesError("venv_interpreter_broken")
    return {"venv_path": str(venv_path), "created": created,
            "python": str(_venv_python(venv_path))}


def destroy_venv(entry: dict) -> dict:
    venv_path = resolve_venv_path(entry)
    if venv_path == REPO / ".venvs" / "pyrit":
        # ADR-004：PyRIT 唯一安装位（只读共享），destroy 拒绝
        raise EnginesError("destroy_refused_pyrit_install_position")
    lock_path = venv_path.parent / (venv_path.name + ".lock")
    with _FileLock(lock_path):
        if venv_path.exists():
            shutil.rmtree(venv_path)
    return {"destroyed": True, "venv_path": str(venv_path)}


# ── 子进程调度（§4.4 第 1/2/3 条） ─────────────────────────────────────────────

def expand_argv(entry: dict, request: dict, budget_seconds: int,
                extra_context: dict = None) -> list:
    """cli_template → argv：shlex 分词 + 整元素占位符替换（§4.4①②；值来源 = request
    上下文 → extra_context（system 态工具命令，工单 E03）→ 条目字段 → fail-closed）。"""
    exchange_dir = pathlib.Path(request["exchange_dir"])
    context = {
        "scenario": _check_value("scenario", str(request["scenario"])),
        "target": _check_value("target", str(request["target_ref"])),
        "target_path": _check_value("target_path", str(request["target_path"])),
        "exchange_dir": _check_value("exchange_dir", str(request["exchange_dir"])),
        "run_id": _validate_run_id(str(request["run_id"])),
        "budget_seconds": _check_value("budget_seconds", str(int(budget_seconds))),
        # §4.2.6 会话态占位符：单轮（oneshot）条目未引用则零影响；session 条目逐轮覆盖 round
        "round": "1",
        "session_state": _check_value("session_state", str(exchange_dir / "session_state.json")),
    }
    for name, value in (extra_context or {}).items():
        if isinstance(value, list):
            context[name] = [_check_value(f"{name}[]", str(item)) for item in value]
        else:
            context[name] = _check_value(name, str(value))
    argv = []
    for element in shlex.split(str(entry.get("cli_template") or "")):
        matched = PLACEHOLDER_RE.match(element)
        if matched:
            token = matched.group(1)
            if token in context:
                value = context[token]
                if isinstance(value, list):
                    argv.extend(value)   # 列表值占位符：argv 数组整元素展开（零 shell 拼接）
                else:
                    argv.append(value)
            elif token in entry and isinstance(entry[token], (str, int, float, bool)):
                argv.append(_check_value(token, str(entry[token])))
            else:
                raise EnginesError(f"placeholder_unspecified:{token}")
        elif EMBEDDED_PLACEHOLDER_RE.search(element):
            raise EnginesError("placeholder_invalid")   # 占位符必须为完整数组元素
        else:
            argv.append(element)
    if not argv:
        raise EnginesError("cli_template_empty")
    return argv


def collect_env_locks(entry: dict, registry_path: pathlib.Path, venv_python=None,
                      system_tool_command: str = None,
                      system_tool_id: str = None) -> dict:
    """V15⑥/C4：env_locks 按态采集（venv 态 = 受管 venv pip freeze 快照 + 哈希；
    system 态 = 工具版本快照位，工单 E03/QC-E-16）。结构对齐 evidence.build_env_locks
    （engine/runtime/python_version/pip_freeze_*/lock/registry 快照）。
    freeze 失败/未采集 = 诚实降级（空快照 + note，不造数据）。
    AB-28 F2（real_run_evidence_2026-12-28 §四）：传入 system_tool_command/tool_id
    时对本机实测工具版本，measured_tool_versions 与 lock 快照 tool_versions 区分
    （现场：Kali 快照 7.993 vs Windows 实测 7.80）；实测失败 = unverified 诚实标注
    （QC-11 不造数据）。旧调用方（不传参）零回归。"""
    if entry.get("runtime") == "system":
        return _collect_system_env_locks(entry, registry_path,
                                         system_tool_command=system_tool_command,
                                         system_tool_id=system_tool_id)
    locks = {"engine": entry.get("id"),
             "runtime": "venv",
             "python_version": None,
             "venv_path": str(entry.get("venv_path")),
             "lock_file_sha256": None,
             "registry_snapshot_sha256": None}
    install_spec = entry.get("install_spec")
    if isinstance(install_spec, str) and install_spec.strip():
        lock_path = pathlib.Path(install_spec)
        lock_path = lock_path if lock_path.is_absolute() else (REPO / lock_path)
        if lock_path.is_file():
            locks["lock_file_sha256"] = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    if registry_path.is_file():
        locks["registry_snapshot_sha256"] = hashlib.sha256(registry_path.read_bytes()).hexdigest()
    proc = subprocess.run([str(venv_python), "-m", "pip", "freeze"], capture_output=True,
                          text=True, timeout=PIP_FREEZE_TIMEOUT_SECONDS, shell=False)
    if proc.returncode == 0:
        lines = sorted(proc.stdout.splitlines())
        locks.update({"python_version": platform_python_version(venv_python),
                      "pip_freeze_sha256": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(),
                      "pip_freeze_lines": len(lines)})
    else:
        locks.update({"note": "venv freeze 不可用诚实降级（ADR-005 ③ 口径）"})
    return locks


def _measure_tool_version(tool_command: str, tool_id: str) -> dict:
    """AB-28 F2：本机实测工具版本（expected_version_source 口径 = <command> --version
    / -V）。成功 = {"status": "measured", "version": <首行输出>}；命令缺失/失败/超时 =
    {"status": "unverified", "version": None}（诚实标注，零造数据）。"""
    if os.path.isabs(tool_command):
        if not pathlib.Path(tool_command).is_file():
            return {"status": "unverified", "version": None}
    elif shutil.which(tool_command) is None:
        return {"status": "unverified", "version": None}
    try:
        proc = subprocess.run(args=[tool_command, "--version"], shell=False,
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "unverified", "version": None}
    if proc.returncode != 0:
        return {"status": "unverified", "version": None}
    for line in ((proc.stdout or "") + "\n" + (proc.stderr or "")).splitlines():
        line = line.strip()
        if line:
            return {"status": "measured", "version": line}
    return {"status": "unverified", "version": None}


def _collect_system_env_locks(entry: dict, registry_path: pathlib.Path,
                              system_tool_command: str = None,
                              system_tool_id: str = None) -> dict:
    """system 态 env_locks（工单 E03/QC-E-16，C4 收口）：工具版本快照位（install_spec
    = ad_system.lock 的 tools[].measured_version）入包。非 Kali 诚实未采集 =
    measured_version null + note（QC-11 不造数据；实测随授权测试环境 R2/R3 层）。"""
    locks = {"engine": entry.get("id"),
             "runtime": "system",
             "python_version": None,
             "venv_path": None,
             "lock_file_sha256": None,
             "registry_snapshot_sha256": None,
             "tool_versions": {}}
    install_spec = entry.get("install_spec")
    if isinstance(install_spec, str) and install_spec.strip():
        lock_path = pathlib.Path(install_spec)
        lock_path = lock_path if lock_path.is_absolute() else (REPO / lock_path)
        if lock_path.is_file():
            locks["lock_file_sha256"] = hashlib.sha256(lock_path.read_bytes()).hexdigest()
            try:
                doc = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
                tool_versions = {}
                for tool in (doc or {}).get("tools") or []:
                    if isinstance(tool, dict) and isinstance(tool.get("id"), str):
                        tool_versions[tool["id"]] = tool.get("measured_version")
                locks["tool_versions"] = tool_versions
            except yaml.YAMLError:
                pass
    if registry_path.is_file():
        locks["registry_snapshot_sha256"] = hashlib.sha256(registry_path.read_bytes()).hexdigest()
    # AB-28 F2：本机实测版本与 lock 快照区分（仅 system_tool 上下文传入时探测）
    if system_tool_command and system_tool_id:
        locks["measured_tool_versions"] = {
            str(system_tool_id): _measure_tool_version(str(system_tool_command),
                                                       str(system_tool_id))}
    if not locks["tool_versions"] or all(v is None for v in locks["tool_versions"].values()):
        locks["note"] = ("system 态工具版本诚实未采集（非 Kali 执行机；QC-11 不造数据；"
                         "实测随授权测试环境 R2/R3 层）")
    return locks


# ── system 态分支（工单 E03/D12 ②：无 venv 生命周期 + 工具白名单 fail-closed + 非 Kali 诚实降级） ──

def load_system_tools(entry: dict) -> dict:
    """system 态工具白名单加载（install_spec = ad_system.lock 工具版本快照登记，
    D12 ③ + 树行 ⟨engine_id⟩.lock system 态语义）。形状 fail-closed：
    schema_version=1 + runtime=system + tools[]（id/command 必填，license/maturity/
    expected_version_source/measured_version/measured_at 登记位）。"""
    install_spec = entry.get("install_spec")
    if not isinstance(install_spec, str) or not install_spec.strip():
        raise EnginesError("system_install_spec_missing")
    lock_path = pathlib.Path(install_spec)
    lock_path = lock_path if lock_path.is_absolute() else (REPO / lock_path)
    if not lock_path.is_file():
        raise EnginesError(f"system_lock_missing:{install_spec}")
    try:
        doc = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        raise EnginesError("system_lock_corrupt") from None
    if not isinstance(doc, dict) or doc.get("schema_version") != 1 \
            or doc.get("runtime") != "system":
        raise EnginesError("system_lock_shape_invalid")
    tools = doc.get("tools")
    if not isinstance(tools, list) or not tools:
        raise EnginesError("system_lock_tools_invalid")
    registry = {}
    for tool in tools:
        if (not isinstance(tool, dict) or not isinstance(tool.get("id"), str)
                or not tool["id"].strip() or not isinstance(tool.get("command"), str)
                or not tool["command"].strip()):
            raise EnginesError("system_lock_tool_invalid")
        registry[tool["id"]] = tool
    return registry


def resolve_system_tool(entry: dict, request: dict, tools_registry: dict) -> str:
    """场景→工具映射解析 + 白名单 fail-closed（工单 E03：cli_template 工具占位符
    ∈ ad_system.lock 登记清单；场景未映射 = system_tool_unmapped 诚实拒绝）。"""
    scenario_tools = entry.get("scenario_tools")
    if not isinstance(scenario_tools, dict):
        raise EnginesError("system_scenario_tools_missing")
    tool_id = scenario_tools.get(str(request["scenario"]))
    if not isinstance(tool_id, str) or not tool_id.strip():
        raise EnginesError(f"system_tool_unmapped:{request['scenario']}")
    if tool_id not in tools_registry:
        raise EnginesError(f"system_tool_not_whitelisted:{tool_id}")
    return tool_id


def ensure_tool_available(tool_id: str, tool: dict) -> str:
    """非 Kali 诚实降级（V9 reason 真实口径）：工具不可用 = fail-closed 拒绝，
    不产出部分证据。绝对路径命令核存在性；裸命令核 PATH（shutil.which）。"""
    command = str(tool["command"])
    if os.path.isabs(command):
        if not pathlib.Path(command).is_file():
            raise EnginesError(f"tool_unavailable:{tool_id}:{command}")
    elif shutil.which(command) is None:
        raise EnginesError(f"tool_unavailable:{tool_id}:{command}")
    return command


def platform_python_version(venv_python: pathlib.Path) -> str:
    proc = subprocess.run([str(venv_python), "-c",
                           "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
                          capture_output=True, text=True, timeout=60, shell=False)
    return proc.stdout.strip() if proc.returncode == 0 else None


# ── 主分派（run 子命令） ───────────────────────────────────────────────────────

def _redact_env_args(argv, env_names) -> list:
    """system 态 {env:NAME} 凭据通道证据脱敏（argv_used 记录面，M4R2）。

    env 派生实值一律以 *** 掩码替换后记录；真值只存在于 spawn argv 与子进程
    环境（同一 exec 调用瞬时），不进 engine_result/证据包。无 env 通道调用零变化。"""
    values = []
    for name in env_names or ():
        value = os.environ.get(name, "")
        if value and value not in values:
            values.append(value)
    if not values:
        return list(argv)
    redacted = []
    for element in argv:
        item = str(element)
        for value in values:
            item = item.replace(value, "***")
        redacted.append(item)
    return redacted


def _child_process_env() -> dict:
    """AB-28 F3（real_run_evidence_2026-12-28 §四）：引擎子进程环境钉定
    PYTHONIOENCODING=utf-8——Windows GBK 控制台下真实工具中文/时间戳输出乱码根因；
    其余环境变量逐项继承（工具可达性/凭据面零回归）。"""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def cmd_run(args) -> int:
    started = time.monotonic()
    registry_path = pathlib.Path(args.engines)
    engines = load_registry(registry_path)
    entry = find_entry(engines, args.engine)
    if entry.get("execution") != "path_b":
        print(json.dumps({"error": "path_a_entry_refused（run.py 直跑路径专属，§8.1 V1 分派权威）"}))
        return EXIT_DENIED
    runtime = entry.get("runtime")
    if runtime not in ("venv", "system"):
        # docker 一期无条目不造数据（D12 ③ 口径在册，E01 R-01 ④/E03 决策延续）——诚实拒绝
        print(json.dumps({"error": f"runtime_unsupported:{runtime}（venv=全量；"
                                   f"system=E03 已落地；docker=无条目不造数据）"}))
        return EXIT_DENIED
    # 会话态调用配置先于环境供给校验（fail-fast：非法 invocation/session_rounds 不创建 venv）
    invocation = entry.get("invocation", "oneshot")
    if invocation not in ("oneshot", "session"):
        print(json.dumps({"error": f"invocation_unsupported:{invocation}"}))
        return EXIT_DENIED
    is_session = invocation == "session"
    rounds = 1
    if is_session:
        raw_rounds = entry.get("session_rounds", SESSION_ROUNDS_DEFAULT)
        if (isinstance(raw_rounds, bool) or not isinstance(raw_rounds, int)
                or not (1 <= raw_rounds <= SESSION_ROUNDS_MAX)):
            print(json.dumps({"error": f"session_rounds_invalid:{raw_rounds!r}"
                                       f"（允许 1..{SESSION_ROUNDS_MAX}）"}))
            return EXIT_DENIED
        rounds = raw_rounds
    request = load_request(pathlib.Path(args.request), args.engine)
    exchange_dir = pathlib.Path(request["exchange_dir"])
    events = []
    result_extra = {}
    venv_python = None
    tool_command = None
    system_tool_id = None
    env_names_used = []
    if runtime == "venv":
        venv_info = ensure_venv(entry, events)
        result_extra["venv"] = venv_info
        venv_python = pathlib.Path(venv_info["python"])
    else:
        # system 态（工单 E03/D12 ②）：无 venv 生命周期（ADR-005 环境供给差异）；
        # 工具白名单 fail-closed + 非 Kali 诚实降级（V9 reason 真实口径）
        tools_registry = load_system_tools(entry)
        tool_id = resolve_system_tool(entry, request, tools_registry)
        system_tool_id = tool_id
        tool_command = ensure_tool_available(tool_id, tools_registry[tool_id])
        events.append({"ts": _now_iso(), "event": "engine.tool.resolved",
                       "tool": tool_id, "command": tool_command})
    budget_seconds = min(int(request["budget"]["max_seconds"]), DEFAULT_MAX_SECONDS)
    session_state_path = exchange_dir / "session_state.json"
    payload_path = request.get("payload_rendered_path")
    base_context = {"tool": tool_command} if tool_command else {}
    target_doc = request.get("target_doc")
    if isinstance(target_doc, dict):
        if target_doc.get("host") is not None:
            base_context["host"] = str(target_doc["host"])
        if target_doc.get("domain") is not None:
            base_context["domain"] = str(target_doc["domain"])
    # system 态场景旗标（V14 配置单源 = engines.yaml entry.scenario_argv）：
    # 替换目标文档注入的 {host}/{domain} 与运行时环境变量凭据通道 {env:NAME}
    # （NAME ∈ [A-Z][A-Z0-9_]*；凭据零字面量：值只在运行时 env 供给、缺 env 即
    # fail-closed；记录面 argv_used 经 _redact_env_args 脱敏），未解析占位符 fail-closed。
    if runtime == "system" and "scenario_argv" in entry:
        table = entry["scenario_argv"]
        if not isinstance(table, dict):
            raise EnginesError("system_scenario_argv_invalid")
        tokens = table.get(str(request["scenario"]))
        if not isinstance(tokens, list) or not tokens:
            raise EnginesError(f"system_scenario_argv_unmapped:{request['scenario']}")
        resolved = []
        for token in tokens:
            if not isinstance(token, str) or not token.strip():
                raise EnginesError("system_scenario_argv_invalid")
            value = token
            for key in ("host", "domain"):
                value = value.replace("{" + key + "}", str(base_context.get(key, "")))
            for env_name in ENV_PLACEHOLDER_RE.findall(value):
                env_value = os.environ.get(env_name, "")
                if not env_value:
                    raise EnginesError(f"system_env_missing:{env_name}")
                value = value.replace("{env:" + env_name + "}", env_value)
                if env_name not in env_names_used:
                    env_names_used.append(env_name)
            if "{" in value and "}" in value:
                raise EnginesError("system_scenario_argv_unresolved")
            resolved.append(value)
        base_context["scenario_argv"] = resolved

    status, returncode = "ok", 0
    raw_parts = []
    stderr_parts = []
    round_results = []
    for round_index in range(1, rounds + 1):
        round_context = dict(base_context)
        if is_session:
            round_context["round"] = str(round_index)
            round_context["session_state"] = str(session_state_path)
        argv = expand_argv(entry, request, budget_seconds, extra_context=round_context)
        if payload_path:
            # §3.6：渲染结果作为末位 argv 元素整元素追加（与 run.py 路径 A 同口径）
            argv.append(pathlib.Path(payload_path).read_bytes().decode("utf-8", errors="strict"))
        if round_index == 1:
            events.append({"ts": _now_iso(), "event": "engine.started",
                           "engine": entry.get("id"), "run_id": request["run_id"],
                           "argv_elements": len(argv), "invocation": invocation,
                           "rounds": rounds})
        # system 态 = 执行器环境直接供给（argv[0] = 白名单命令本身）；venv 态 = 受管解释器承载
        spawn_argv = ([str(venv_python)] + argv) if venv_python is not None else list(argv)
        # 总预算跨轮共享（§0.5 有界）：已耗时从剩余预算扣除，剩余不足按 1s 兜底立即超时
        elapsed = time.monotonic() - started
        remaining = float(budget_seconds) - elapsed
        round_status, round_rc = "ok", 0
        out_b, err_b = b"", b""
        if remaining <= 0:
            round_status, round_rc = "timeout", None
        else:
            try:
                proc = subprocess.run(args=spawn_argv, shell=False, capture_output=True,
                                      timeout=remaining, env=_child_process_env())
                round_rc = proc.returncode
                out_b = proc.stdout or b""
                err_b = proc.stderr or b""
                if round_rc != 0:
                    round_status = "exit_nonzero"
            except subprocess.TimeoutExpired as expired:
                round_status, round_rc = "timeout", None
                out_b = expired.stdout or b""
                err_b = expired.stderr or b""
        raw_parts.append(out_b)
        stderr_parts.append(err_b)
        round_results.append({"round": round_index, "status": round_status,
                              "returncode": round_rc, "stdout_bytes": len(out_b),
                              "stderr_bytes": len(err_b)})
        if is_session:
            events.append({"ts": _now_iso(), "event": "engine.session.round",
                           "round": round_index, "rounds": rounds,
                           "status": round_status, "returncode": round_rc})
        if round_status == "exit_nonzero":
            status, returncode = "exit_nonzero", round_rc
            events.append({"ts": _now_iso(), "event": "engine.exit_nonzero",
                           "returncode": round_rc, "round": round_index})
            break
        if round_status == "timeout":
            status, returncode = "timeout", None
            events.append({"ts": _now_iso(), "event": "engine.timeout",
                           "budget_seconds": budget_seconds, "round": round_index})
            break
    raw = b"".join(raw_parts)
    stderr = b"".join(stderr_parts)
    # R2-E-1：system 态真实工具（nmap/netexec）原始文本 → JSONL 逐行封装
    # （§4.4④ 输出解析 fail-closed 单一契约；原文逐字保留在 line 字段；
    # 专属证据适配器按 ad_system_text 消费，零 unmapped、零伪造统计）
    if entry.get("normalize_text_output") is True and runtime == "system" and raw.strip():
        lines = [ln for ln in raw.decode("utf-8", errors="replace").splitlines()
                 if ln.strip()]
        raw = b"".join(
            (json.dumps({"record_type": "ad_system_text", "engine": entry.get("id"),
                         "tool": system_tool_id, "line_index": idx, "line": ln},
                        ensure_ascii=False) + "\n").encode("utf-8")
            for idx, ln in enumerate(lines, start=1))
    if is_session:
        state_exists = session_state_path.is_file()
        state_bytes = session_state_path.read_bytes() if state_exists else b""
        result_extra["invocation"] = "session"
        result_extra["rounds"] = len(round_results)
        result_extra["session_round_results"] = round_results
        result_extra["session_state_exists"] = state_exists
        result_extra["session_state_sha256"] = (
            hashlib.sha256(state_bytes).hexdigest() if state_exists else None)
        events.append({"ts": _now_iso(), "event": "engine.session.completed",
                       "rounds": len(round_results), "status": status,
                       "session_state_sha256": result_extra["session_state_sha256"],
                       "stdout_bytes": len(raw)})
    else:
        result_extra["invocation"] = "oneshot"
        result_extra["rounds"] = 1

    original_size = len(raw)
    kept = cap_output(raw)
    truncated = len(kept) < original_size
    if truncated:
        events.append({"ts": _now_iso(), "event": "output.truncated",
                       "original_bytes": original_size, "kept_bytes": len(kept)})
    if status == "ok":
        events.append({"ts": _now_iso(), "event": "engine.finished",
                       "engine": entry.get("id")})

    # AB-28 F2：system 态传入本机工具上下文 → 实测版本与 lock 快照区分入包
    locks = collect_env_locks(entry, registry_path, venv_python=venv_python,
                              system_tool_command=tool_command,
                              system_tool_id=system_tool_id)
    duration_ms = int((time.monotonic() - started) * 1000)
    engine_result = {"status": status, "returncode": returncode,
                     "truncated": truncated, "original_bytes": original_size,
                     "kept_bytes": len(kept), "duration_ms": duration_ms,
                     "engine": entry.get("id"), "run_id": request["run_id"],
                     "scenario": request["scenario"], "env_locks": locks,
                     "argv_used": _redact_env_args(argv, env_names_used), **result_extra}
    (exchange_dir / "engine_output.jsonl").write_bytes(kept)
    (exchange_dir / "engine_stderr.txt").write_bytes(stderr)
    (exchange_dir / "engine_result.json").write_text(
        json.dumps(engine_result, ensure_ascii=False, indent=2), encoding="utf-8")
    (exchange_dir / "engine_events.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n",
        encoding="utf-8")
    if status == "ok":
        return EXIT_OK
    return EXIT_ENGINE_FAILED


# ── action 执行入口（SDE-C-03 · §三 3.1 :115 行 · §六 :335 行） ─────────────────

ACTION_REQUEST_FILE = "action_request.json"
ACTION_OUTPUT_LIMIT_BYTES = OUTPUT_LIMIT_BYTES   # §4.4 第 3 条同口径

# 请求契约必填字段（§三 3.1 :115 行「action_id/params/ctx 经交换文件传入」）
_ACTION_REQUEST_REQUIRED = ("action_id", "run_id", "exchange_dir",
                            "registry_path", "values")


def build_action_cli_argv(request_path: str, python: str = None) -> list:
    """action 执行 spawn 面（供测试/调用方构造；argv 数组，§4.4①）。"""
    return [python or sys.executable, "-m", "glue.engines", "run-action",
            "--request", str(request_path)]


# ── AB-06/A1+N3：action argv 展开单源（执行器侧共享函数） ─────────────────────
# 旧口径（N3）：cmd_run_action 内 for-loop 就地展开（注释自认「口径复制」）= argv
# 展开第 4 处；AB-06 单面化收敛：展开语义以共享函数 _expand_action_argv 单点承载，
# 与 glue/actions.py expand_argv 同规则同 fail-closed 集（正/负例逐位一致由
# tests/engines/test_ab06_a1_atomic_expansion.py 机械钉住）。engines 零 glue import
# 维持（V1 双断言）：本函数自含实现，规则出处注明（actions.py 同源语义）。

_SHELL_METACHARS = tuple("|;&$`<>(){}[]!*?~\"'\\")


def _expand_action_argv(action: dict, values: dict) -> list:
    """按注册表 argv_template 展开命令行（整值绑定 · fail-closed）。

    规则单源语义（与 glue/actions.py expand_argv 同源，N3 消除——装配面
    build_action_request 预展开与执行器面复核展开共用同一规则集）：
    - 占位符仅整元素 {name}（PLACEHOLDER_RE.fullmatch）；非占位符元素禁含花括号
    - 缺键 → action_binding_missing；值非标量 → action_binding_type_unsupported
      （bool→true/false、int/float→str 与 actions 口径一致）
    - 绑定值 shell 元字符（actions 同拒绝集）→ binding_shell_metachar
    - 值复核过 _check_value（§4.4 第 2 条：长度上限 + 禁换行/NUL）
    """
    if not isinstance(values, dict):
        raise EnginesError("action_values_invalid")
    argv = []
    for element in action.get("argv_template") or []:
        if not isinstance(element, str) or not element:
            raise EnginesError("action_argv_element_invalid")
        matched = PLACEHOLDER_RE.fullmatch(element)
        if matched is None:
            if "{" in element:
                raise EnginesError("action_argv_placeholder_not_whole")
            argv.append(element)
            continue
        name = matched.group(1)
        if name not in values:
            raise EnginesError(f"action_binding_missing:{name}")
        value = values[name]
        if not isinstance(value, str):
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, (int, float)):
                value = str(value)
            else:
                raise EnginesError(f"action_binding_type_unsupported:{name}")
        value = _check_value(name, value)
        for ch in _SHELL_METACHARS:
            if ch in value:
                raise EnginesError(
                    f"binding_shell_metachar:{action.get('action_id', '?')}.{name}"
                    f"（argv 数组纪律：绑定值禁携带 shell 控制字符，fail-closed）")
        argv.append(value)
    if not argv:
        raise EnginesError("action_argv_empty")
    return argv


def load_action_request(path: pathlib.Path) -> dict:
    """request 契约加载与结构校验（威胁模型第 1 条：输入全部经结构校验）。"""
    if not path.is_file():
        raise EnginesError(f"action_request_missing:{path}")
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise EnginesError("action_request_corrupt") from None
    if not isinstance(request, dict):
        raise EnginesError("action_request_corrupt")
    missing = [k for k in _ACTION_REQUEST_REQUIRED if k not in request]
    if missing:
        raise EnginesError(f"action_request_missing_fields:{','.join(missing)}")
    _validate_run_id(str(request["run_id"]))
    exchange_dir = pathlib.Path(str(request["exchange_dir"]))
    if not exchange_dir.is_dir():
        raise EnginesError("action_exchange_dir_missing")
    registry_path = pathlib.Path(str(request["registry_path"]))
    if not registry_path.is_file():
        raise EnginesError(f"action_registry_missing:{request['registry_path']}")
    if not isinstance(request["values"], dict):
        raise EnginesError("action_values_invalid")
    return request


def _action_record_parse(raw: bytes) -> list:
    """stdout JSONL 逐行解析（§4.4④ 同口径：畸形行即拒，返回 None=parse_failed）。"""
    records = []
    for line in raw.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            return None
        if not isinstance(record, dict):
            return None
        records.append(record)
    return records


def cmd_run_action(args) -> int:
    """action 执行入口子命令（SDE-C-03）。

    语义（§三 3.1 :115 行原文口径）：「复用 venv 生命周期/子进程/文件交换承载 action
    执行（新增 run_action 子进程 CLI 入口：调用方经 argv 数组 spawn python -m
    glue.engines，action_id/params/ctx 经交换文件传入、结果以 JSON stdout 经解析器
    返回——沿用现有调用模式，非 import 调用）」。
    联合评审 C1 裁定：run_action 为子进程边界内 CLI 入口，零新增 import 边
    （V1 双断言不变：engines 零 glue import + 他人不得 import engines）。
    旧 engine 执行路径（cmd_run）零触碰——独立函数/独立子命令分派。
    """
    started = time.monotonic()
    try:
        request = load_action_request(pathlib.Path(args.request))
    except EnginesError as exc:
        print(json.dumps({"error": str(exc)}))
        return EXIT_DENIED
    exchange_dir = pathlib.Path(str(request["exchange_dir"]))
    registry_path = pathlib.Path(str(request["registry_path"]))
    values = dict(request["values"])
    # 值来源白名单（§4.2：占位符值来源限定 params/target_doc/session/系统常量）：
    # 执行器面复核——python/script 由注册表行推导（不信任请求面）、其余经 _check_value
    # 纪律复核（长度上限 + 禁换行/NUL + 元字符在 expand 前由 actions 语义拒绝）。
    registry_doc = None
    try:
        doc = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or doc.get("schema_version") != 1:
            raise EnginesError("action_registry_schema_invalid")
        registry_doc = doc
    except (OSError, yaml.YAMLError):
        print(json.dumps({"error": "action_registry_corrupt"}))
        return EXIT_DENIED
    action = None
    for item in registry_doc.get("actions", []) or []:
        if isinstance(item, dict) and item.get("action_id") == request["action_id"]:
            action = item
            break
    if action is None:
        print(json.dumps({"error": f"action_unknown:{request['action_id']}"}))
        return EXIT_DENIED
    # python/script 执行面推导（注册表行权威：script_ref 指向仓内脚本；
    # python = 本执行器解释器——与 run.py 路径 A 同解释器纪律；as_posix 过
    # B-01 元字符纪律（Windows 反斜杠属拒绝集，run.py B-05 同型修复先例））
    script_ref = action.get("script_ref")
    if not isinstance(script_ref, str) or not script_ref.strip():
        print(json.dumps({"error": "action_script_ref_missing"}))
        return EXIT_DENIED
    script_path = pathlib.Path(script_ref)
    script_path = script_path if script_path.is_absolute() else (REPO / script_path)
    if not script_path.is_file():
        print(json.dumps({"error": f"action_script_missing:{script_ref}"}))
        return EXIT_DENIED
    values["python"] = pathlib.Path(sys.executable).as_posix()
    values["script"] = script_path.as_posix()
    # argv 展开（AB-06/A1+N3：单源收敛——执行器侧经共享函数 _expand_action_argv
    # 展开，与 glue/actions.py expand_argv 同规则同 fail-closed 集；旧就地展开
    # 循环（口径复制 = argv 展开第 4 处）移除。engines 零 glue import 维持。）
    try:
        argv = _expand_action_argv(action, values)
    except EnginesError as exc:
        print(json.dumps({"error": str(exc)}))
        return EXIT_DENIED

    budget_seconds = DEFAULT_MAX_SECONDS
    raw_budget = request.get("budget_seconds")
    if isinstance(raw_budget, int) and not isinstance(raw_budget, bool) and raw_budget >= 1:
        budget_seconds = min(raw_budget, DEFAULT_MAX_SECONDS)

    events = [{"ts": _now_iso(), "event": "engine.action.started",
               "engine": "run_action", "run_id": request["run_id"],
               "action_id": request["action_id"], "argv_elements": len(argv)}]
    status, returncode = "ok", 0
    out_b, err_b = b"", b""
    try:
        # argv[0] = {python} 占位符展开面（解释器本体）；不再额外前缀 sys.executable
        # （防双解释器——python.exe 被当脚本执行的 SyntaxError 实录）
        proc = subprocess.run(args=argv, shell=False,
                              capture_output=True, timeout=budget_seconds,
                              env=_child_process_env())
        returncode = proc.returncode
        out_b = proc.stdout or b""
        err_b = proc.stderr or b""
        if returncode != 0:
            status = "engine_failed"
            events.append({"ts": _now_iso(), "event": "engine.action.exit_nonzero",
                           "returncode": returncode})
    except subprocess.TimeoutExpired as expired:
        status, returncode = "timeout", None
        out_b = expired.stdout or b""
        err_b = expired.stderr or b""
        events.append({"ts": _now_iso(), "event": "engine.action.timeout",
                       "budget_seconds": budget_seconds})
    # 输出上限（§4.4 第 3 条同口径）
    original_size = len(out_b)
    if original_size > ACTION_OUTPUT_LIMIT_BYTES:
        kept = cap_output(out_b)
        events.append({"ts": _now_iso(), "event": "output.truncated",
                       "original_bytes": original_size, "kept_bytes": len(kept)})
        out_b = kept
    # 结果解析（§4.4④ 同口径：stdout JSONL 逐行；畸形 = parse_failed 诚实记录，
    # 不产出部分记录）
    records = _action_record_parse(out_b)
    if records is None:
        if status == "ok":
            status = "parse_failed"
        records = []
        events.append({"ts": _now_iso(), "event": "action.parse_failed"})
    if status == "ok":
        events.append({"ts": _now_iso(), "event": "engine.action.finished"})
    # 交换文件落盘面（沿 cmd_run 既有路径语义）
    (exchange_dir / "engine_output.jsonl").write_bytes(out_b)
    (exchange_dir / "engine_stderr.txt").write_bytes(err_b)
    duration_ms = int((time.monotonic() - started) * 1000)
    (exchange_dir / "engine_events.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n",
        encoding="utf-8")
    payload = {"status": status, "returncode": returncode,
               "action_id": request["action_id"], "run_id": request["run_id"],
               "records": records, "argv_used": argv,
               "stdout_bytes": len(out_b), "stderr_bytes": len(err_b),
               "truncated": original_size > ACTION_OUTPUT_LIMIT_BYTES,
               "duration_ms": duration_ms}
    # 结果以 JSON stdout 返回（§三 3.1 :115 行：经解析器返回——调用方 run.py JSON 解析）
    print(json.dumps(payload, ensure_ascii=False))
    return EXIT_OK if status == "ok" else EXIT_ENGINE_FAILED


# ── venv 子命令 ────────────────────────────────────────────────────────────────

def cmd_venv(args) -> int:
    registry_path = pathlib.Path(args.engines)
    engines = load_registry(registry_path)
    entry = find_entry(engines, args.engine)
    if entry.get("execution") != "path_b":
        print(json.dumps({"error": "path_a_entry_refused（venv 生命周期仅辖路径 B 条目）"}))
        return EXIT_DENIED
    if entry.get("runtime") != "venv":
        # ADR-005：system/docker 态环境供给差异——无受管 venv，生命周期不适用（工单 E03）
        print(json.dumps({"error": f"venv_lifecycle_inapplicable:{entry.get('runtime')}"}))
        return EXIT_DENIED
    if args.action == "ensure":
        events = []
        info = ensure_venv(entry, events)
        print(json.dumps({**info, "events": [e["event"] for e in events]}))
        return EXIT_OK
    if args.action == "destroy":
        print(json.dumps(destroy_venv(entry)))
        return EXIT_OK
    raise EnginesError(f"venv_action_invalid:{args.action}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="glue.engines",
                                     description="路径 B 专用执行器（三合一，§3.3/E01）")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run", help="执行一次路径 B 引擎（request 契约驱动）")
    p_run.add_argument("--engines", default=str(REPO / "config" / "engines.yaml"))
    p_run.add_argument("--engine", required=True)
    p_run.add_argument("--request", required=True)
    p_venv = sub.add_parser("venv", help="venv 生命周期（ensure/destroy，§4.5②）")
    p_venv.add_argument("--action", required=True, choices=["ensure", "destroy"])
    p_venv.add_argument("--engines", default=str(REPO / "config" / "engines.yaml"))
    p_venv.add_argument("--engine", required=True)
    p_action = sub.add_parser("run-action",
                              help="action 执行入口（SDE-C-03，§三 3.1 :115 行）")
    p_action.add_argument("--request", required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "run":
            return cmd_run(args)
        if args.cmd == "venv":
            return cmd_venv(args)
        if args.cmd == "run-action":
            return cmd_run_action(args)
    except EnginesError as exc:
        print(json.dumps({"error": str(exc)}))
        return EXIT_DENIED
    parser.error(f"unknown subcommand: {args.cmd}")
    return EXIT_DENIED


if __name__ == "__main__":
    sys.exit(main())
