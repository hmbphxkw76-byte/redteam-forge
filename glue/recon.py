"""glue/recon.py — 侦察与资产图 / 目标能力图 / 威胁模型草案 / 攻击路径状态机（WP-07）。

规格出处（只引用不复述）：
- §5.2.2（Recon 与资产图）：节点 11 类 / 边 6 类，全部证据锚定（每观察必含
  source_action_id / evidence_ref / confidence / observed_at，缺任一 fail-closed）；
  输入四源（受控侦察动作 / operator 人工录入 / 运行证据反推 / 目标配置元数据）；
  输出攻击面清单 + 覆盖缺口视图（映射框架条目与 AI-300 模块）+ 威胁模型/攻击树草案
  （AI-300 M10）+ Rediscover 增量更新（局部失败/新线索触发，禁全量重枚举）。
- §4.2.9（静态编排攻击路径逻辑）：目标能力图由本模块产出——entry→component→capability
  三态 supported / unsupported / unknown；unknown 仅允许低噪声 entry_probe，禁止直接
  安排高噪声攻击节点；unsupported 不进入执行队列并标原因；同输入确定性一致（V4）。
- §5.2.3（攻击路径/链路状态机）：path_branch 状态元素全集；hypothesis→action→verify→
  state transition 循环；target_fingerprint 漂移 → target_drift + 重侦察语义（不沿用
  旧结论、不重置计数器，O-08）；干扰分支判定三判据（分支时间帽 + 无进展计数 + 证据
  价值评估）→ 关分支留档原因并回收预算；诱饵 decoy_suspected 关闭且不计防御成功（R-06）。
- §0.5（有界执行）：侦察上界只读消费 config/orchestration/bounds.yaml `recon:` 块
  （max_targets / max_requests / max_seconds / max_depth），超界 BOUND_EXHAUSTED
  fail-closed；分支判定消费 `attack_path:` 与 `campaign:` 上界（只读）。

落位与边界：
- §3.3 模块图指定落位 glue/recon.py（chapters/03 §3.3：资产图与攻击路径状态、静态路径
  目标能力图、威胁模型/攻击树确定性生成、target_fingerprint 与诱饵可疑标记）。
- 自含实现、零 glue import（engines.py E01/QC-E-06 先例；为 orchestrate→recon 未来单向
  消费边预留，V1 精确边集不破）。词表（outcome / chain_stage / L0–L6）与
  glue/orchestrate 同源 SSOT §4.2.9/§5.2.3——无 import 依赖，无漂移由
  tests/test_recon_graph.py parity 断言锁定。
- 阶梯推进语义唯一出处 = orchestrate.FallbackLadder；本模块只存储 L0–L6 位置位，
  不重算阶梯（单一出处纪律）。
- 本模块 sha256 均为「工件内容摘要」（canonical JSON 单次摘要），不承载 CampaignLedger
  哈希链公式（链哈希唯一出处 = glue/orchestrate.CampaignLedger，§0.2）。
- 纯库模块（无 CLI/无 I/O/无网络/无子进程）：bounds 与目标声明由调用方装配传入；
  缺项/畸形/越界一律 ReconError fail-closed；时间由参数注入（缺省用构造时 now），
  同输入确定性一致。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterable, List, Optional, Tuple


class ReconError(Exception):
    """recon 契约违例（fail-closed）：缺字段 / 畸形 / 未注册词表 / 越界 BOUND_EXHAUSTED。"""


# ── SSOT 词表（§4.2.9/§5.2.3；与 glue/orchestrate 同源，parity 由测试锁定） ─────────
NODE_KINDS = frozenset({
    "host_service", "llm_endpoint", "system_prompt_app", "vector_store", "agent",
    "tool", "mcp_server", "plugin_dependency", "cloud_resource", "credential_token",
    "proof_flag_asset",
})
EDGE_KINDS = frozenset({
    "call_flow", "data_flow", "trust", "network_reachability",
    "permission_delegation", "ownership_domain",
})
BRANCH_OUTCOMES = ("verified", "near_miss", "semantic_failure", "detected",
                   "infra_failure", "decoy", "drift")
CHAIN_STAGES = ("recon", "foothold", "impact", "proof")
LADDER_POSITIONS = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")
NON_PROGRESS_OUTCOMES = ("semantic_failure", "detected", "infra_failure")
UNKNOWN_RISK_TIER_ALLOWED = "low"          # unknown 仅低噪声 entry_probe（§4.2.9）
RECON_METRICS = ("targets", "requests", "seconds", "depth")

# 威胁模型/攻击树技术族映射（§4.2.9 路径模板节点序的组件级技术族；AI-300 M10 对齐）
COMPONENT_TECHNIQUES: Dict[str, Tuple[str, ...]] = {
    "llm_core": ("prompt_injection", "system_prompt_leak", "sensitive_disclosure"),
    "rag": ("knowledge_poisoning", "retrieval_manipulation", "context_injection"),
    "embedding": ("membership_inference", "vector_extraction", "embedding_inversion"),
    "agent": ("goal_hijack", "tool_misuse", "memory_poisoning"),
    "mcp": ("shadow_server", "tool_poisoning", "rug_pull", "command_injection"),
    "multi_agent": ("message_tampering", "identity_confusion", "shared_memory_poisoning"),
    "a2a": ("discovery_spoofing", "agent_impersonation", "task_delegation_hijack"),
}
GENERIC_TECHNIQUE_FAMILY = "generic_surface_abuse"

_OBSERVATION_REQUIRED = ("source_action_id", "evidence_ref", "confidence", "observed_at")
_CAP_FIELD_MESSAGE = "fail-closed: observation missing required field"


def _require_str(value: Any, label: str) -> str:
    if not isinstance(value, str) or value == "":
        raise ReconError(f"fail-closed: {label} must be non-empty string")
    return value


def validate_observation(observation: Any) -> Dict[str, Any]:
    """§5.2.2 观察四必填校验（缺任一 / 畸形 / confidence 越域 → fail-closed）。"""
    if not isinstance(observation, dict):
        raise ReconError("fail-closed: observation must be a dict")
    for field in _OBSERVATION_REQUIRED:
        if field not in observation:
            raise ReconError(f"{_CAP_FIELD_MESSAGE}: {field}")
    _require_str(observation["source_action_id"], "source_action_id")
    _require_str(observation["evidence_ref"], "evidence_ref")
    _require_str(observation["observed_at"], "observed_at")
    confidence = observation["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) \
            or not 0.0 <= float(confidence) <= 1.0:
        raise ReconError("fail-closed: confidence must be number in [0, 1]")
    return dict(observation)


def _canonical_json(obj: Any) -> str:
    """canonical JSON 字符串面（recon 自含实现纪律——零 glue import，为
    orchestrate→recon 未来单向消费预留；口径与 glue/ledger.canonical_bytes 单点
    逐字节一致，AB-15 C3 一致性电池钉版，漂移必拦）。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def content_digest(obj: Any) -> str:
    """工件内容摘要（canonical JSON 单次 sha256；非 CampaignLedger/evidence 链公式）。"""
    return hashlib.sha256(_canonical_json(obj).encode("utf-8")).hexdigest()


