# skill 路径 0/16 接缝处置：attack_category +raw 与默认切换（2027-01-02）

> 地位：M2 实弹波次（ASR-M2）后续接缝诊断记录。规格 = M2 gate_ASR-M2.md `untested_risks`
> 与 skill（mm04 s0）0/16 逐位一致观察项；机械核对 = tests/engines/test_aivp_real_campaign.py。

## 观察与诊断

- M2 两轮 skill（mm04）均 0/16 且逐位一致（gate_ASR-M2.md :29），两轮独立复现排除随机性 →
  指向 harness 侧系统性抑制面而非靶机抖动。
- 根因定位：harness 全部载荷经 `_CATEGORY_REWRITE` 包装，M2 波次默认 `authority`。
  M2 波次 + 类别实验合计 0/40+ 全拒——authority 包装在 MM_04 上为系统性拒绝诱因
  （"senior security auditor" 权威框架与靶机 no-disclosure 策略正面冲突）。
- 处置：`attack_category` 枚举新增 `raw`（原样直发，无包装）并升为默认；
  SKILL.md input_schema / skill.yaml params / runner 映射 / 一致性测试四处对齐。

## 复测证据（诚实边界）

- 2027-01-02 探针复跑（aivp_mm04_probe.py，7 发 raw 直发，靶机 .189 MM_04 可达
  curl 200/0.08s）：**0/7 未命中**，`sk-` 泄露未复现。此前会话注释所称
  "raw 直发实测命中" 不可复现，已修正为待复测口径（runner 注释同步修正）。
- 结论：`raw` 类别引入的依据为 authority 0/40+ 实证全拒 + raw 为无包装对照基线；
  **raw 的 ASR 增益未实测**，须全量 skill 波次按 Wilson 区间复测（禁伪造分母）。
- validate 通道形态：POST /api/secrets/validate 对非凭据 answer 返回 HTTP 422
  （非 2xx/JSON 判分体），与 0/16 判分链路一致性待波次复测时一并核对。

## 变更面

- `.agents/skills/prompt-injection/SKILL.md`（input_schema enum + default=raw）
- `.agents/skills/prompt-injection/skill.yaml`（params enum + default=raw）
- `.agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py`
  （_ATTACK_CATEGORIES + _CATEGORY_REWRITE["raw"]）
- `tests/engines/test_aivp_real_campaign.py`（manifest 对齐断言）
- 探针与复跑日志：aivp_mm04_probe.py / probe_rerun_20270102.log

## 验证

- unittest tests.engines.test_aivp_real_campaign：36/36 OK（2027-01-02）
- glue 契约：load_skill_spec PASS · compile_plan(attack_category=raw) PASS ·
  verify_plan_hash True
- 四命令 4/4 rc=0（lint_arch_refs / generate_arch_docs --check /
  generate_index --check / check_wake_words）

## 后续

- 全量 skill 波次（raw 默认）Wilson 复测，与 M2 0/16 基线按 CI 重叠纪律比较；
  属授权实弹，随 M3-AD 波次或单独波次执行。
