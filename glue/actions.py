"""glue/actions.py — action_registry.yaml 加载/检索/argv 展开执行底座（SDE-B-01）。

规格出处（只引用不复述）：设计 §四 4.2 action_registry.yaml（:169-195——动作只能经
argv_template 声明调用；占位符整元素整值绑定；不允许自由 shell 字符串；占位符值来源
限定 params/target_doc/session/系统常量）｜§三 3.1 actions 行（action 加载/检索）｜
item_list §二 SDE-B-01 行（glue/actions.py 骨架 → loader 实装；V1 边已登记）。
V1 边纪律（SDE-A-05 精确边集）：本模块零 glue import（registry 文档经参数传入或
本模块直接读 config YAML——与 skillspec 同为 stdlib+yaml 静态消费，无反向边、无环）。
"""
from __future__ import annotations

import pathlib
import re
import sys
from typing import Any, Optional

import yaml

_SCHEMA_VERSION = 1

# 值来源键白名单（§4.2：占位符值来源限定 params/target_doc/session/系统常量）——
# 本底座按 flat dict 供给，调用方（engagement/run 增量）负责按来源分层组装。
_PLACEHOLDER_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")

# shell 元字符拒绝集：argv 数组纪律下元素不应携带 shell 控制字符（防拼接逃逸；
# 威胁模型 chapters/04 §4.4：子进程仅 argv 数组，值含元字符一律 fail-closed）。
_SHELL_METACHARS = tuple("|;&$`<>(){}[]!*?~\"'\\")


class ActionError(Exception):
    """fail-closed 错误（加载/检索/展开非法即抛，detail 可定位）。"""


def _validate_doc(doc: Any) -> None:
    """复用 skillspec 校验（importlib 文件加载，零静态 glue import——V1 精确边集
    纪律：actions→∅ 不新增边；skillspec 语义单一出处，不在本模块复制）。"""
    import importlib.util

    mod_path = pathlib.Path(__file__).resolve().parent / "skillspec.py"
    spec = importlib.util.spec_from_file_location("_actions_skillspec_bridge",
                                                  mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    errors = mod.validate_action_registry(doc)
    if errors:
        raise ActionError("registry_invalid:" + ";".join(
            f"{e['code']}:{e['detail']}" for e in errors))


def load_registry(path) -> dict:
    """加载并 fail-closed 校验 action_registry.yaml（非法即 ActionError）。"""
    path = pathlib.Path(path)
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ActionError(f"registry_unreadable:{exc}") from None
    _validate_doc(doc)
    return doc


def get_action(registry_doc: dict, action_id: str) -> dict:
    """action_id 检索（未知即 fail-closed）。两参形态：get_action(doc, id)。"""
    if not isinstance(registry_doc, dict):
        raise ActionError("registry_not_loaded")
    for action in registry_doc.get("actions", []) or []:
        if isinstance(action, dict) and action.get("action_id") == action_id:
            return action
    raise ActionError(f"action_unknown:{action_id}")


def _reject_shell_metachars(action_id: str, key: str, value: str) -> None:
    if any(ch in value for ch in _SHELL_METACHARS):
        raise ActionError(
            f"binding_shell_metachar:{action_id}.{key}（argv 数组纪律："
            f"绑定值禁携带 shell 控制字符——防拼接逃逸，fail-closed）")


def expand_argv(action_id: str, values: dict, registry_doc: dict) -> list:
    """按 argv_template 展开命令行（整值绑定 · 未知占位符/元字符值 fail-closed）。

    三参形态：expand_argv(action_id, values, registry_doc)。占位符 {name} 以 values
    中同名键整值替换；缺键/模板非占位符花括号片段即 ActionError。
    """
    action = get_action(registry_doc, action_id)
    template = action.get("argv_template")
    if not isinstance(template, list) or not template:
        raise ActionError(f"argv_template_missing:{action_id}")
    argv = []
    for element in template:
        if not isinstance(element, str) or not element:
            raise ActionError(f"argv_element_invalid:{action_id}")
        m = _PLACEHOLDER_RE.fullmatch(element)
        if m is None:
            if "{" in element:
                raise ActionError(
                    f"argv_placeholder_not_whole:{action_id}.{element}")
            _reject_shell_metachars(action_id, "literal", element)
            argv.append(element)
            continue
        name = m.group(1)
        if name not in values:
            raise ActionError(f"binding_missing:{action_id}.{name}")
        value = values[name]
        if not isinstance(value, str):
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, int):
                value = str(value)
            elif isinstance(value, float):
                value = repr(value)
            else:
                raise ActionError(f"binding_type_unsupported:{action_id}.{name}")
        _reject_shell_metachars(action_id, name, value)
        argv.append(value)
    return argv