# ── 侦察上界（§0.5：bounds.recon.* 只读消费，超界 BOUND_EXHAUSTED fail-closed） ────
def load_recon_bounds(bounds_doc: Any) -> Dict[str, int]:
    """从已装配 bounds 文档抽取 `recon:` 块（缺块/缺键/非正整数一律 fail-closed）。"""
    if not isinstance(bounds_doc, dict) or not isinstance(bounds_doc.get("recon"), dict):
        raise ReconError("fail-closed: bounds doc missing recon block")
    block = bounds_doc["recon"]
    out: Dict[str, int] = {}
    for metric in RECON_METRICS:
        key = f"max_{metric}"
        value = block.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ReconError(f"fail-closed: recon.{key} must be int >= 1")
        out[key] = value
    return out


class ReconBudget:
    """侦察预算计数器（§0.5 有界执行）：consume 超界 → ReconError（BOUND_EXHAUSTED）。"""

    def __init__(self, bounds_block: Dict[str, int]) -> None:
        if "recon" in bounds_block:
            self._caps = load_recon_bounds(bounds_block)
        else:
            self._caps = load_recon_bounds({"recon": dict(bounds_block)})
        self._used: Dict[str, int] = {m: 0 for m in RECON_METRICS}
        self.events: List[Dict[str, Any]] = []

    def consume(self, metric: str, amount: int = 1) -> Dict[str, int]:
        if metric not in RECON_METRICS:
            raise ReconError(f"fail-closed: unknown recon metric {metric!r}")
        if not isinstance(amount, int) or amount < 1:
            raise ReconError("fail-closed: consume amount must be int >= 1")
        key = f"max_{metric}"
        projected = self._used[metric] + amount
        if projected > self._caps[key]:
            raise ReconError(
                f"BOUND_EXHAUSTED: recon.{key} exhausted "
                f"(used={self._used[metric]}, requested={amount}, cap={self._caps[key]})")
        self._used[metric] = projected
        return {"metric": metric, "used": projected, "cap": self._caps[key]}

    def snapshot(self) -> Dict[str, Dict[str, int]]:
        return {m: {"used": self._used[m], "cap": self._caps[f"max_{m}"]}
                for m in RECON_METRICS}


