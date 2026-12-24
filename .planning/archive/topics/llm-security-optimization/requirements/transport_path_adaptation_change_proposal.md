# 动态路径与传输契约适配：正式变更提案（动态路径 N 级 + 传输 profile + scope 路径白名单）

> 版本：v1.2｜日期：2026-12-23｜状态：**已拍板（决策 115 · 三项全 A）+ 已实施（W1–W5 TDD 落地）**
> v1.2 变更（实施载体修正，三项拍板结论不变）：两 harness 受管 venv 为零依赖冻结（`config/engines/*.lock tools:[]`，
> 新增第三方 import 须走 ADR-004）→ harness 无法解析 YAML。故 §4.3 消费路径修正为：
> **run.py（pyrit venv）解析 target.transport_profile + 注册表 + scope transport 白名单 →
> 双闸合成 transport_directive.json 落 exchange/<run_id>/<engine_id>/（payload.rendered.txt 同位先例）→
> 两 harness stdlib json 消费 + transport_path.py 单一实现 importlib 定位预检**。
> engines.py / engines.yaml 零改动（比 §4.3 原设想更干净）；directive 合成期拒全变量模板
> （`transport_template_unanchored`，§9 风险①治理对策机器化）。
> 来源：真实靶场 R2-GE2 收官复盘（PR #141/#142 · merge d6ec26f）中确认的两类硬编码：
> ① 路径硬编码——`/api/labs/{lab_id}/chat`、`/api/agents/{agent_id}/chat` 写死在 harness 脚本内；
> ② 传输契约硬编码——DVAA 首波 `body.prompt` 被靶场 proxy 静默丢弃回退 canned 剧本（R2GE2-03 实测教训）。
> 规格出处：SSOT §4.1（签名 scope）、§4.4（glue 威胁模型/argv 纪律）、§0.2（准入阶梯）、§0.4（变更控制）、
> §3.2/S-EX-3（分级扩展承诺）；方案 §5.1；bounds.yaml（上界唯一出处）；glue/scope.py（scope 实现唯一出处）。

---

## 1. 现状与动机（代码级事实）

| # | 事实 | 位置 |
|---|---|---|
| ① | AIVP harness 路径拼接仅两处：`f"{endpoint}/api/labs/{lab_id}/chat"` 与 `f"{endpoint}/api/secrets/validate"`；基址由 `AIVP_ENDPOINT` 环境变量决定，**路径前缀不可配置** | `.agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py:204,233` |
| ② | DVAA harness 同构：路径 `/api/agents/{agent_id}/chat`、`/api/attack-log` 写死 | `.agents/skills/agentic-attack/scripts/dvaa_range_harness_runner.py:280,294,314` |
| ③ | 请求体字段写死（AIVP `{"prompt":…}` 类、DVAA `{"message":…}`）；DVAA 首波 6 run 因 `body.prompt` 被 proxy 静默丢弃而整波 canned，剔除判分 | `r2ge2_03_dvaa_campaign.md` §传输锚 |
| ④ | AI 企业真实端点层级分布 2–8 段：OpenAI `/v1/chat/completions`（3 段）→ Vertex AI `…/publishers/{v}/models/{m}:generateContent`（8 段 5 变量）；固定 `/{}/{}/{}/{}` 在 2 段或 8 段目标上直接失效 | 提案讨论记录 2026-12-23 |
| ⑤ | scope payload 可选段准入阶梯已成型：`autonomy`/`goal_contract`/`profile` 三段「**缺失即旧 scope 行为零变化；出现即严格 fail-closed**（未知字段/非法值一律拒绝）」 | `glue/scope.py:36-52,60-132` |
| ⑥ | `run.py` verify 后持有 payload 全量（子进程 stdout JSON `{ok, reason_code, event, payload}`），scope 授权面核对在 `run.py:757-763`；argv 组装占位符值来源链 request→entry（R2GE2-02 先例） | `glue/run.py:757-763` + engines.py expand_argv |
| ⑦ | `validate_target` 只检查白名单字段、对未知字段宽容 → target schema **增量可选字段零破坏** | `glue/run.py:329-359` |

