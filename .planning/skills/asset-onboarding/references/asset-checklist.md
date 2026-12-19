# asset-onboarding 资产接入清单

> 规则唯一出处：方案 §3.2/§3.4/§3.6/§6.2/§7.3/§8.1；本文件只做核对提示。

## 一、扩展类型判定

| 资产 | 接入要求 | 关键约束 |
|---|---|---|
| 新攻击技能（已知攻击面） | 1 配置 + 1 映射（S-EX-3） | 目录名=frontmatter name=引用名；发布面小写 snake_case；`.agents/skills/<name>/SKILL.md` |
| 新攻击技能（跨攻击面） | 追加 §3.2 执行策略决策 | 先走 p4-change，不先改实现 |
| 新执行引擎 | `config/engines.yaml` 注册 | runtime 三态 `venv/system/docker`；schema_version 递增迁移（R9）；依赖锁 `config/engines/<id>.lock` |
| 载荷资产 | D13 三件套 | 冻结核心 + 声明式变体 + 哈希门禁 V16；provenance 必填；禁 `latest` |
| 框架映射 | `rules/framework-mapping.yaml` | `source_url`/`verified_at`/快照哈希；记录 ATLAS release |

## 二、载荷三件套（§3.6/D13）

- `assets/payloads/*.txt`：冻结核心，逐字节固定；`.gitattributes` `* -text`
- `core_manifest.json`：sha256（64 位小写）/ bytes / kind / variant_allowed；加载复核，漂移 fail-closed
- `variants.yaml`：仅 prefix/suffix/params；append-only 禁删既有 id；provenance 必填（source_run_id / evidence_ref / verified_at / status / sample_count）
- V16 三负例：篡改核心 / 覆盖固定措辞 / 未知参数 → 全阻断
- 六哈希入 evidence.py：core_id / core_sha256 / variant_id / variant_sha256 / rendered_sha256 / params_hash

## 三、接入自检命令

```powershell
python scripts/generate_index.py --write
python scripts/generate_index.py --check
.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -v
# G1 残留 grep 按 ci.yml static-checks 同口径执行
```

## 四、红线

- 不改 `AGENTS.md` 生成区；不建旧 `skills/` 目录；不引入 `skill.manifest.yaml` 双权威。
- 不绕 `glue/run.py`；V14 语法只存于 `intent_to_cli.yaml` 与 `engines.yaml` 的 `cli_template`。
- 共享文件改动前先登记占用（总控 §九 9.4）；不建方案外文件。