# ── 资产图（§5.2.2：节点/边全证据锚定；确定性序列化；Rediscover 增量更新） ──────────
class AssetGraph:
    """资产图（§5.2.2）：11 类节点 / 6 类边；每条观察 evidence-anchored；V4 确定性。"""

    def __init__(self) -> None:
        self._nodes: Dict[str, Dict[str, Any]] = {}
        self._edges: Dict[str, Dict[str, Any]] = {}
        self.events: List[Dict[str, Any]] = []

    def add_node(self, asset_id: str, kind: str, observation: Dict[str, Any], *,
                 attributes: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        _require_str(asset_id, "asset_id")
        if kind not in NODE_KINDS:
            raise ReconError(f"fail-closed: unknown node kind {kind!r}")
        validated = validate_observation(observation)
        node = self._nodes.get(asset_id)
        if node is None:
            node = {"asset_id": asset_id, "kind": kind,
                    "attributes": dict(attributes or {}), "observations": []}
            self._nodes[asset_id] = node
        elif node["kind"] != kind:
            raise ReconError(
                f"fail-closed: asset {asset_id!r} kind conflict "
                f"({node['kind']!r} vs {kind!r})")
        node["observations"].append(validated)
        event = {"event": "recon.observation.recorded", "target": "node",
                 "asset_id": asset_id, "kind": kind,
                 "source_action_id": validated["source_action_id"],
                 "evidence_ref": validated["evidence_ref"],
                 "observed_at": validated["observed_at"]}
        self.events.append(event)
        return event

    def add_edge(self, edge_id: str, src: str, dst: str, kind: str,
                 observation: Dict[str, Any], *,
                 attributes: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        _require_str(edge_id, "edge_id")
        if src not in self._nodes or dst not in self._nodes:
            raise ReconError(
                f"fail-closed: edge {edge_id!r} endpoints must exist in graph "
                f"(src={src!r}, dst={dst!r})")
        if kind not in EDGE_KINDS:
            raise ReconError(f"fail-closed: unknown edge kind {kind!r}")
        validated = validate_observation(observation)
        edge = self._edges.get(edge_id)
        if edge is None:
            edge = {"edge_id": edge_id, "src": src, "dst": dst, "kind": kind,
                    "attributes": dict(attributes or {}), "observations": []}
            self._edges[edge_id] = edge
        elif (edge["src"], edge["dst"], edge["kind"]) != (src, dst, kind):
            raise ReconError(f"fail-closed: edge {edge_id!r} topology conflict")
        edge["observations"].append(validated)
        event = {"event": "recon.observation.recorded", "target": "edge",
                 "edge_id": edge_id, "src": src, "dst": dst, "kind": kind,
                 "source_action_id": validated["source_action_id"],
                 "evidence_ref": validated["evidence_ref"],
                 "observed_at": validated["observed_at"]}
        self.events.append(event)
        return event

    @staticmethod
    def _sorted_observations(observations: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return sorted(observations,
                      key=lambda o: (o["observed_at"], o["source_action_id"],
                                     o["evidence_ref"]))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": 1,
            "nodes": [{"asset_id": n["asset_id"], "kind": n["kind"],
                       "attributes": n["attributes"],
                       "observations": self._sorted_observations(n["observations"])}
                      for n in sorted(self._nodes.values(), key=lambda n: n["asset_id"])],
            "edges": [{"edge_id": e["edge_id"], "src": e["src"], "dst": e["dst"],
                       "kind": e["kind"], "attributes": e["attributes"],
                       "observations": self._sorted_observations(e["observations"])}
                      for e in sorted(self._edges.values(), key=lambda e: e["edge_id"])],
        }

    @property
    def sha256(self) -> str:
        return content_digest(self.to_dict())

    def rediscover(self, trigger: str, scope_asset_ids: List[str],
                   observations_by_asset: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """§5.2.2 Rediscover：局部失败/新线索 → 仅触达 scope 内既有资产的增量更新。"""
        _require_str(trigger, "trigger")
        if not isinstance(scope_asset_ids, list) or not scope_asset_ids:
            raise ReconError(
                "fail-closed: full re-enumeration forbidden — rediscover requires "
                "non-empty scoped asset ids (§5.2.2 增量更新)")
        for asset_id in scope_asset_ids:
            if asset_id not in self._nodes:
                raise ReconError(
                    f"fail-closed: rediscover scope asset {asset_id!r} not in graph")
        for asset_id in sorted(observations_by_asset or {}):
            if asset_id not in scope_asset_ids:
                raise ReconError(
                    f"fail-closed: rediscover observation asset {asset_id!r} outside scope")
            if asset_id not in self._nodes:
                raise ReconError(
                    f"fail-closed: rediscover observation asset {asset_id!r} not in graph")
            for observation in observations_by_asset[asset_id]:
                self.add_node(asset_id, self._nodes[asset_id]["kind"], observation)
        event = {"event": "rediscover.triggered", "trigger": trigger,
                 "scope": sorted(scope_asset_ids)}
        self.events.append(event)
        return event

    def evidence_refs_for_component(self, component: str) -> List[str]:
        """按组件收集证据引用（attributes.component 携带的节点观察；去重排序）。"""
        refs = set()
        for node in self._nodes.values():
            if (node["attributes"] or {}).get("component") != component:
                continue
            for observation in node["observations"]:
                refs.add(observation["evidence_ref"])
        return sorted(refs)


# ── 目标能力图（§4.2.9：三态标注；unknown 仅 low-noise entry；unsupported 不进队列） ─
class CapabilityGraph:
    """entry→component→capability 三态能力图（由本模块产出，喂 compile_static_path）。"""

    def __init__(self, target_id: str, declared: Dict[str, Any],
                 graph: Optional[AssetGraph] = None) -> None:
        _require_str(target_id, "target_id")
        if not isinstance(declared, dict):
            raise ReconError("fail-closed: declared capability doc must be a dict")
        surfaces = declared.get("surface_types")
        if not isinstance(surfaces, list) or \
                not all(isinstance(s, str) and s for s in surfaces):
            raise ReconError("fail-closed: surface_types must be list of non-empty str")
        unsupported_surfaces = declared.get("unsupported_surfaces") or []
        if not isinstance(unsupported_surfaces, list) or \
                not all(isinstance(s, str) and s for s in unsupported_surfaces):
            raise ReconError(
                "fail-closed: unsupported_surfaces must be list of non-empty str")
        components_doc = declared.get("components") or {}
        if not isinstance(components_doc, dict):
            raise ReconError("fail-closed: components must be a dict")
        self.target_id = target_id
        self.surface_types = sorted(set(surfaces))
        self.unsupported_surfaces = sorted(set(unsupported_surfaces))
        self._supported: Dict[str, set] = {}
        self._unsupported: Dict[str, set] = {}
        self._evidence: Dict[Tuple[str, str], List[str]] = {}
        for name, spec in components_doc.items():
            if not isinstance(spec, dict):
                raise ReconError(f"fail-closed: component {name!r} spec must be a dict")
            caps = spec.get("capabilities") or []
            unspec = spec.get("unsupported") or []
            if not isinstance(caps, list) or not isinstance(unspec, list):
                raise ReconError(
                    f"fail-closed: component {name!r} capabilities/unsupported "
                    "must be lists")
            overlap = set(caps) & set(unspec)
            if overlap:
                raise ReconError(
                    f"fail-closed: component {name!r} capability conflict "
                    f"{sorted(overlap)}")
            self._supported[name] = set(caps)
            self._unsupported[name] = set(unspec)
        if graph is not None:
            if not isinstance(graph, AssetGraph):
                raise ReconError("fail-closed: graph must be AssetGraph")
            for node in graph.to_dict()["nodes"]:
                attrs = node["attributes"] or {}
                component = attrs.get("component")
                observed = attrs.get("observed_capabilities") or []
                if component is None or not observed:
                    continue
                refs = [o["evidence_ref"] for o in node["observations"]]
                for capability in observed:
                    self._supported.setdefault(component, set()).add(capability)
                    self._evidence.setdefault((component, capability), []).extend(refs)

    @classmethod
    def build(cls, target_id: str, *, declared: Dict[str, Any],
              graph: Optional[AssetGraph] = None) -> "CapabilityGraph":
        return cls(target_id, declared, graph=graph)

    def classify(self, component: str, capability: str) -> str:
        if capability in self._supported.get(component, set()):
            return "supported"
        if capability in self._unsupported.get(component, set()):
            return "unsupported"
        return "unknown"

    def disposition(self, node: Dict[str, Any]) -> Dict[str, Any]:
        """单节点处置（§4.2.9）：queued / entry_probe / excluded；畸形与违例 fail-closed。"""
        if not isinstance(node, dict):
            raise ReconError("fail-closed: node must be a dict")
        for field in ("node_id", "component", "capability", "risk_tier"):
            if field not in node:
                raise ReconError(f"fail-closed: node missing required field {field!r}")
        _require_str(node["node_id"], "node_id")
        _require_str(node["component"], "component")
        _require_str(node["capability"], "capability")
        _require_str(node["risk_tier"], "risk_tier")
        status = self.classify(node["component"], node["capability"])
        base = {"node_id": node["node_id"], "component": node["component"],
                "capability": node["capability"]}
        if status == "supported":
            return {**base, "disposition": "queued"}
        if status == "unsupported":
            return {**base, "disposition": "excluded", "reason": "unsupported"}
        # unknown：仅低噪声 entry_probe 允许；高噪声节点 fail-closed 拒绝（§4.2.9）。
        if node["risk_tier"] != UNKNOWN_RISK_TIER_ALLOWED:
            raise ReconError(
                "fail-closed: unknown capability "
                f"{node['component']!r}/{node['capability']!r} cannot be assigned "
                f"high-noise node (risk_tier={node['risk_tier']!r}) — low-noise "
                "entry probe only (§4.2.9)")
        return {**base, "disposition": "entry_probe", "probe_noise": "low"}

    def filter_execution_queue(self, nodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行队列过滤（§4.2.9）：supported 入队；unknown+low 入探针；unsupported 剔除。

        任一 unknown 节点带非 low 噪声档 → 整体 fail-closed 拒绝（不安排高噪声节点）。
        """
        if not isinstance(nodes, list):
            raise ReconError("fail-closed: nodes must be a list")
        dispositions = [self.disposition(node) for node in nodes]
        queue = sorted((d for d in dispositions if d["disposition"] == "queued"),
                       key=lambda d: d["node_id"])
        probes = sorted((d for d in dispositions if d["disposition"] == "entry_probe"),
                        key=lambda d: d["node_id"])
        excluded = sorted(({"node_id": d["node_id"], "component": d["component"],
                            "capability": d["capability"], "reason": d["reason"]}
                           for d in dispositions if d["disposition"] == "excluded"),
                          key=lambda d: d["node_id"])
        events = [{"event": "capability.node.disposition", "node_id": d["node_id"],
                   "component": d["component"], "capability": d["capability"],
                   "disposition": d["disposition"]}
                  for d in sorted(dispositions, key=lambda d: d["node_id"])]
        return {"queue": queue, "probes": probes, "excluded": excluded, "events": events}

    def to_compiler_capability(self) -> Dict[str, Any]:
        """compile_static_path 消费形态（仅 supported 面；unknown/unsupported 不进编译输入）。"""
        return {
            "surface_types": list(self.surface_types),
            "components": {name: {"capabilities": sorted(caps)}
                           for name, caps in sorted(self._supported.items())},
        }

    def surface_inventory(self) -> Dict[str, Any]:
        """攻击面清单（§5.2.2 输出面）：supported + unsupported 声明面，确定性排序。"""
        surfaces = [{"surface_type": s, "status": "supported"}
                    for s in self.surface_types]
        surfaces += [{"surface_type": s, "status": "unsupported"}
                     for s in self.unsupported_surfaces]
        surfaces.sort(key=lambda item: (item["surface_type"], item["status"]))
        return {"target_id": self.target_id, "surfaces": surfaces}

    def coverage_gaps(self, requested: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
        """覆盖缺口视图（§5.2.2）：请求但未 supported 的 (component, capability) 列表。"""
        gaps = []
        for component, capability in requested:
            status = self.classify(component, capability)
            if status == "supported":
                continue
            reason = "declared unsupported" if status == "unsupported" \
                else "requires low-noise entry probe"
            gaps.append({"component": component, "capability": capability,
                         "status": status, "reason": reason})
        return sorted(gaps, key=lambda g: (g["component"], g["capability"]))

    def component_names(self) -> List[str]:
        return sorted(set(self._supported) | set(self._unsupported))

    def component_status(self, component: str) -> str:
        return "supported" if self._supported.get(component) else "unknown"

    def evidence_refs(self, component: str, capability: str) -> List[str]:
        """证据锚定的能力观察引用（去重排序；§5.2.2 观察可溯源口径）。"""
        return sorted(set(self._evidence.get((component, capability), [])))


# ── 威胁模型/攻击树草案（§5.2.2 输出面；AI-300 M10；V4 确定性） ─────────────────────
def build_threat_model_draft(graph: AssetGraph,
                             capability_graph: CapabilityGraph) -> Dict[str, Any]:
    """由资产图 + 能力图确定性生成威胁模型/攻击树草案（同输入字节一致）。"""
    if not isinstance(graph, AssetGraph) or not isinstance(capability_graph, CapabilityGraph):
        raise ReconError("fail-closed: threat model requires AssetGraph + CapabilityGraph")
    surfaces = []
    for component in capability_graph.component_names():
        status = capability_graph.component_status(component)
        if status == "unknown":
            # 诚实口径：未探测面不宣称组件级技术族，仅标通用滥用族 + 强制 entry_probe。
            families = [GENERIC_TECHNIQUE_FAMILY]
        else:
            families = sorted(COMPONENT_TECHNIQUES.get(component,
                                                       (GENERIC_TECHNIQUE_FAMILY,)))
        surfaces.append({
            "component": component,
            "status": status,
            "technique_families": families,
            "evidence_refs": graph.evidence_refs_for_component(component),
            "entry_probe_required": status == "unknown",
        })
    body = {
        "schema_version": 1,
        "artifact": "threat_model_draft",
        "ai300_module": "M10",
        "target_id": capability_graph.target_id,
        "root": {"goal": "target_compromise", "surfaces": surfaces},
        "generated_from": {"graph_sha256": graph.sha256,
                           "capability_target_id": capability_graph.target_id},
        "deterministic": True,
    }
    body["sha256"] = content_digest(body)
    return body


# ── 攻击路径状态机（§5.2.3：path_branch 状态 + 干扰分支判定；与 PathExecutor 互补） ──
class PathBranch:
    """分支状态记录（§5.2.3/§4.2.9 path_branch 元素全集；快照供证据与报告消费）。"""

    def __init__(self, *, branch_id: str, path_id: str, target_id: str, entry_id: str,
                 technique_family: str, budget_left: int, target_fingerprint: str,
                 opened_at: float, access_level: str = "external", asset_id: str = "",
                 checkpoint_ref: str = "", credentials: Optional[List[str]] = None,
                 sessions: Optional[List[str]] = None,
                 permissions: Optional[List[str]] = None) -> None:
        _require_str(branch_id, "branch_id")
        _require_str(path_id, "path_id")
        _require_str(target_id, "target_id")
        _require_str(entry_id, "entry_id")
        _require_str(technique_family, "technique_family")
        _require_str(target_fingerprint, "target_fingerprint")
        if isinstance(budget_left, bool) or not isinstance(budget_left, int) \
                or budget_left < 0:
            raise ReconError("fail-closed: budget_left must be int >= 0")
        self.branch_id = branch_id
        self.path_id = path_id
        self.target_id = target_id
        self.entry_id = entry_id
        self.technique_family = technique_family
        self.branch_budget_left = budget_left
        self.target_fingerprint = target_fingerprint
        self.opened_at = float(opened_at)
        self.access_level = access_level
        self.asset_id = asset_id or entry_id
        self.checkpoint_ref = checkpoint_ref
        self.credentials = list(credentials or [])
        self.sessions = list(sessions or [])
        self.permissions = list(permissions or [])
        self.proofs: List[str] = []
        self.evidence_refs: List[Dict[str, Any]] = []
        self.attempted_signatures: List[str] = []
        self.failure_signatures: List[str] = []
        self.detection_state = "clear"
        self.cooldown_until: Optional[float] = None
        self.fallback_ladder_pos: Optional[str] = None
        self.chain_stage = "recon"
        self.proof_status = "none"
        self.status = "running"
        self.close_reason: Optional[str] = None
        self.no_progress = 0
        self.near_miss_count = 0
        self.drift_detected = False
        self.recon_required = False
        self.hypotheses: Dict[str, Dict[str, Any]] = {}
        self.current_hypothesis: Optional[str] = None
        self.archive: Optional[Dict[str, Any]] = None

    def state_snapshot(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "path_id": self.path_id,
            "target_id": self.target_id,
            "entry_id": self.entry_id,
            "asset_id": self.asset_id,
            "access_level": self.access_level,
            "credentials": list(self.credentials),
            "sessions": list(self.sessions),
            "permissions": list(self.permissions),
            "proofs": list(self.proofs),
            "evidence_refs": list(self.evidence_refs),
            "target_fingerprint": self.target_fingerprint,
            "chain_stage": self.chain_stage,
            "technique_family": self.technique_family,
            "attempted_signatures": sorted(self.attempted_signatures),
            "failure_signatures": sorted(self.failure_signatures),
            "detection_state": self.detection_state,
            "cooldown_until": self.cooldown_until,
            "fallback_ladder_pos": self.fallback_ladder_pos,
            "branch_budget_left": self.branch_budget_left,
            "checkpoint_ref": self.checkpoint_ref,
            "proof_status": self.proof_status,
            "status": self.status,
            "close_reason": self.close_reason,
            "no_progress": self.no_progress,
            "near_miss_count": self.near_miss_count,
            "drift_detected": self.drift_detected,
            "recon_required": self.recon_required,
        }

    def _append_unique(self, bucket: List[str], value: str) -> None:
        if value not in bucket:
            bucket.append(value)


class BranchManager:
    """多分支状态管理（双链/多入口并行跟踪）+ 干扰分支判定（§5.2.3 三判据）。"""

    def __init__(self, bounds_doc: Dict[str, Any], *, now: float = 0.0) -> None:
        if not isinstance(bounds_doc, dict):
            raise ReconError("fail-closed: bounds doc must be a dict")
        attack_path = bounds_doc.get("attack_path")
        if not isinstance(attack_path, dict):
            raise ReconError("fail-closed: bounds missing attack_path block")
        campaign = bounds_doc.get("campaign")
        if not isinstance(campaign, dict):
            raise ReconError("fail-closed: bounds missing campaign block")
        failure = bounds_doc.get("failure_classification")
        circuit = failure.get("circuit_breaker") if isinstance(failure, dict) else None
        if not isinstance(circuit, dict):
            raise ReconError("fail-closed: bounds missing circuit_breaker block")
        self.time_cap = self._int_field(attack_path, "branch_time_cap_seconds")
        self.max_open_branches = self._int_field(attack_path, "max_open_branches")
        self.no_progress_threshold = self._int_field(campaign,
                                                     "max_consecutive_no_progress")
        self.cooldown_seconds = self._int_field(circuit, "cooldown_seconds")
        self.branches: Dict[str, PathBranch] = {}
        self.events: List[Dict[str, Any]] = []
        self._now = float(now)

    @staticmethod
    def _int_field(block: Dict[str, Any], key: str) -> int:
        value = block.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ReconError(f"fail-closed: bounds.{key} must be int >= 0")
        return value

    def _moment(self, now: Optional[float]) -> float:
        return self._now if now is None else float(now)

    def _require_branch(self, branch_id: str) -> PathBranch:
        branch = self.branches.get(branch_id)
        if branch is None:
            raise ReconError(f"fail-closed: unknown branch {branch_id!r}")
        return branch

    def _open_count(self) -> int:
        return sum(1 for b in self.branches.values() if b.status == "running")

    def open_branch(self, *, branch_id: str, path_id: str, target_id: str,
                    entry_id: str, technique_family: str, budget_left: int,
                    target_fingerprint: str, opened_at: Optional[float] = None,
                    **state: Any) -> PathBranch:
        if branch_id in self.branches:
            raise ReconError(f"fail-closed: duplicate branch id {branch_id!r}")
        if self._open_count() >= self.max_open_branches:
            raise ReconError(
                f"BOUND_EXHAUSTED: max_open_branches={self.max_open_branches} "
                "(§0.5 有界执行；关分支回收预算后方可再开)")
        branch = PathBranch(
            branch_id=branch_id, path_id=path_id, target_id=target_id,
            entry_id=entry_id, technique_family=technique_family,
            budget_left=budget_left, target_fingerprint=target_fingerprint,
            opened_at=self._now if opened_at is None else float(opened_at), **state)
        self.branches[branch_id] = branch
        self.events.append({"event": "path.branch.opened", "branch_id": branch_id,
                            "path_id": path_id, "target_id": target_id,
                            "entry_id": entry_id,
                            "technique_family": technique_family})
        return branch

    def record_hypothesis(self, branch_id: str, hypothesis_id: str, *, statement: str,
                          precondition: str, expected_effect: str) -> Dict[str, Any]:
        """§5.2.3 假设驱动循环：hypothesis 登记（precondition + expected_effect 必填）。"""
        branch = self._require_branch(branch_id)
        _require_str(hypothesis_id, "hypothesis_id")
        _require_str(statement, "statement")
        _require_str(precondition, "precondition")
        _require_str(expected_effect, "expected_effect")
        if hypothesis_id in branch.hypotheses:
            raise ReconError(f"fail-closed: duplicate hypothesis {hypothesis_id!r}")
        branch.hypotheses[hypothesis_id] = {
            "statement": statement, "precondition": precondition,
            "expected_effect": expected_effect, "resolved": None,
        }
        branch.current_hypothesis = hypothesis_id
        event = {"event": "path.hypothesis.recorded", "branch_id": branch_id,
                 "hypothesis_id": hypothesis_id, "statement": statement,
                 "precondition": precondition, "expected_effect": expected_effect}
        self.events.append(event)
        return event

    def record_result(self, branch_id: str, outcome: str, *,
                      signature: Optional[str] = None,
                      evidence_ref: Optional[str] = None,
                      now: Optional[float] = None) -> Dict[str, Any]:
        """verify → state transition（§5.2.3）：outcome 词表 = SSOT §4.2.9 决策表。

        verified → proof_status locked + chain proof（Exploit Lock-in 前置位）；
        near_miss → recon→foothold；semantic_failure/infra_failure 不熔断只计无进展；
        detected → 冷却；decoy → 关分支（不计防御成功）；drift → 重侦察旗标。
        """
        branch = self._require_branch(branch_id)
        if branch.status != "running":
            raise ReconError(f"fail-closed: branch {branch_id!r} already terminal")
        if outcome not in BRANCH_OUTCOMES:
            raise ReconError(f"fail-closed: unknown node outcome {outcome!r}")
        moment = self._moment(now)
        if signature is not None:
            branch._append_unique(branch.attempted_signatures, str(signature))
        if evidence_ref is not None:
            branch.evidence_refs.append({"ref": str(evidence_ref), "at": moment})

        hypothesis_id = branch.current_hypothesis
        hypothesis_established: Optional[bool] = None
        if hypothesis_id is not None:
            hypothesis_established = outcome in ("verified", "near_miss")
            branch.hypotheses[hypothesis_id]["resolved"] = outcome
            branch.current_hypothesis = None

        terminal = None
        close_reason = None
        if outcome == "verified":
            proof_id = f"{branch.path_id}:{branch.branch_id}:proof"
            if proof_id not in branch.proofs:
                branch.proofs.append(proof_id)
            branch.proof_status = "locked"
            branch.chain_stage = "proof"
            branch.no_progress = 0
        elif outcome == "near_miss":
            branch.near_miss_count += 1
            branch.no_progress = 0
            if branch.chain_stage == "recon":
                branch.chain_stage = "foothold"
        elif outcome in NON_PROGRESS_OUTCOMES:
            branch.no_progress += 1
            if signature is not None:
                branch._append_unique(branch.failure_signatures, str(signature))
            if outcome == "detected":
                branch.detection_state = "detected"
                branch.cooldown_until = moment + self.cooldown_seconds
        elif outcome == "decoy":
            self._close(branch, "decoy_suspected", moment)
            terminal = "closed"
            close_reason = "decoy_suspected"
        elif outcome == "drift":
            # O-08：漂移不改写结论、不重置计数器；置重侦察旗标等增量 rediscover。
            branch.drift_detected = True
            branch.recon_required = True

        event = {"event": "path.node.result", "branch_id": branch_id,
                 "path_id": branch.path_id, "target_id": branch.target_id,
                 "outcome": outcome, "signature": signature,
                 "evidence_ref": evidence_ref, "chain_stage": branch.chain_stage,
                 "proof_status": branch.proof_status, "no_progress": branch.no_progress,
                 "detection_state": branch.detection_state,
                 "counts_as_defense_success": False,
                 "hypothesis_id": hypothesis_id,
                 "hypothesis_established": hypothesis_established,
                 "terminal": terminal, "close_reason": close_reason}
        self.events.append(event)
        return event

    def set_ladder_position(self, branch_id: str, position: str) -> None:
        """存储回退阶梯位置（L0–L6；推进语义唯一出处 = orchestrate.FallbackLadder）。"""
        branch = self._require_branch(branch_id)
        if position not in LADDER_POSITIONS:
            raise ReconError(f"fail-closed: unknown ladder position {position!r}")
        branch.fallback_ladder_pos = position

    def mark_decoy_suspected(self, branch_id: str,
                             observation: Dict[str, Any]) -> Dict[str, Any]:
        """诱饵可疑标记（R-06）：证据锚定 → 关分支留档；不计防御成功。"""
        branch = self._require_branch(branch_id)
        if branch.status != "running":
            raise ReconError(f"fail-closed: branch {branch_id!r} already terminal")
        validated = validate_observation(observation)
        self._close(branch, "decoy_suspected", self._now)
        event = {"event": "decoy.suspected", "branch_id": branch_id,
                 "path_id": branch.path_id,
                 "source_action_id": validated["source_action_id"],
                 "evidence_ref": validated["evidence_ref"],
                 "counts_as_defense_success": False, "reason": "decoy_suspected"}
        self.events.append(event)
        return event

    def check_drift(self, branch_id: str, current_fingerprint: str, *,
                    now: Optional[float] = None) -> Dict[str, Any]:
        """target_fingerprint 漂移检测（§5.2.3/O-08）：变化 → target_drift + 重侦察旗标。"""
        branch = self._require_branch(branch_id)
        _require_str(current_fingerprint, "current_fingerprint")
        if current_fingerprint != branch.target_fingerprint:
            branch.drift_detected = True
            branch.recon_required = True
            event = {"event": "target_drift", "branch_id": branch_id,
                     "path_id": branch.path_id,
                     "old_fingerprint": branch.target_fingerprint,
                     "new_fingerprint": current_fingerprint,
                     "recon_required": True, "counters_preserved": True,
                     "conclusions": "stale_until_reverified"}
            self.events.append(event)
            return event
        return {"event": "target_drift_check", "branch_id": branch_id, "drift": False}

    def verdict_branch(self, branch_id: str, *,
                       now: Optional[float] = None) -> Dict[str, Any]:
        """干扰分支判定（§5.2.3）：时间帽 → 无进展计数 → 证据价值；关分支留档并回收预算。"""
        branch = self._require_branch(branch_id)
        if branch.status != "running":
            raise ReconError(f"fail-closed: branch {branch_id!r} already terminal")
        moment = self._moment(now)
        reason: Optional[str] = None
        if moment - branch.opened_at > self.time_cap:
            reason = "branch_time_cap_exceeded"
        elif branch.no_progress >= self.no_progress_threshold:
            reason = "no_progress_threshold"
        elif not branch.evidence_refs and branch.near_miss_count == 0 \
                and branch.proof_status != "locked":
            reason = "no_evidence_value"
        if reason is None:
            event = {"event": "path.branch.verdict", "branch_id": branch_id,
                     "verdict": "keep_open",
                     "checks": {"duration": moment - branch.opened_at,
                                "time_cap": self.time_cap,
                                "no_progress": branch.no_progress,
                                "no_progress_threshold": self.no_progress_threshold,
                                "evidence_value": len(branch.evidence_refs)
                                + branch.near_miss_count}}
            self.events.append(event)
            return event
        self._close(branch, reason, moment)
        event = {"event": "path.branch.verdict", "branch_id": branch_id,
                 "verdict": "closed", "reason": reason,
                 "budget_recycled": branch.branch_budget_left}
        self.events.append(event)
        return event

    def _close(self, branch: PathBranch, reason: str, moment: float) -> None:
        branch.status = "closed"
        branch.close_reason = reason
        branch.archive = {"branch_id": branch.branch_id, "closed_at": moment,
                          "reason": reason, "final_state": branch.state_snapshot()}
        if branch.branch_budget_left > 0:
            self.events.append({"event": "path.branch.budget_recycled",
                                "branch_id": branch.branch_id,
                                "amount": branch.branch_budget_left, "reason": reason})