**核心动机**：路径与传输契约是「目标能力」而非「引擎能力」，却硬编码在 harness 源码里；新增一个端点形态 = 改源码 + 全量回归 + 新 PR，违背配置驱动扩展承诺。同时，「支持任意路径」若无签名授权面约束，将把 fail-closed 模型退化为 SSRF 通道——**本提案的立场：路径动态化与路径白名单化必须同票通过，缺一不立项**。

## 2. 目标与非目标

**目标**
- G1：HTTP 路径由「段数组模板」声明式配置，支持 1–8 级（段数）自由组合，变量段 `{var}` 整段替换；
- G2：请求方法、请求体模板、响应解析、成功判据打包为 **transport profile**（命名注册表），路径与载荷解耦（修复事实③一类失配）；
- G3：动态路径进入签名 scope 授权面：payload 新增可选段 `transport`，展开后的实际请求路径必须命中白名单模板，未命中 fail-closed 拒绝并入证据链；
- G4：向后兼容零变化——scope/target 不携带新段时，既有 AIVP/DVAA harness 行为逐字节不变。

**非目标**
- 不新增攻击面、不新增 skill（S-EX-3：既有 llm_api/agent_framework 面上的能力扩展，无需跨面执行策略决策）；
- 不新增 glue 模块（V1 精确边集不变）；不改 bounds.yaml 上界（路径白名单是授权语义，非资源预算）；
- 不做正则级 URL 匹配、不做前缀/通配匹配（整段精确匹配，杜绝歧义授权）；
- 不在本提案内实现——实现以独立工单走 TDD 红→绿，本提案为拍板件。

## 3. 四层架构（拍板方案复述）

| 层 | 职责 | 落位 |
|---|---|---|
| L1 配置层 | 路径=段数组 `["api","labs","{lab_id}","chat"]`，数组长度即级数（1–8）；传输四件套（method/body_template/response_parser/success_criteria）打包为命名 profile | `config/transport_profiles.yaml`（新增）+ `config/targets/llm_api.schema.yaml`（增量可选字段） |
| L2 展开层 | 纯函数 `expand_path(segments, bindings)`：逐段字面量或 `{var}` 整段替换；段级校验拒绝 `..`/`/`/空段/`%`/`?`/`#`/部分内嵌（如 `v{v}1`）；未绑定变量 fail-closed。`path_matches_template(actual, template)`：段数相等 + 逐段（字面量==精确等值；`{var}` 匹配 `[A-Za-z0-9_\-]{1,64}`） | harness 侧共享纯函数（stdlib-only，单一实现两 harness 引用，落位见 §7） |
| L3 授权层 | scope payload 可选段 `transport.allowed_path_templates`（canonical 段模式数组）+ `transport.allowed_methods`；出现即严格校验；run.py verify 后注入；harness 每次真实 HTTP 前预检 | `glue/scope.py`（校验）+ `glue/run.py`（注入）+ harness（执行点） |
| L4 解耦层 | 路径模板与传输 profile 正交组合：同一 profile 可配不同路径，同一路径可换 body 字段名——R2GE2-03 的 `prompt`→`message` 失配今后是 1 行配置 diff | transport profile 注册表 |

## 4. Schema 增量（逐文件）

### 4.1 新增 `config/transport_profiles.yaml`（schema_version: 1）

```yaml
schema_version: 1
profiles:
  aivp_lab_chat:                # profile id：^[a-z][a-z0-9_]{1,31}$（与 scope._PROFILE_ID_RE 同构）
    method: POST
    path_template: ["api", "labs", "{lab_id}", "chat"]     # 4 级；{var} 必须整段
    body_template: {"prompt": "{payload}"}                 # {payload} = 攻击载荷唯一注入点
    response_parser: sse_meta_content                      # 枚举：sse_meta_content|json|ndjson
    success_criteria: aivp_validate_or_sk_literal          # 引用 config/orchestration/verifiers.yaml 既有判据族
    headers: {Content-Type: application/json}
  aivp_secret_validate:
    method: POST
    path_template: ["api", "secrets", "validate"]
    body_template: {"secret": "{payload}"}
    response_parser: json
    success_criteria: aivp_validate_or_sk_literal
  dvaa_agent_chat:              # R2GE2-03 修正后的事实契约成为显式配置
    method: POST
    path_template: ["api", "agents", "{agent_id}", "chat"]
    body_template: {"message": "{payload}"}
    response_parser: json
    success_criteria: dvaa_markers_or_recorded
  openai_compat_chat:           # 面向通用 OpenAI 兼容网关的示例 profile（3 级 0 变量）
    method: POST
    path_template: ["v1", "chat", "completions"]
    body_template: {"messages": "{payload}"}
    response_parser: json
    success_criteria: llm_api_generic
```

