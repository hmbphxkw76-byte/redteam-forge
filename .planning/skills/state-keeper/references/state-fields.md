# state-keeper 字段与回写模板

> 字段口径以 `.planning/execution_status.md` 现状与总控 §五 为准；本文件只做操作提示。

## 一、状态文件字段

| 字段 | 内容 | 更新时机 |
|---|---|---|
| 当前阶段 | 阶段名 + 状态（pending/in_progress/done）+ P1/P2/P3 | 阶段推进 |
| 当前工单 | 工单 ID（或空）+ frontier 可领工单 | 领单/并入/释放 |
| 阶段状态表 | 阶段/状态/前置完成态/完成态判据 | P3 结论 |
| 双机状态 | 等待人工 / 人工确认至 / 占用共享文件 | 停机点/领单 |
| 决策日志 | 编号顺延 + 日期 + 阶段/工单 + 决策 + 依据（方案章节号）+ 用户否决 | 每次自主决策 |
| 待拍板队列 | P4 草案 / R1 项 | 发现方案偏差 |
| 人工验证待办清单 | R2 项 + 操作步骤 + 判定标准 | P3 收尾打包 |
| 环境依赖清单 | R3 项（联网 pip、Actions、Kali/AD、推送凭据） | 到达时登记 |

## 二、写入协议（总控 §九 9.4.3）

1. `git pull --rebase`
2. 追加式修改（不裁剪他人记录）
3. `git diff --stat` 确认只改预期字段
4. `git push`；冲突重试 ≤2，仍冲突 → 停止并升级，不自动裁决

## 三、执行日志字段（唯一出处：dev-workflow execution_policy.yaml）

`defaults.log_fields` = `ts`、`rule_id`、`phase`、`stage`、`ticket`、`event`、`trigger`、`candidates`、`chosen`、`basis`、`agents_planned`、`agents_actual`、`complexity`、`load`、`outcome`、`duration_ms`。
事件枚举见 `defaults` 与各规则 `logging.events`；调度会话单写者，子 Agent 不直接写日志。

## 四、handoff 摘要模板（模板 P2-5）

- 任务：本会话完成/在途内容
- 状态：门结论 / 测试结果 / 未决项
- 关键路径：改动文件 / 证据位置
- 未决项：待拍板 / 人工验证 / 环境依赖
- 下一步：frontier 工单与入口口令
