# stages/cybersecurity-skill-import（产物层 · 门禁与工单产物落点）

> 需求 = `cybersecurity-skill-import`（见 `../requirements/cybersecurity-skill-import/` 四件套）；本目录承载波次过程产物（门禁记录 / phasing / admission / 核对器 / 复用确认表），收口后随需求迁 `archive/topics/cybersecurity-skill-import/`。

| 产物 | 落点 | 承载工单 |
|---|---|---|
| 语料基线快照（126 项 · v5 拍板） | `candidate_final_snapshot.md` | IMP-S0-02 |
| 复用优先确认表 | `reuse_confirmation.md` | IMP-W0-01 |
| 分期表 + 核对器 | `candidate_import_phasing.yaml` · `validate_phasing.py` | IMP-W0-02 |
| 黄金样本 admission 条目 | `admission_report.yaml` | IMP-W0-03 |
| 门禁记录 | `gate_PILOT_*.md` 起，随波次追加 | 各 Gate-* |
| 核对器（过程产物，禁入 CI 通道） | `validate_wave*.py` | 各波次 |

## 记录

- 2027-01-02：S0 落点就位（IMP-S0-02）；语料快照自 `.workbuddy/scan/candidate-final-20270102.md` 迁入。