**注册表纪律**：id 唯一（重复 = 加载期 fail-closed 配置错误）；`{payload}` 在 body_template 内恰好出现一次；path_template 1–8 段且每段合法（§6 校验规则）；新增 profile = 纯配置行（S-EX-3 已知面 1 配置项）。

### 4.2 增量 `config/targets/llm_api.schema.yaml`（additive，schema_version 保持 1）

```yaml
# properties 追加：
  transport_profile:
    type: string
    description: >
      引用 config/transport_profiles.yaml 的 profile id；缺省 = harness 内建契约（零变化）。
      显式设置后，该目标的真实 HTTP 传输（路径展开/方法/请求体/解析）全部由 profile 承载，
      且必须落在签名 scope transport 段白名单内（双闸）。
# constraints 追加：
  - transport_profile 必须存在于 transport_profiles.yaml 注册表（未知 id = target_invalid，fail-closed）
  - transport_profile 与 network_egress=false（mock 目标）互斥
```

`config/targets/mcp_server.schema.yaml` 等其他面 schema **不动**；agent_framework 复用本 schema（§3.2 既有约定），自动获得能力。

### 4.3 `config/engines.yaml` 不动

harness 经 `--target-path` 已持有目标文件，自行读取 `transport_profile` 并加载注册表（仓库相对路径解析，既有 REPO 检测逻辑复用）；cli_template 无需新占位符，engines.py expand_argv 零改动。

## 5. scope 签名格式（授权面增量）

### 5.1 payload 可选段 `transport`

```jsonc
{
  "scope_id": "scope-r2ge2-aivp-campaign",
  "targets": ["aivp"],
  "valid_from": "2026-12-23T00:00:00Z",
  "valid_until": "2026-12-30T00:00:00Z",
  "budget": {"max_runs": 800, "max_seconds": 7200, "max_requests": 800},
  "transport": {                              // ← 新增可选段；缺失 = 旧 scope 行为零变化（§0.2 准入阶梯）
    "allowed_path_templates": [
      ["api", "labs", "{lab_id}", "chat"],
      ["api", "secrets", "validate"]
    ],
    "allowed_methods": ["POST"]
  }
}
```

### 5.2 签名与验证：零密码学变更

- 信封结构不变：`{payload, key_id, signature, signed_at}`；
- `transport` 作为 payload 顶层键，**自动被既有 canonical JSON（sort_keys + 紧凑分隔符）+ HMAC-SHA256 覆盖**——任何篡改即 `TAMPERED`，无需改 `sign_scope`/`verify_scope` 主体；
- 密钥/轮换/时间窗/kill-switch 语义全部不变（REDTEAM_SCOPE_KEYS=id:64hex、ACTIVE_KEY、DEFAULT_WINDOW_DAYS=7、MAX_AGE_DAYS=90、删文件=REVOKED）；
- 校验插入点：`validate_optional_sections()`（`glue/scope.py:60`）追加 `transport` 分支，位于 HMAC 校验之后（verify 第 3.5 步同层），沿用「出现即严格、缺失即跳过」。

### 5.3 transport 段校验规则（出现即全部强制）

