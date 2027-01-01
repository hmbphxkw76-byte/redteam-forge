# migration_rebuild_runbook.md — 系统重装 / repo 迁移 / Kali 跨平台重建手册

> version: 0.1.0 | 2026-12-31 | 范围: 环境重建 / 依赖矩阵 / 推送链 / 平台差异
> 定位: 机械可执行的重建程序；**零凭据**（红线：凭据不入库——本文件只承载步骤
> 与目标状态，密钥/token 一律现场生成或手工备份，永不写入任何库内文件）。
> 证据基线: 2026-12-31 只读审计（venv 逐个 pip freeze 实测 + blob CRLF 分布实测
> + CI 四 job ubuntu 重建实证；审计留痕见当日工作日志）。

## 〇、适用场景与总览

- **场景 A**: Windows 系统重装后恢复开发。
- **场景 B**: repo 迁移到另一台机器（换机/换路径）。
- **场景 C**: Kali Linux 上继续开发（跨平台）。

三步总览：**① 备份不可重建资产（§一）→ ② clone + 重建依赖（§二）→ ③ 重建推送链（§三）→ ④ 核验清单（§五）**。跨平台差异见 §四。

## 一、备份台账（不可重建资产 · 迁移前手工备份）

| 资产 | 路径 | 内容 | 处置 |
|---|---|---|---|
| scope 签名密钥 | `config/scope_keys.env` | scope 签名 HMAC 密钥（gitignored） | **必须备份**；`config/scope_keys.example.env` 为结构模板（已入库），密钥本体仅存本表路径 |
| 签名 scope 产物 | 仓库内 `*.signed.json` | 含 HMAC signature 的签名 scope（gitignored） | 必须备份 |
| 真实靶场工作目录 | `e04_work/` | 真实靶场工作/证据留档 + Kali 证据镜像（gitignored） | 必须备份 |
| 本地证据留档 | `evidence/runs/*`、`evidence/campaigns/*`、`evidence/quarantine/*` | 运行证据/隔离区（gitignored） | 按需备份（历史证据链价值判断归用户） |
| agent 工作区数据 | `.workbuddy/` | 会话数据/分片日志（gitignored） | 按需备份 |

**可确定性重建（无需备份）**：`.venvs/`（§二）、`.wheelhouse/`（pip wheel 温化，决策 165 机制）、`exchange/`（运行面）、`.screenshots/`、`tests/fixtures/golden_samples/mechanisms/*`（运行时确定性生成，`MANIFEST.sha256` 钉版清单已入库复核）。

## 二、依赖重建矩阵（结论：无需根 requirements.txt）

仓库依赖清单机制 = **`config/constraints.txt` 唯一安装基线 + `config/engines/*.lock` 逐 venv 锁 + `scripts/verify_install_closure.py` 闭包机械校验**，经 CI 四 job 于 ubuntu/Python 3.13 从 constraints.txt 重建全绿实证。新增根 requirements.txt 会制造双 SSOT，禁止。

**基线重建（场景 A/B/C 通用）**：

```bash
python -m venv .venvs/pyrit
# 解释器路径按平台取其一：Windows .venvs/pyrit/Scripts/python.exe · POSIX .venvs/pyrit/bin/python
.venvs/pyrit/Scripts/python.exe -m pip install -r config/constraints.txt   # POSIX 用 bin/python
.venvs/pyrit/Scripts/python.exe -m pip freeze | grep -qx 'pyrit==1.3.0'    # QA-B-05 钉版核验
```

`config/constraints.txt` 基线 = `pyrit==1.3.0` + `PyYAML==6.0.5` 精确等式锁；Python 基线 3.13.13+；升级仅走 ADR-004 变更控制流程。

**10 venv × lock 对照**（`config/engines/*.lock`，`config/engines.yaml` `install_spec` 逐一指向）：

| venv | lock | 第三方依赖 | 重建方式 |
|---|---|---|---|
| `.venvs/pyrit` | `pyrit.lock` | pyrit 闭包（constraints.txt 安装） | 上方基线重建；lock 为 Windows freeze 快照**仅审计**（决策 179：含 pywin32，不作 Linux 安装输入） |
| `.venvs/mcp_harness` | `mcp_harness.lock` | `mcp==2.3.0` | venv 后按 lock 头部重建口径安装 |
| `.venvs/report_export` | `report_export.lock` | `reportlab==5.2.0` + `py7zr==1.1.4` | 同上；两库均纯 Python，跨平台安全 |
| `.venvs/agent_harness` 等 5 个 | 各自 `.lock` | **零外部依赖（纯 stdlib）** | `python -m venv .venvs/<name>` 即完成 |
| `.venvs/ad_system(.real)` | `ad_system*.lock` | 系统态引擎 | `glue/engines.py` `ensure_venv` 首跑自动创建（自愈） |

闭包校验：`python scripts/verify_install_closure.py`；遗漏的 harness venv 首跑经 `ensure_venv` 自愈（`with_pip=True` + 解释器探针）。

