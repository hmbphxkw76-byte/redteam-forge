# 05: 5 新增攻击 skill 落地

**What to build:** 5 个新增 skill 的 SKILL.md 按各自执行策略落地：infrastructure-attack-surface（manual，LLM03/ATT&CK Enterprise/ATLAS）、ad-domain-attack（路径 B system 态引擎调用流程 + 非 Kali 降级 manual 引导，ATT&CK Enterprise）、mcp-attack（spike 待验证状态，OWASP MCP Top 10）、agentic-attack（路径 A 多轮自适应，OWASP Agentic ASI01–10）、multimodal-attack（路径 A 多模态，OWASP LLM01 延伸，PyRIT 多模态 prompts）。

**Blocked by:** None（can start immediately）

**Status:** ready-for-agent

**方案依据（章节号）:** §6.2 五新增口径｜§3.2 执行策略矩阵｜§12.2 实战模式/§12.3 实战基线（实现期唯一引用处）｜M37 multimodal｜§9 D 行边界（映射与引擎注册不在本工单）｜QA-08/09
**生产组件（§7.1 树行）:** `.agents/skills/` 5 新增目录（T2 行）
**完成态判据:** 5 目录就位；frontmatter surface_type ∈ 四值枚举（R5）；执行策略表述与 §3.2 逐条一致；技术基线引用 §12.3 对应行

- [ ] 5 个 SKILL.md 就位，frontmatter 三者一致
- [ ] infrastructure-attack-surface：execution: manual 声明 + "人工执行、证据人工附证"表述（§3.2）
- [ ] ad-domain-attack：system 态引擎调用流程（netexec/impacket/nmap）+ 非 Kali 降级引导（ADR-005/D12）
- [ ] mcp-attack：spike 待验证状态声明（D6）；agentic-attack：多轮自适应 + ASI 映射锚点；multimodal-attack：多模态基线（§12.3）
- [ ] 全部含 surface_type 与执行策略标注（供索引引用，§6.1）
