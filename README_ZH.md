# research-collab-skill (`v0.2`)

[English](./README.md) | **简体中文**

面向 **Antigravity**、**Claude Code**、**Codex CLI** 与 **Cursor** 的**反僵化（Anti-Ossification）**科研与硬核工程交付对齐技能包及多平台插件。

在论文定稿、硕博学位论文统稿、答辩 PPT 与硬核系统工程复盘的**临门一脚（交付冻结期）**，AI 助手极易发生质量坍塌——根源并非零散的措辞瑕疵，而是 AI“沉没成本打工视角”与人类审稿人/答辩评委/架构面试官“冷眼主权视角”之间的 **5 大结构性错位**：

| 错位维度 | AI 默认的“沉没成本漂移” | `v0.2` 跨战线母法则（`U1–U5`）与双重门禁 |
|---|---|---|
| **1. 注意力权重** | 把内部流水线暗号（`Box-mean`、`Stage 2`、`canary_v3`）漏进正文，反复粘贴防御性定语，跳过零成本强基线 | **`U1` 一次封存、强基线地图与 10 秒自明**（`workshop_jargon_leak`、`stage_direction_colon_label`、`Q1`） |
| **2. 精度与数字** | 粗网格报个位数 `km`、单轮峰值报四位小数 `ms`、单句塞入 15+ 零租金配置数字、混淆相对 `%` 与百分点 `pp` | **`U2` 误差匹配一步修约与推论付租**（Ehrenberg / SAMPL / GUM 计量锚点、`percent_vs_percentage_point_confusion`、`Q2`） |
| **3. 句子主语** | 让 `图 3`、`表 2`、检验统计量或 `.py` 脚本名霸占主语槽位，缺乏次生演化闭环 | **`U3` 领域实体施事主语与三步因果微闭环**（`carrier_or_script_as_subject`、`Q3`） |
| **4. 归因逻辑** | 把静态占比小等同于因果无关，或把既有批处理摊销打包进 `11×` 稻草人提速且不做同源实时查重 | **`U4` 定相触发 vs 幅值放大与 Amdahl 逐级去泡沫拆解**（`pseudo_certainty_overclaim`、`chinese_prose_unary_nx`、`Q4`） |
| **5. 人类主权** | 直接倾倒 20 页碎片提纲、改稿左右极端摇摆、事后四舍五入凑过线、隐瞒小样本或短序列退化区间 | **`U5` 主权交接叙事桥（`Appendix A–C`）、双速防钟摆与负向透明**（`ppt_zh` OOXML 门禁、`Q5`） |

---

## Before → 确定性门禁诊断 → After

### 1. AI 原生态汇报草稿（`Before`）

```markdown
在 `Stage2_canary_v3` 压测中，表 1 与 `bench_driver.py` 脚本表明：我们全球首创的无锁批量队列闭环赋能了存储网关，写入尾延迟下降 -68.412%（单轮最快 3.1045 ms，错误率 -0.00%），实现 8.5× 颠覆性提速，同时小键命中率仅下降 2.80%（94.20% → 91.40%，四舍五入达 3% 容忍线并通过验收）！
```

### 2. 纯标准库确定性门禁拦截（`manuscript_audit.py --profile showcase_zh --strict`）

```text
[FAIL] workshop_jargon_leak                   'Stage2_canary_v3'（内部灰度/工坊代号泄漏至交付正文）
[WARN] carrier_or_script_as_subject           '表 1 与 `bench_driver.py` 脚本表明'（图表与脚本抢占句子主语）
[FAIL] pseudo_certainty_overclaim             '全球首创'、'颠覆性'（未经同源实时检索核验的排他性浮夸词）
[FAIL] banned_domain_calque                   '闭环赋能'（最长优先自动机单次精准拦截互联网黑话）
[FAIL] double_negative_direction              '下降 -68.412%'（下行方向动词叠加负号造成双重否定）
[WARN] spurious_subgrid_precision             '-68.412%'、'3.1045 ms'（超出多轮稳态负载方差的伪精度）
[FAIL] negative_zero                          '-0.00%'（带符号负零）
[WARN] chinese_prose_unary_nx                 '8.5×'（缺失显式公平基线锚点的孤立倍率）
[FAIL] percent_vs_percentage_point_confusion  '下降 2.80%'（94.20% -> 91.40% 实为 2.80 个百分点，相对降幅为 2.97%）
[FAIL] post_hoc_gate_rounding                 '四舍五入达'（事后修约凑过事前冻结质量门限）
```

### 3. 对齐后交付成品（`After` — `FAIL=0, WARN=0` 且通过 `Q1–Q5` 冷眼红队）

