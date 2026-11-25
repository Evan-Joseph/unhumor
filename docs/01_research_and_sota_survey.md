# 人机沟通顺手纠偏与概念对齐：跨学科理论、语法纠错工具与开源生态深度调研

- **项目名称**：**别哄我 (`unhumor`)** · `v0.1.0`
- **更新日期**：`2026-11-26`
- **核验基准**：学术文献均经 Crossref / OpenAlex / arXiv 一手元数据核实；开源标杆仓库均经 GitHub REST API 与源码实读验证；社区痛点采自 LinuxDO 与 Hacker News 一手讨论。

---

## 一、 核心痛点：为什么强模型与粗放提示词都解决不好“顺手长记性”？

结合 LinuxDO（如 `topic/3225794`、`topic/3230980`、`topic/3229511`）与 Hacker News（`item?id=48085616`、`item?id=48372997`）开发者真实反馈，当前人机日常协作存在三重结构性痛点：

1. **讨好型静默迁就导致“词汇退化与中介语石化”**：描述需求时，人常因不知道准确学名而用外行话绕弯（如把接口 **幂等性** 说成“防连点重复扣款”），或把邻近概念混为一谈（如把单向 **哈希** 说成“加密”），或常年打错易混字词（如把 **阈值** 写成“阀值”）。强推理模型完全听得懂本意，默默把代码写对，却绝口不提规范概念名——活干完了，人的认知盲区却在每次“沟通成功”中被反复固化。
2. **对抗式“反讨好提示词”劲太猛，伤及正常协作**：社区常见的“Devil's Advocate / 暴躁挑刺 / 严厉反驳”提示词（如 `FIGS` 硬对抗指令）将正常探讨也推向抬杠，令人难以长期日常挂载。
3. **朴素纠错指令沦为“抓字眼机器”**：直接在 System Prompt 写“请指出我的表述错误”，模型会对语音输入跨词误识（如 macOS `Dock` 被语音转成 `Docker 栏`）、同行日常黑话（`反代`、`爆显存`）乃至合法的 Unix 命令与协议拼写（如 `umount`、HTTP `Referer`、`usr_cfg`）胡乱纠正，且在既有严重概念错误又有小笔误时抓芝麻丢西瓜。

---

## 二、 跨学科认知与习得理论实证映射

| 学科领域 | 一手核验文献与 DOI | 核心实证结论 | 转化为 `unhumor` 的具体机制 |
| :--- | :--- | :--- | :--- |
| **二语习得：重铸显著度** | **Lyster & Ranta (1997)**, *SSLA*, `10.1017/s0272263197001034`；**Sheen (2006)**, *Language Teaching Research*, `10.1191/1362168806lr203oa` | 仅在正文中隐式换用正词极易被学习者忽略；**简短、局部、单焦点**的显式轻重铸吸收率最高。 | 回复首行独立 `>` 引用块（`<= 38` 汉字 / `<= 24` 英文词），单次最多只提 1 处，紧跟空行进入正文。 |
| **二语习得：偶发形式聚焦与石化防御** | **Selinker & Lamendella (1981)**, *SSLA*, `10.1017/s0272263100004186`；**Zyzik & Polio (2008)**, *Modern Language Journal*, `10.1111/j.1540-4781.2008.00686.x` | 当非标准表达能顺利达成沟通目的时，极易发生长期**石化（Fossilization）**；高阶课堂最自然有效的干预是在任务流中嵌入针对词汇与概念的偶发轻重铸。 | 在不打断代码交付的前提下，对「外行指代缺术语（`terms`）」与「常错字（`typos`）」做顺路标正。 |
| **认知心理学：去人身归因反驳效应** | **Kendeou & van den Broek (2007)**, `10.3758/bf03193491`；**Dersch, Renkl & Eitel (2022)**, *JCAL*, `10.1111/jcal.12671` | 原词与正词并置才能覆写旧图式；但带第二人称评判（“你搞错了”“你说的应该是”）会诱发羞耻与防御心理。 | 引用块内禁用 `你/您/you/your`，直接以概念或字词作主语，呈词典页脚批注质感。 |
| **记忆心理学：线索提取测试效应** | **Larsen, Butler & Roediger (2008)**, *Medical Education*, `10.1111/j.1365-2923.2008.03124.x`；**Li, Ou & Lee (2025)**, `10.1017/s0261444824000478` | 相比被动重读列表，基于线索的主动短答提取（Effortful Cued Recall）配合间隔反馈能显著增强长期记忆保持。 | `quiz` 子命令以用户当时的**原话**作为提问线索反考标准术语，答错项下次优先排前。 |
| **认知负荷：专长反转效应** | **Kalyuga & Renkl (2009)**, *Instructional Science*, `10.1007/s11251-009-9102-0`；**Nihalani et al. (2011)**, *J. Educ. Psych.*, `10.1037/a0025276` | 对学习者已掌握的知识继续施加冗余提示，反而会增加外在认知负荷并损害表现（Expertise Reversal Effect）。 | ① 单次会话同一概念只提一次；② `quiz` 连续答对 `2` 次自动标为**已掌握毕业（Graduated）**并移出待巩固盲区卡。 |
| **大模型对齐：反谄媚与误报权衡** | **Sharma et al. (ICLR 2024)**, `arXiv:2310.13548`；**Ibrahim et al. (2026, *Nature*)**, `10.1038/s41586-026-10410-0`；**Zhu et al. (2025)**, `arXiv:2504.11373` | 前沿模型默认指出用户错误前提的比例不足 `43%`，而粗放警示提示词在正常问题上会产生高达 `41%` 的误报率。 | 严格拆分独立提醒开关与豁免清单，锁定负样本 `0%` 误触发率。 |

