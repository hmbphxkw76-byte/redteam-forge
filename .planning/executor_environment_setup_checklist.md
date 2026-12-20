# 执行机环境预置清单（需求级总控 v1.2 §九 · 配套）

> 定位：编排层配套文档，不属方案事实源（§0.2）。适用机型 = 授权测试网络内的第二台电脑（执行机）；规划机（本机）无需执行本清单。双机协议内容以需求级总控 v1.2 §九（`.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md`，ARCH-SSOT-001 P3 起顶层总控已归档）为准。
> **前置确认（§九 9.2 安全基线）**：执行机必须位于**授权测试环境网络内**。阶段 B 的 mock 场景无真实攻击流量，但阶段 D/E 的 Kali/AD system 态实跑受物理边界约束（方案 §10 风险登记簿）。

## 一、系统基线

1. Windows 10/11 或 Linux；**关闭自动睡眠/休眠**（电源设置：接通电源时永不睡眠）；磁盘余量 ≥10 GB。
2. Python 3.11+（阶段 B 建仓内 `.venvs/pyrit` 所需，ADR-004）。
3. Git ≥2.40；时钟自动同步开启（commit 与证据链时间戳一致性）。

## 二、仓库与凭据

1. `git clone https://github.com/hmbphxkw76-byte/redteam-forge.git`（跟踪 main）。
2. git 身份配置为执行机专用（如 `forge-executor@<机器名>`），双机提交轨迹在历史中可区分。
3. **最小权限 PAT**（GitHub → Settings → Developer settings → Fine-grained tokens）：
   - Repository access：仅 `redteam-forge`；
   - Permissions：Contents = Read and write（push/PR 最小集）+ Metadata = Read（默认强制）；不勾选 Administration/Workflows 等其余权限；
   - 有效期 ≤90 天，到期前规划机提醒轮换；
   - 存入系统凭据管理器（`git config credential.helper manager`），禁止明文落盘。

## 三、执行器载体（二选一）

- 选项 A（推荐）：安装 WorkBuddy 并登录，以**定时自动化**触发续跑会话（见四）。
- 选项 B：任意可无人值守运行的 agent CLI，需能读取 `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md`（需求级总控 v1.2，§九 已自包含）协议并按提示词续跑。

## 四、自动触发（§九 9.2）

1. 轮询逻辑（建议每 30–60 分钟）：
   - `git pull --ff-only origin main`（冲突即退出留痕，不自动 rebase——冲突属 9.4 升级情形）；
   - 读 `.planning/execution_status.md`：仅当 `等待人工 = 否` 且存在未完成工单时，启动新会话执行提示词 **"继续执行 LLM 安全优化总控"**；否则退出不动作。
2. Windows 任务计划程序示例配置（WorkBuddy 自动化等价）：
   - 触发器：每 30 分钟；条件：仅接通电源时运行，"唤醒计算机运行此任务"= 关；
   - 操作：启动执行器会话，工作目录 = repo 根。
3. 单会话约束：工单数上限 ≤3；会话收尾按总控 §五写回 handoff。

## 五、R3 环境依赖（到达对应阶段时一次性提供）

| 阶段 | 依赖 | 动作 |
|---|---|---|
| B | 联网 pip（`pyrit==1.2.1` 仅装仓内 `.venvs/pyrit`） | 首次续跑会话自动执行；失败按 R3 挂起登记 |
| B/F | GitHub Actions 可用（ci.yml） | 公共仓库默认可用；私有仓库确认 Actions 已开启 |
| D/E | Kali 工具链（netexec/impacket/nmap，system 态） | 执行机须在授权测试网络内；工具版本快照进 env_locks（§5.5） |
| 全程 | 推送凭据 | 见二-3（最小权限 PAT） |

## 六、预置成功验证

1. 手动触发一次轮询：状态文件 `等待人工 = 否`、阶段 B pending → 会话应启动并读取总控/状态文件；
2. `git log --oneline -3` 确认拉取正常；执行机首笔 commit 使用专用身份；
3. 规划机侧在 GitHub 网页确认分支保护仍生效（Settings → Branches：禁 force-push/禁删除）。

## 七、边界与禁区

- 执行机不做：方案级改判（R1 → 待拍板队列）、人工验证清单执行（R2 → 规划机）、凭据共享给第三方工具。
- 分支保护 ③（CI 必检 + up-to-date）为既有配置不变（主方案期已启用，需求总控 9.3 口径；规划机经 gh api 维护）。
- 工件流程：ticket10 起新工单走 `auto/<阶段>-<工单号>` 分支 + PR + CI 必检自动合并（9.3）；编排层 `.planning/` bookkeeping 走 main 直推 + 9.4 单写者协议（pull --rebase → 改 → push）。
- 推送三方式轮询（ssh/gh/git，每种至多一次）照用户级硬约定执行；全败登记转 GitHub Desktop 人工兜底。