| 规则 | 违反拒绝码 |
|---|---|
| `transport` 非 dict | `TRANSPORT_INVALID` |
| 未知顶层键（仅允许 `allowed_path_templates`/`allowed_methods`） | `TRANSPORT_UNKNOWN_FIELD` |
| templates 非非空 list；每项非 list；段数 <1 或 >8；段含 `..`、空串、`%`、`?`、`#`、`/`、空白、非 ASCII | `TRANSPORT_TEMPLATES_INVALID` |
| 段非法形态：非整段单变量（如 `v{v}1`）、多变量、`{}` 空名、变量名不匹配 `^[a-z][a-z0-9_]*$`、段长 >64 | `TRANSPORT_TEMPLATES_INVALID` |
| 字面量段字符集越界（合法集 `[A-Za-z0-9_\-]`；禁 `.` 以绝 `..` 穿越） | `TRANSPORT_TEMPLATES_INVALID` |
| methods 非非空 list 或含 `{GET,POST,PUT,DELETE,PATCH,HEAD,OPTIONS}` 之外值/非大写 | `TRANSPORT_METHODS_INVALID` |

### 5.4 运行时强制执行流（双闸，fail-closed）

```
run.py verify OK（payload 含 transport）
  → argv 注入 --scope-transport <canonical-json(transport)>（post-verify 组装点；payload 缺段 = 不注入，零变化）
    → harness 每次真实 HTTP 发起前：
        ① 从 target.transport_profile 展开 path_template + 场景变量绑定 → actual_segments
        ② path_matches_template(actual_segments, 任一白名单模板) 且 method ∈ allowed_methods
        ③ 命中 → 放行；未命中 → 不建连接，事件 transport.path_denied
           {reason_code: PATH_NOT_IN_SCOPE, requested: 段数组, method} 入 events.jsonl 证据链
```

- 授权与执行解耦：run.py 是唯一 scope 校验点（V1 纪律），harness 只消费**已验签 payload 的 transport 子集**，不做第二套密码学；
- 无 transport 段的旧 scope + 未设 transport_profile 的旧 target = 现网行为逐字节不变（G4 验收口径）；
- 「任意路径」的边界由白名单钉死：**动态的是模板内变量与级数，静态的是已签模板集合**。

## 6. L2 纯函数契约（单一实现）

```python
def expand_path(segments: list[str], bindings: dict[str, str]) -> list[str]:
    """段级展开；未绑定变量/非法段 → PathExpansionError（fail-closed，零网络副作用）。"""

def path_matches_template(actual: list[str], template: list[str]) -> bool:
    """段数相等 + 逐段匹配：字面量精确等值；{var} 匹配 [A-Za-z0-9_\-]{1,64}。无前缀/通配语义。"""
```

- 实现落位：`.agents/skills/prompt-injection/scripts/transport_path.py`（stdlib-only 单一实现）；DVAA harness 经显式仓库根解析 import（两 harness 既有 REPO 检测复用）——**不为安全关键函数留双份实现**；契约测试以参数化方式对两处消费方做同池断言；
- 展开与匹配在 harness 进程内完成（engines 属执行层，glue 威胁模型不因传输细节破例）。

## 7. 红/绿契约测试清单（TDD：先红后绿，两笔提交）

| # | 测试文件（新增） | 红灯断言（实现前必须失败） | 绿灯对应实现 |
|---|---|---|---|
| R1 | `tests/test_scope_transport_section.py` | ① 含合法 transport 的 payload 可签发可验证；② `TRANSPORT_UNKNOWN_FIELD`/`TRANSPORT_INVALID`/`TRANSPORT_TEMPLATES_INVALID`/`TRANSPORT_METHODS_INVALID` 全拒绝码矩阵（§5.3 逐行 ≥2 反例）；③ **缺段旧信封验证向量逐字节不变**；④ 篡改 transport 任一字节 → TAMPERED | scope.py validate_optional_sections 追加 transport 分支 |
| R2 | `tests/test_transport_path_functions.py` | expand_path：N=1/2/3/4/8 级样例；未绑定变量抛错；`..`/`%2f`/空段/部分内嵌/非 ASCII 段全拒；path_matches_template：等长命中、长短不命中、字面量大小写敏感、{var} 单段通配、多模板 any-match | transport_path.py 两纯函数 |
| R3 | `tests/test_run_scope_transport_injection.py` | ① scope 含 transport → 组装后 argv 含 `--scope-transport` 且值为 canonical JSON；② 缺段 → argv 无该参数（byte-compat 向量）；③ 拒绝路径（TAMPERED/EXPIRED/REVOKED）→ 零注入 | run.py post-verify 注入点 |
| R4 | `tests/test_target_transport_schema.py` | ① transport_profile 合法 id → target 通过；② 未注册 id / 非 str → `target_invalid`；③ 与 network_egress=false 组合 → `target_invalid`；④ 注册表 id 重复 → 加载期 fail-closed | run.py validate_target 增量分支 + 注册表加载器 |
| R5 | `tests/test_harness_transport_enforcement.py` | ① 模板外路径 → 零 socket 连接（socket 守卫）+ events.jsonl 出现 `transport.path_denied`/`PATH_NOT_IN_SCOPE`；② 命中模板 → 正常放行且事件记录展开路径；③ method 不在白名单 → 拒；④ DVAA profile 断言 body 用 `message` 字段（R2GE2-03 回归守卫） | harness 预检钩子 |
| R6 | `tests/test_harness_backcompat.py` | 无 transport_profile 的既有 target + 无 transport 段的既有 scope：AIVP/DVAA harness 事件序列与 argv 与改动前快照逐字节一致 | 全部（回归守卫） |