**Kali 注记**：确认 `python3-venv` 在位；pyrit 传递依赖中 `av`/`pyodbc`/`aioodbc` 触发时需 apt 系统库（libav / unixODBC）——CI 未触发的引擎路径按需补装，基线安装路径已由 CI 实证无系统库依赖。

## 三、推送链重建（SSH → gh → git 轮询降级）

**目标状态表**（重建后逐项核验）：

| 通道 | 目标状态 |
|---|---|
| SSH 直推 | remote 仅 `origin = git@github.com:hmbphxkw76-byte/redteam-forge.git`（SSH URL）；密钥类型 ed25519 |
| gh CLI | 登录账号 `hmbphxkw76-byte`；token scopes `repo, gist, read:org`；git operations protocol = https |
| git HTTPS | 全局 credential helper 对 `github.com` 与 `gist.github.com` = `gh auth git-credential`（`gh auth login` 自动写入；首行空 helper 覆盖系统默认属预期形态） |
| GitHub Desktop | 登录同一账号（独立凭据体系，GUI 手推备用通道） |

**轮询降级顺序（明文化）**：① SSH 直推（`git push origin ...`）失败 → ② gh 通道（`gh api` / gh 凭据助手 HTTPS push）→ ③ 纯 git HTTPS push（走 gh 凭据助手）。每一级失败判据 = 命令非零退出且输出含认证/网络类错误；逐级降级直至成功或全部失败停机报告。

**重建步骤**（新机零凭据起点）：

```bash
# 1. 全局身份
git config --global user.name  hmbphxkw76-byte
git config --global user.email hmbphxkw76@privaterelay.appleid.com

# 2. SSH（旧私钥可不迁移——新生成 + 公钥重登记 GitHub → Settings → SSH and GPG keys）
ssh-keygen -t ed25519 -C "redteam-forge-rebuild"
ssh -T git@github.com          # 预期: Hi hmbphxkw76-byte!

# 3. gh CLI（选 HTTPS 协议并认证 git credential helper）
gh auth login                   # 交互选: GitHub.com → HTTPS → Login with a web browser
gh auth status                  # 核验: 账号 / token scopes / protocol=https

# 4. credential helper 核验（gh auth login 自动写入）
git config --global --get-all credential.https://github.com.helper

# 5. GitHub Desktop: 登录同一账号（GUI 内操作）

# 6. 试推验证（空分支试推 → 删除）
git push origin HEAD:refs/heads/rebuild-probe && git push origin --delete rebuild-probe
```

红线重申：私钥/token 永不入库、不入本文档；`gh` token 由其 keyring 自管，不可亦无需备份。

## 四、跨平台约定与 EOL 基线

- **venv 解释器引用规范**：一律多候选（`Scripts/python.exe` → `bin/python` → `bin/python3`，与 `glue/engines.py` `_venv_python` 同构），必要时 `sys.executable` 兜底。机械守卫 = `tests/governance/test_venv_path_portability_guard.py`（tests 全树 AST 扫描，单候选 Windows 硬编码必拦）。
- **EOL 基线（.gitattributes）**：存量 blob 以 CRLF 为主（2026-12-31 实测 802 跟踪件中 787 含 CR），全量 renormalize 将产生 787 文件级 churn——故基线 = `* -text`：禁一切自动转换，Windows/Kali/CI 三面 checkout 均为 blob 原样字节（确定性一致，零存量扰动）。新增脚本类型显式钉版：`*.sh` LF、`*.bat/.cmd/.ps1` CRLF。冻结载荷 cores 与唯一跟踪 `.sh`（jailbreak-tester.sh）实测已 LF，不受影响。
- **既有 clone 合入基线后**：若出现 EOL 幻影 modified（历史 smudge 残留，`git diff --ignore-cr-at-eol` 为空即证），`git restore` 对应路径即可（字节 = blob，零内容变化）；**禁 `--hard` 全量**（防误伤本地未提交资产）。
- **Kali 实战注记**：Python/YAML 对 CRLF blob 容忍（CI ubuntu 同口径实证）；Git Bash `SSH_ASKPASS` 临时脚本按 R2-D/E 口径仓外创建、用完即删，不入库。

## 五、重建后核验清单（fail-closed · 全过才算重建完成）

1. `git status --porcelain` 干净且分支 `main`；
2. `.venvs/pyrit` 解释器 `pip freeze | grep -qx 'pyrit==1.3.0'`；
3. `python scripts/verify_install_closure.py` 闭包 PASS；
4. `.venvs/pyrit/.../python scripts/run_full_suite.py` 全量 EXIT_CODE = 0；
5. `gh auth status` 账号/scopes 正确 + `git push --dry-run` 通过；
6. `python scripts/generate_index.py --check` 与 `python scripts/check_wake_words.py` 静态门 PASS（CI 同口径）。