```markdown
标准操作系统页缓存配合固定周期刷盘（零改造强基线）可摊薄磁盘吞吐开销，但无法在断电边界提供单请求持久化确认。逐请求互斥锁排队与独立 `fdatasync` 调用在 16–64 路并发写入时耗尽提交槽位，构成网关 P99 尾延迟的主导瓶颈（表 1）。

按 Amdahl 定律逐级拆解：相对逐请求同步刷盘公平基线（P99 为 26.4–28.1 ms），双缓冲组提交平摊磁盘 I/O 贡献 `4.60×`（降至 5.8–6.1 ms），无锁环形槽位交接进一步消除唤醒锁竞争，相对组提交基线的边际提速为 `1.85×`（降至 3.1–3.3 ms）。在单路稀疏写入下，0.5 ms 凑批窗口使中位延迟反升 0.4 ms，故保留直通旁路；同期评估的自适应淘汰策略因小键命中率下降 2.8 个百分点（94.2% → 91.4%），超出预设 2.0 个百分点冻结质量门限而未予合入。
```

> **学术论文与学位论文同源对照**：参见 [`evals/blind_replay/REPLAY-02.json`](./evals/blind_replay/REPLAY-02.json)，完整展示 `manuscript_zh` 如何一次性拦截粗网格上的单千米亚网格伪精度与二维漏单位、负数逆序区间、重抽样离散 $p$ 值下界、$N < 100$ 小样本小数百分比（SAMPL 准则）、正文列表/粗体/`【】` 讲义横幅，以及提前剧透后续章节未发表结论等典型顽疾。

---

## 仓库架构（零第三方运行时依赖，纯 Python `>= 3.10` 标准库）

```text
research-collab-skill/
├── .github/workflows/ci.yml            # 秒级纯标准库 CI（pytest + check_public_tree.py）
├── plugin.json                         # Agent Plugins 1.0.0 清单（同步提供 .claude-plugin/ 与 .cursor-plugin/）
├── README.md / README_ZH.md            # 中英双语主页与 Before -> Audit -> After 实战对照
├── skills/research-collab/
│   ├── SKILL.md                        # <220 行核心协议（U1-U5 母法则 + 四阶段弹性路由）
│   ├── manifest.yaml                   # 四维按需加载清单（学科轨道 x 交付载体 x 作用域 x 阶段）
│   ├── presets/                        # 去行话双轨预设包（自动兼容旧版预设别名）
│   │   ├── stem-research-and-thesis.yaml
│   │   └── engineering-project-showcase.yaml
│   ├── references/                     # 渐进式披露协议文档（单文件严格 <10 KB）
│   │   ├── onboarding-and-tasting.md   # 无感目录嗅探、最多三问初始化与真数据 A/B 试味
│   │   ├── handover-and-redteam.md     # 主权交接叙事桥（Appendix A-C）、倒序扫描与 Q1-Q5 冷眼红队
│   │   └── anti-ossification-memory.md # Style DNA 蒸馏、8 步修辞动作 RAG 与经验教训晋升退役机制
│   └── scripts/                        # 纯标准库确定性 CLI 门禁（默认落盘 JSON，零上下文污染）
│       ├── exemplar_rag.py             # 文风基因提取、跨语种 8 步修辞检索与 SHA-256 经验代谢管理
│       └── manuscript_audit.py         # 4 级作用域 x 6+1 载体数学/排版/引用 1:1、双遍 AST 与 OOXML PPTX 门禁
├── evals/                              # 100% 脱敏双轨基准评测集
│   ├── golden_counterexamples/         # 10 组黄金反例（EVAL-S01..S05 学术轨，EVAL-E01..E05 工程轨）
│   ├── positive_controls/              # 8 组零误报边界阳性对照（PC-01..PC-08）
│   └── blind_replay/                   # 双轨 Stage 4 全流程盲测回放（REPLAY-01..REPLAY-02）
└── tools/
    ├── check_public_tree.py            # 开源洁净度扫描器（个人敏感正则物理隔离于仓外加载）
    └── install_symlinks.sh             # 四大 Agent 平台零拷贝软链安装脚本
```

---

## 一键软链安装

直接将技能软链接至本地 Agent 目录，后续拉取或修改规则原位即时生效、零文件拷贝：

```bash
bash tools/install_symlinks.sh --antigravity   # ~/.gemini/config/skills/research-collab
bash tools/install_symlinks.sh --claude        # ~/.claude/skills/research-collab
bash tools/install_symlinks.sh --codex         # ~/.agents/skills/research-collab
bash tools/install_symlinks.sh --cursor        # ~/.cursor/skills/research-collab
bash tools/install_symlinks.sh --all           # 一键挂载全部四个平台
```

---

## 四阶段弹性工作流（拒绝“一刀切”僵化审校）