def run_action(action_id: str, values: dict, registry_doc: dict) -> list:
    """动作执行入口：当前阶段仅返回展开 argv（engines.py 子进程 invoke 归 B-04 接线）。"""
    return expand_argv(action_id, values, registry_doc)


# ── 动作执行入口扩展（SDE-C-03 · 设计 §三 3.1 :115 行 · §六 :335 行） ───────────

_RUN_ID_RE = re.compile(r"^\d{8}T\d{6}Z-[0-9a-z]{6}$")   # R6 白名单（engines 同口径）


class ActionRequestError(ActionError):
    """action 执行请求契约装配 fail-closed（run_id/交换目录/绑定非法）。"""


def build_action_request(action_id: str, values: dict, registry_doc: dict, *,
                         run_id: str, exchange_dir,
                         registry_path=None) -> dict:
    """装配 run-action 请求契约（经交换文件传入执行器，§三 3.1 :115 行原文口径）。

    职责边界：绑定校验经 expand_argv 预展开 fail-closed（单一出处，B-01 底座；
    展开结果不进请求——执行器按 registry_path 自行加载注册表行后重新展开，
    python/script 执行面由执行器推导，防请求面伪造执行器路径）；本函数只做
    请求契约装配 + R6 run_id 白名单。registry_doc 经参数传入（V1 actions→∅
    增量维持，零静态 glue import）；registry_path = 执行器加载位（缺省 =
    仓内注册表单点）。
    """
    if not isinstance(run_id, str) or not _RUN_ID_RE.match(run_id):
        raise ActionRequestError(f"run_id_invalid:{run_id}（R6 白名单，防路径穿越）")
    exchange_dir = pathlib.Path(exchange_dir)
    # 预展开（fail fast：绑定缺失/元字符在装配面即拒，不等执行器）
    expand_argv(action_id, dict(values or {}), registry_doc)
    path = (pathlib.Path(registry_path) if registry_path is not None
            else pathlib.Path(__file__).resolve().parents[1] / "config"
            / "actions" / "action_registry.yaml")
    return {"action_id": action_id, "run_id": run_id,
            "exchange_dir": exchange_dir.as_posix(),
            "registry_path": path.as_posix(),
            "values": {k: (v.as_posix() if isinstance(v, pathlib.Path) else v)
                       for k, v in dict(values or {}).items()}}


def action_dispatch_argv(exchange_dir, python_executable: str = None) -> list:
    """构造执行器 spawn 面（argv 数组，§4.4①；C1 裁定：run_action 为子进程边界
    内 CLI 入口——python -m glue.engines run-action，零 import 边）。
    registry doc 不入 spawn 面（执行器按请求内 registry_path 自行加载）。"""
    python_executable = python_executable or sys.executable
    python_executable = pathlib.Path(python_executable).as_posix()
    _reject_shell_metachars("dispatch", "python", python_executable)
    exchange_dir = pathlib.Path(exchange_dir)
    _reject_shell_metachars("dispatch", "exchange_dir", exchange_dir.as_posix())
    request_path = exchange_dir / "action_request.json"
    return [python_executable, "-m", "glue.engines", "run-action",
            "--request", request_path.as_posix()]
