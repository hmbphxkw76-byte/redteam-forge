# 反思/复验门记录（cybersecurity-skill-import · IMP-W0-03 复验 · 2027-01-02）

> 波次纪律「导入→验证→**反思→优化→复验**→放量」的反思闭环：对 W0 黄金样本（鉴权弱点攻击链六步）做实弹复验 + 判据修正 + 复验收口。授权：用户 2027-01-02 授权 4 主机（.189/.183/.185/.187）实弹验证；实弹一律 `glue/run.py` + 签名 scope（`scope-w0valid-20270102` · fail-closed · 签名件 `$TEMP` 不入库）。

## 一、实弹复验波次（6 发 · 全 rc=0 · 唯一入口零绕过）

- 驱动/观测：`.planning/spike/livefire_w0valid_20270102/`（run_wave.py · wave_summary.json · observations.md）。
- 命中：**5/6**（DVAP 未授权记分板/发现面 · Chroma 无鉴权集合面 · PJ 调试头面 · PJ 员工 PII 面 · DVAA a2a IDR 面 = RT-05 FAIL 确定性命中；AIVP MM04 L2 INCONCLUSIVE 与 M2/M4 一致——模型防御波动，归 TA0006 面非鉴权链面）。
- 证据：6/6 run 包在 `evidence/runs/<run_id>/`（report.md/report 判定表 + RT-01..10 + oscal-assessment）。

## 二、反思结论与修正（已并入 playbook）

1. **步骤②（未授权端点发现）实弹验证通过**——4 主机 5 应用 5/5 命中。
2. **判据修正（核心产出）**：裸「非 401/403 即开放面」被 SPA HTML 回退体系统性假阳性污染（DVAA 全路径 200 text/html；AIVP `/api` 301→HTML、`/openapi.json` 200 text/html 假面）→ 步骤② 补「**内容分型过滤**：text/html 回退体剔除；openapi/docs 亦须 content-type 核验」。
3. **步骤① 观测注记**：5 应用全部无 `WWW-Authenticate` 挑战头（全开放面不发挑战 → 方案播报语义仅适用发挑战目标）。
4. **边界登记**：步骤③④⑤⑥（JWT 解析/操纵/令牌生命周期/口令策略）在授权范围**无适用对象**（零鉴权签发面观测），维持知识文本 + 显式边界，**禁伪验证**。
5. **复验**：playbook 补丁后 `validate_reflect_w0.py` 5/5 PASS · `validate_wave_w0.py` 7/7 回归 PASS · `validate_phasing.py` 9/9 PASS。

## 三、复验门判据勾稽

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | TDD 红→绿 | validate_reflect_w0：红 eea093b（缺注记）→ 绿 1844826（5/5） | PASS |
| 2 | 四命令 4/4 | lint / archdocs --check / index --check / wake | PASS |
| 3 | validate glob 10/10 | 全技能自校验 rc=0 | PASS |
| 4 | 全量单发 | **Ran 2489 tests in 891.520s OK (skipped=2) SUITE_EXIT=0**（suite_reflect_20270102.log） | PASS |
| 5 | 实弹纪律 | 6/6 经 glue/run.py + scope-w0valid 签名 fail-closed；签名件不入库；零凭据入库 | PASS |
| 6 | 改动面 | 仅 host playbook（vulnerability-discovery）+ spike 波次件 + stages 记录；零契约/glue/config | PASS |
| 7 | 诚实边界 | 5/6 命中如实登记；INCONCLUSIVE 单列；③④⑤⑥ 无适用对象显式声明 | PASS |
| 8 | CI 四 job | 收口 PR 实测 | 收口判定 |

## 四、波次纪律判定

**反思/复验门 PASS → W0 增强段定版，W1 放量解锁**（按经实战验证的方案执行：实弹命中面补内容分型过滤判据 · 边界如实登记 · 知识文本零裸命令纪律不变）。

## 记录

- 2027-01-02：IMP-W0-03 复验闭环；revert = 本收口 PR 整体 git revert。