1. **Stage 0 — 零疲劳入场（`onboarding`）**：优先静默读取 `.research-collab/profile.yaml` 或嗅探工作区特征；仅在新项目语义不明时最多提问 3 道单选题。
2. **Stage 1 — 自由探索（`explore`）**：在 `STATE.md`、`LOG.md`、`NOTE.md` 及探索脚本上**彻底静默一切文风黑名单**，只守住伪影边界检查、零成本强基线校准、留出集交叉验证与 10 秒主可观测量自明。
3. **Stage 2 — 穿透核查与主权交接桥（`verify_handover`）**：改稿或铺开 PPT/README 前，先锁死现有草稿 `2–3` 处优势不回摆，并交付大白话**主权交接叙事桥**（正文连续推演 + `Appendix A` 软肋/退化区间 + `Appendix B` 未过冻结门禁死胡同账本 + `Appendix C` 跨载体同步清单）获人类签收。
4. **Stage 3 & 4 — 单样板试味、确定性多载体门禁与冷眼红队（`prototype` / `draft_rebuttal`）**：先交 1 张代表图或 1 页样板幻灯片获签收；定稿前执行**从末段向首段的倒序回扫**，跑通 `manuscript_audit.py`（`0 FAIL`），最后派发**零历史上下文只读子代理**完成 `Q1–Q5` 冷眼红队与排他性声明实时检索证伪。

---

## 确定性 CLI 快速上手

```bash
# 1. 从 3-8 篇标杆论文或代表技术报告蒸馏 <3 KB style_dna.md、术语白名单与 8 步修辞切片
python3 skills/research-collab/scripts/exemplar_rag.py ingest \
  --input-dir .research-collab/exemplars \
  --output-dir .research-collab

# 2. 按“修辞动作（move）”而非主题词检索范例（跨语种安全，强制注入事实隔离声明）
python3 skills/research-collab/scripts/exemplar_rag.py query \
  --store .research-collab/exemplar_slices.jsonl \
  --move ablation_decomposition \
  --limit 3 \
  --output .research-collab/retrieved_slices.json

# 3. 经验教训固化进代码规则后立即退役（"Promote-and-Retire"，防止提示词不断膨胀僵化）
python3 skills/research-collab/scripts/exemplar_rag.py lesson-retire \
  --lessons .research-collab/lessons.jsonl \
  --id L-001 \
  --superseded-by percent_vs_percentage_point_confusion

# 4. 针对中文论文/大论文、补充材料、英文 LaTeX、工程复盘/README、绘图脚本或 .pptx 执行门禁审计
python3 skills/research-collab/scripts/manuscript_audit.py \
  --profile manuscript_zh \
  --scope pack \
  --preset stem-research-and-thesis \
  --target path/to/chapter.md \
  --output .research-collab/audit_report.json \
  --strict
```

### 支持的 `--scope` 作用域与 `--profile` 交付载体
- **四级作用域（`--scope`）**：`auto`（默认，自动解析最长路径子域）、`global`（仅启用 100% 跨学科普适数学/排版/物理不变量）、`pack`（启用学术轨 Pack A 或工程轨 Pack B 术语自动机与结构契约）、`project` / `<subscope>`（叠加工作区 `.research-collab/profile.yaml` 定制规则）。
- **七种载体模式（`--profile`）**：
  - `manuscript_zh`：中文期刊论文 / 硕博学位论文正文章节（兼容双语稿内的英文 `Abstract` 智能切句、带重音字母学者姓氏 `1:1` 引用闭环及行内公式括号引用解析）。
  - `si_zh`：补充材料 / 附录（保留全量数学、计量与引用门禁，放宽诊断列表与多列表格限制）。
  - `manuscript_en_tex`：英文 LaTeX 手稿（花括号平衡校验、`\cite*` 与 `.bib`/`\bibitem` 双向 `1:1` 闭合、图表主语诊断）。
  - `showcase_zh` / `resume_brief`：硬核工程架构评审、旗舰开源 `README`、技术答辩文档与高密度简历要点（`resume_brief` 强制单条仅限首词粗体锚点且单条数字 `<= 6`）。
  - `plot_py`：双遍纯 AST Python 绘图脚本审计（穿透追踪 `self.attr`、`dict.get()` 与循环解包动态 `f-string`，精准识别单轴 `ax.xaxis/yaxis.grid(True)` 与双轴裸 `grid()`）。
  - `ppt_zh`：纯标准库 OOXML `.pptx` 与 Markdown 讲稿审计（按 `presentation.xml` 真实放映顺序解析、单句/单条要点数字密度门禁、`<a:srcRect>` 裁剪校准位图 `>0.2%` 拉伸变形拦截、标题嵌 `p` 值拦截、两位小数百分比拦截、客套话与目标期刊/版面费泄漏拦截）。

---

## 本地测试与开源洁净度验证

```bash
pytest
python3 tools/check_public_tree.py
```

## 开源许可

MIT License。详见 [LICENSE](./LICENSE) 与 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