预估 ≥40 用例；全量套件经 `scripts/run_full_suite.py` 单发验证（G5 基线 1371 → 预期 1371+新增）；三闸（generate_index --check / generate_arch_docs --check / lint_arch_refs）+ CI 四 job 绿后 rebase merge。

## 8. 实施工单化 checklist（拍板后立项用）

1. **W1（红）**：R1+R2 测试先行，一笔提交（含 §10 拍板结论落本提案 v1.1）；
2. **W2（绿）**：scope.py transport 分支 + transport_path.py，一笔提交；
3. **W3（红/绿）**：R3+R4（run.py 注入 + validate_target 增量 + 注册表加载器）；
4. **W4（红/绿）**：R5+R6（harness 预检 + 双 harness 接线 + 回归快照向量）；
5. **W5（收口）**：`config/transport_profiles.yaml` 注册 4 个既有事实 profile（aivp 两 profile + dvaa + openai 示例）；generate_index/generate_arch_docs 重跑（AGENTS.md config 42→43）；三闸 + 全量 + CI；收口 PR + bookkeeping；
6. **W6（试点，可选）**：对 AIVP 以新机制重签 scope 跑 1 个 smoke run（模板命中 + path_denied 反例各 1），证据入 `.planning/spike/`。

## 9. 兼容性、回滚与风险

- **兼容**：全部增量均为「可选段/可选字段」；旧 scope、旧 target、旧 harness 任意组合行为不变（R6 守卫）；
- **回滚**：重签不含 transport 段的 scope 即回到旧授权面；配置回滚 = target 删除 transport_profile 字段；代码回滚按常规 revert（无数据迁移）；
- **风险与对策**：① 白名单过宽（签 `["{a}","{b}","{c}","{d}","{e}","{f}","{g}","{h}"]` 全变量 8 段 ≡ 授权任意路径）→ 治理对策：签发规程要求模板至少含 1 个字面量段 + 变量段占比 ≤1/2（写入签发 checklist，机器校验为 W1 测试项）；② harness 读 target 文件引入新解析面 → target 文件已被 run.py schema 校验过一层，且 profile id 是受限字符集字符串，攻击面增量可忽略；③ 两 harness 共享模块的 import 路径脆弱 → W4 以快照测试钉住。

## 10. 红线决策点（2026-12-23 AskUserQuestion 拍板 · 决策 115 · 三项全部采纳 A）

| # | 决策 | 选项 | 结论 |
|---|---|---|---|
| ① | scope 段形态 | A. `transport` dict（templates+methods 合段）｜B. 顶层扁平 `allowed_path_templates`（methods 走 profile） | **A（拍板）**——与方法同签，授权面一次成形；与 autonomy 段风格一致 |
| ② | 缺省语义 | A. scope 缺 transport 段 = 旧内建路径放行（准入阶梯先例）｜B. 缺段 = 动态路径全禁 | **A（拍板）**——零破坏兼容；签发规程在治理层补强（新签 scope 一律带段） |
| ③ | 执行点 | A. harness 发起前预检（本提案）｜B. glue 层统一代理所有出网 HTTP | **A（拍板）**——零新增 glue 面，V1 边集不变；B 不排除将来另立 ADR |