---

## 三、 同类 AI 插件与经典语法/拼写工具工程对标

我们横向拆解了 Anthropic 官方教学风格插件、主流多宿主技能库及四款高星开发者拼写/文案检查器，吸收其成熟设计：

| 对标项目 | 定位与星标规模 | 核心长处与局限剖析 | `unhumor` 吸收的工程实践 |
| :--- | :--- | :--- | :--- |
| **Anthropic Official `explanatory-output-style` & `learning-output-style`** (`anthropics/claude-plugins-official`) | 官方 Claude Code 插件 | 验证了 `SessionStart` `additionalContext` 注入协议的官方稳定性；但 `Explanatory` 每段代码都输出多行 `★ Insight` 极耗 Token（官方 README 专门警告 Token 开销），`Learning` 则故意留白 `TODO` 要求用户自己补代码，拖慢赶工效率。 | 仅在用户提问确有盲区时才触发 1 行脚注，无盲区时 **0 额外输出 Token**，且 **100% 照常写完完整代码**，绝不留白卡进度。 |
| **[`crate-ci/typos`](https://github.com/crate-ci/typos)** | `4.2k★` 源码拼写检查标杆 | 靠极低误报率成为 Rust/Linux 社区标准：专门区分自然语言单词与 `snake_case` / `CamelCase` 代码标识符、十六进制串及历史约定拼写（如 `umount`、`Referer`）。 | 在规则中显式豁免代码变量缩写（`usr_cfg`）、Unix 命令（`umount`）与协议原词（`Referer`），杜绝外行式瞎改代码词。 |
| **[`Automattic/harper`](https://github.com/Automattic/harper)** | `18.0k★` 本地隐私语法检查 | 直击 Grammarly 云端上传隐私隐患与额外网络往返延迟痛点，强调纯本地运行与个人词表（Good-words list）。 | **顺路零延迟**（复用当次模型请求，零额外网络往返），账本 `100%` 纯本地 `0600` 存储，并内置 `ignore` 个人忽略词表。 |
| **[`errata-ai/vale`](https://github.com/errata-ai/vale)** & **[`huacnlee/autocorrect`](https://github.com/huacnlee/autocorrect)** | 工业级技术写作 Linter | Vale 通过 `error > warning > suggestion` 严重度分级与 `Vocab/accept.txt` 词表避免次要提示淹没核心错误；AutoCorrect 专注中英混排工程文本精准识别。 | 建立严格优先级 **`concepts > terms > typos > slang`**（同一句既有概念混用又有小错字时只提概念），支持 4 类提醒独立开关。 |
| **[`obra/superpowers`](https://github.com/obra/superpowers)** & **[`JuliusBrussee/caveman`](https://github.com/JuliusBrussee/caveman)** | `326k★` / `122k★` 多端 Agent 插件 | 多宿主清单覆盖全、支持一行安装与随时关闭开关；但重型工作流常驻 Token 偏高。 | 同时提供 `plugin.json`（Antigravity）、`.claude-plugin/`、`.codex-plugin/`、`.cursor-plugin/` 与 `install.sh`，常驻规则全部预设严格 `< 220 tokens`。 |
