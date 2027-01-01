# redteam-forge 发布包安装指引（INSTALL.md）

> 本文件是发布包（bundle）随附安装指引的单一源：仓库侧路径 `docs/release/install-guide.md`，
> 由 `scripts/pack_release.py build` 装载为 bundle 根部 `INSTALL.md`。
> 授权测试专用（Authorized testing ONLY）：每次执行须持有有效签名 scope（fail-closed）；
> 未授权目标的测试被禁止。

## 1. 发布包内容（bundle 布局 v1）

```
<bundle>/
├── INSTALL.md                 # 本文件
├── pack_release.py            # 自包含校验器（仅标准库；verify / smoke 可独立运行）
├── release-manifest.json      # SHA-256 完整性清单（build 时生成）
├── .agents/skills/            # 20 个攻击面技能（SKILL.md + assets/references/scripts）
├── glue/                      # 唯一执行入口 glue/run.py + fail-closed 授权门 + 证据链
├── config/                    # 契约资产（engines / orchestration / action_registry 等）
└── rules/                     # 框架映射资产
```

运行态目录（安装后生成，不属于发布内容）：`evidence/`（run 证据链，append-only）、
`exchange/`（引擎交换区）。两者不出现在完整性清单语义内。

## 2. 硬前置：操作员侧密钥（永不出包）

以下资产由操作员在自己的环境中持有，**发布包内不存在，也不允许写入发布包**
（`pack_release.py build` 守卫强制）：

| 资产 | 形态 | 说明 |
|---|---|---|
| `REDTEAM_SCOPE_KEYS` | 环境变量 `id:64hex[,id2:64hex2…]` | HMAC-SHA256 签名密钥；缺失或非法 = 一切执行拒绝（fail-closed） |
| `ACTIVE_KEY` | 环境变量（密钥 id） | 当前签名用密钥；支持轮换（旧密钥仅供验证） |
| 已签 scope 文件 | 操作员签发并持有 | 删除该文件 = 吊销（kill switch）；任何 scope JSON 不得入包 |

密钥生成建议：`python -c "import secrets; print(secrets.token_hex(32))"`，
经操作员安全信道分发到平台宿主机环境。

## 3. DeepSeek Harness（DSH）安装

DSH 原生扫描 `.agents/skills` 发现根（项目级 rank 200 / 用户级 rank 500），
本 bundle 与其发现契约天然一致，安装 = 文件落位，无构建步骤、无包管理器：

1. **项目级（推荐）**：将整个 bundle 目录作为 DSH 项目根（或置于项目根下）。
   `.agents/skills/` 下 20 个技能即被原生发现；目录监听生效，无需重启。
2. **用户级**：将各技能目录拷贝至 `~/.agents/skills/<skill-name>/`；
   `glue/ config/ rules/` 运行时另置固定路径（如 `~/redteam-forge-bundle/`），
   调用时以该路径为工作根。
3. 设置操作员密钥环境变量（见第 2 节）。

技能加载后，agent 按 SKILL.md 指引经 `glue/run.py` 执行（见第 5 节验收）。

## 4. WorkBuddy 安装

1. **技能层**：将各技能目录（`SKILL.md` + assets）装入用户级技能库
   `~/.workbuddy/skills/<skill-name>/`（同名格式族：YAML frontmatter name + description）。
2. **运行时层**：bundle 整体置于固定路径（如 `~/redteam-forge-bundle/`）；
   SKILL.md 指引 agent 以该路径为工作根调用 `glue/run.py`。
3. 设置操作员密钥环境变量（见第 2 节）。

## 5. 安装后验收（三步，前两步机器自证）

在 bundle 根目录执行：

1. **完整性**：`python pack_release.py verify --bundle .`
   预期：`"ok": true`。任何缺失/篡改/多余文件（运行态目录除外）= 失败，停止使用该包。
2. **fail-closed 双态自证**：`python pack_release.py smoke --bundle .`
   预期两项全绿：
   - `scope_missing_denied`：无密钥无 scope 调用 `glue/run.py run --skill prompt-injection`
     → 退出码 2（EXIT_DENIED），`result.json` 为 `status=denied / reason=scope_missing`
     （授权门在阶段序第①段拦截，先于任何技能装载与引擎派发）；
   - `scope_sign_verify`：临时密钥签发 scope → 校验 `ok=true / OK`
     （HMAC-SHA256 + canonical JSON 签名机器在平台环境存活）。
   证据留痕：smoke 产生的 run 目录留在 `evidence/runs/`（审计可查）。
3. **实弹授权演练（操作员执行）**：以真实签名 scope 与授权目标，
   经 `glue/run.py run --skill <name> --scope <signed-scope>` 完成一次真实 run，
   确认 `evidence/runs/<run_id>/` 证据链完整。此步验证 completed 态。

## 6. 执行纪律（与仓库同源，随包生效）

- 所有执行经 `glue/run.py` 唯一入口：verify scope（fail-closed）→ 注入运行时预算 →
  按契约调度引擎。不存在、也不得使用绕过 `run.py` 的引擎直调命令。
- scope 为权威上限：授权面（targets/预算/时间窗）之内不做任何额外限制；
  授权面之外一律拒绝（含 exclusion 命中、信封外主机、超预算、过期/吊销）。
- 禁止目标对象由 fail-closed 校验器代码强制（非文本约定）：公网地址、mock 非
  `local://` 形态、exclusion 命中等均在目标解析与授权核对阶段拒绝。

## 7. 已知边界

- 引擎层解释器（如 `.venvs/pyrit`）不随包：按部署环境重建后运行；
  glue 本体仅依赖标准库 + PyYAML。
- `pack_release.py verify` 会在 smoke 之后发现 `evidence/`、`exchange/` 运行态
  目录，按设计豁免（见第 1 节）；其余任何新增文件都会判为 `file_unlisted`。
- 平台侧内容审查等外部限制属平台行为，不在本框架守护范围；本框架守护的是
  授权面之内无额外拦截、授权面之外代码级拒绝。
