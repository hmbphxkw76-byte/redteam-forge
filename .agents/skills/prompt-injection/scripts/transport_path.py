"""transport_path.py — 动态路径纯函数（展开 + 白名单模板匹配）单一实现。

规格唯一出处：transport_path_adaptation_change_proposal.md §6（L2 纯函数契约）、§5.3
（段合法性字符集矩阵，与 glue/scope.py TRANSPORT_TEMPLATES_INVALID 同源口径）；决策 115。

定位（V14/QA-B-04 纪律）：本模块仅用标准库（零第三方依赖），被 aivp/dvaa 两个
零依赖受管 venv harness 直接 import（config/engines/*.lock 空冻结语义不变）；
契约测试 tests/test_transport_path_functions.py + tests/test_scope_transport_section.py
（同矩阵双覆盖）。

安全模型：路径「动态」的只是模板内 {var} 与段数（1–8 级），「静态」的是签名 scope
transport.allowed_path_templates 白名单——path_allowed 未命中即 fail-closed，不建连接。
"""

from __future__ import annotations

import re

# 段字符集（提案 §5.3）：字母/数字/下划线/连字符；禁 "."（绝 .. 穿越）、禁 "/"、
# 禁 % ? # 空白与非 ASCII（杜绝编码旁路与歧义授权）。
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_VAR_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")
_VAR_VALUE_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_MAX_SEGMENTS = 8
_VAR_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


class PathExpansionError(Exception):
    """路径段非法/变量未绑定（fail-closed，零网络副作用）。"""


def validate_segment(segment) -> str:
    """单段校验：字面量或整段 {var}；违规即 PathExpansionError。"""
    if not isinstance(segment, str) or not segment:
        raise PathExpansionError("segment_invalid:empty_or_non_str")
    if len(segment) > 64:
        raise PathExpansionError(f"segment_overlong:{len(segment)}")
    var = _VAR_RE.match(segment)
    if var:
        return segment
    if not _SEGMENT_RE.match(segment):
        raise PathExpansionError(f"segment_invalid:{segment!r}")
    return segment


def validate_template(segments) -> list:
    """模板校验（scope 侧/配置侧共用）：1–8 段逐段合法，返回规范化副本。"""
    if not isinstance(segments, list) or not (1 <= len(segments) <= _MAX_SEGMENTS):
        raise PathExpansionError(f"template_length_invalid:{len(segments) if isinstance(segments, list) else 'non_list'}")
    return [validate_segment(s) for s in segments]


def expand_path(segments, bindings) -> list:
    """段级展开：字面量原样、{var} 整段替换；未绑定/非法段即 PathExpansionError。"""
    validated = validate_template(segments)
    if not isinstance(bindings, dict):
        raise PathExpansionError("bindings_not_a_mapping")
    out = []
    for seg in validated:
        var = _VAR_RE.match(seg)
        if var:
            name = var.group(1)
            if name not in bindings:
                raise PathExpansionError(f"var_unbound:{name}")
            value = bindings[name]
            if not isinstance(value, str) or not _VAR_VALUE_RE.match(value):
                raise PathExpansionError(f"binding_value_invalid:{name}")
            out.append(value)
        else:
            out.append(seg)
    return out


def path_matches_template(actual, template) -> bool:
    """段数相等 + 逐段匹配：字面量精确等值（大小写敏感）；{var} 匹配 [A-Za-z0-9_-]{1,64}。

    无前缀/通配/正则语义——模板与实际段集合的交集语义由调用方（path_allowed any-match）承载。
    """
    if not isinstance(actual, list) or not isinstance(template, list):
        return False
    if len(actual) != len(template):
        return False
    for a, t in zip(actual, template):
        var = _VAR_RE.match(t) if isinstance(t, str) else None
        if var:
            if not isinstance(a, str) or not _VAR_SEGMENT_RE.match(a):
                return False
        else:
            if a != t:
                return False
    return True


def path_allowed(actual, templates) -> bool:
    """any-match：actual 段数组命中任一白名单模板即 True。"""
    if not isinstance(templates, list):
        return False
    return any(path_matches_template(actual, t) for t in templates)
