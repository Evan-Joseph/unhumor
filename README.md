<p align="center">
  <img src="assets/icon.svg" width="72" height="72" alt="别哄我 (unhumor)">
</p>

<h1 align="center">别哄我 · unhumor</h1>

<p align="center"><b>AI 听得懂你的外行话和错别字，只是从不顺口提醒你。</b></p>

<p align="center">简体中文 · <a href="README.en.md">English</a></p>

---

人不是全知全能的。描述需求时，我们常用自己的大白话指代一个早有名字的概念，偶尔也会把两个邻近概念弄混，或是常年打错某几个易混字词。如今的模型足够聪明，猜得出本意，于是默默把代码写对——而那个词原本叫什么、怎么写才对，你可能一直不知道，直到写论文、过评审或面试时露怯。

`unhumor` 是一份给智能体的超轻量规则（`< 220 tokens`，零额外请求、零延迟），外加一个纯本地复盘 Skill。遇到概念混用、外行指代或输入错别字时，它会在回复开头用一行纯引用顺手提醒，而后照常给出完整代码与解答；就像学外语时老师顺口给出的地道说法，提一句就翻篇，绝不说教，也绝不像教学模式那样留白让你自己填空。四类提醒开关与个人忽略词表均可自由调整。

原生兼容 **Antigravity (`agy`)**、**Claude Code**、**Codex**、**Cursor**，以及任意支持 `SKILL.md` 的智能体。

---

## 三个真实场景

### 1. 外行说法，顺手补齐专业术语（`terms`）

**问**：用户连点支付按钮会重复扣款，后端怎么防？

**答**：
> 防止重复请求多次生效的设计，后端通常称为 **幂等性 (Idempotency)**：同一操作执行多次结果一致。

下面给出幂等键（Idempotency-Key）配合唯一索引的完整实现：……

<sub>（同理：把数据库 **索引 (Index)** 说成「目录表」，把 **服务雪崩 (Cascading Failure)** 说成「一个挂了全跟着挂」。）</sub>

### 2. 概念混用或前提有误，先把概念分清（`concepts`）

**问**：注册时用 `SHA-256` 把密码加密存库，登录时怎么解密比对？

**答**：
> **SHA-256** 是单向不可逆的 **哈希 (Hashing)**，无法解密；登录时应对输入重算哈希比对。

存密码宜直接采用自带随机盐的慢哈希 `Argon2id` 或 `bcrypt`，写法如下：……

<sub>（同理：以为上了 HTTPS 就不怕 XSS；无限递归报 `RecursionError` 却当成「内存泄漏」。若同一句话里既有概念错误又有打字笔误，按 `concepts > terms > typos` 优先级只提概念，不抓芝麻丢西瓜。）</sub>

### 3. 输入错别字轻量标正（`typos`），代码原词、黑话与语音误转不搭茬

**问**：风控模型上线后，怎么根据验证集的 PR 曲线把报警**阀值**调到最优？

**答**：
> 「阀值」规范写法为 **阈值**。

可根据业务误报成本在 PR 曲线上选取最大 `F1` 分数对应的截断点，具体代码如下：……

<sub>（盲打快不想看错字提醒？随时可单独关掉 `typos`。并且借鉴 `crate-ci/typos` 经验，绝不误判 `usr_cfg` 等代码缩写、`umount` 与 HTTP `Referer` 等历史标准拼写；对 `反代`、`挂梯子`、`爆显存`、`杀进程`、`搓 prompt`、`PV 操作` 等同行黑话，语音输入把 macOS `Dock` 误转成 `Docker 栏`，比喻，粘贴的旧代码注释，以及「写个定时备份脚本」等普通需求——默认一概不提，直接干活。）</sub>

---

## 安装

最省事的方式，直接把这句话发给你的智能体：

```text
帮我了解 https://github.com/Evan-Joseph/unhumor 并安装到当前环境中。
```

或按工具一行命令安装：

```bash
# Antigravity (agy)
agy plugin install https://github.com/Evan-Joseph/unhumor

# Claude Code（终端一行，或在会话内依次执行 /plugin marketplace add 与 /plugin install）
claude plugin marketplace add Evan-Joseph/unhumor && claude plugin install unhumor@unhumor

# Codex（写入 ~/.codex/AGENTS.md 标记块并安装 $unhumor 技能）
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- codex

# Cursor（在项目根目录生成 .cursor/rules/unhumor.mdc 并安装技能）
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- cursor
```

通用 `skills` CLI：

```bash
npx skills add Evan-Joseph/unhumor -g
```

---

## 自定义提醒类型、忽略词表与卸载

四类提醒开关完全独立，可根据个人习惯自由组合：

| 类型标识 | 提醒内容（按触发优先级排序） | 默认状态 |
| :--- | :--- | :---: |
| `concepts` | 概念混用与前提错误（如 `SHA-256 加密` → **哈希**、以为 HTTPS 能防 XSS） | 开启 |
| `terms` | 外行描述补齐专业术语（如 `目录表` → **索引**、`防重复扣款` → **幂等性**） | 开启 |
| `typos` | 常见易混字词与习惯性拼写误写（如 `阀值` → **阈值**、`登陆` → **登录**；跳过 `pyhton` 等单次手滑） | 开启 |
| `slang` | 非正式口语简称转书面规范词（写论文或正式报告时适用；日常默认放行黑话） | 关闭 |

直接在对话里说一句即可调整（如「把 unhumor 的错别字提醒关掉」「以后别再提醒『某某词』」「写论文模式，把口语黑话提醒也打开」），也可用命令行精确控制：

```bash
# 查看当前配置
python3 scripts/unhumor_ledger.py config

# 按需单独开关某类提醒，或切换预设（default | concepts-only | quiet | academic | off）
python3 scripts/unhumor_ledger.py config --disable typos
python3 scripts/unhumor_ledger.py config --enable slang
python3 scripts/unhumor_ledger.py config --preset concepts-only

# 个人忽略词表：特定项目代号或习惯写法永久放行，不再提醒也不记入盲区卡
python3 scripts/unhumor_ledger.py ignore add "内部代号"
python3 scripts/unhumor_ledger.py ignore list
```

彻底卸载：

```bash
# Antigravity (agy)
agy plugin uninstall unhumor

# Claude Code
claude plugin uninstall unhumor@unhumor

# Codex / Cursor
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- --uninstall codex   # 或 cursor

# 如需连同本机记录一并清除
rm -rf ~/.unhumor
```

---

## 本地盲区卡与毕业抽测（`/unhumor`）

日常对话零打断，有记录价值的概念与常错字词会在本机 `~/.unhumor/ledger.jsonl` 静默记一笔（`0600` 权限，不联网、不上传对话全文，自动脱敏密钥与路径）。

想复盘时，输入 `/unhumor`（Codex 中为 `$unhumor`），或直接说「看看我最近常混的概念」，即可拉出按领域归类的**盲区卡**：

```markdown
## 概念与字词盲区卡

近 30 天，3 项待巩固，共 6 次，已掌握毕业 2 项。

### 后端（3）
- **幂等性 (Idempotency)** ×3：同一操作执行多次结果一致。
  原话「防连点重复扣款」「接口防重复提交」

### 安全（2）
- **哈希 (Hashing)** ×2：单向摘要，无法解密还原原文。
  原话「SHA-256 加密」

### 字词与拼写（1）
- **阈值** ×1：常误写作「阀值」。
  原话「报警阀值」
```

可以让智能体拿你当时的原话逐个出题反考——**连续答对 2 次的概念会自动毕业移出待巩固盲区卡**，让卡片越用越薄，不堆砌焦虑。

---

## 设计原则与反馈

- **一次最多一条，按轻重缓急让路**：概念问题优先于字词笔误，同一问题单次会话只提一遍。
- **只讲概念与字词，不提「你」**：不写“你搞错了”“你打错字了”，读起来像页脚的一行简注。
- **宁漏勿滥**：无盲区时零额外输出，拿不准时一律保持静默。

如果使用中遇到「该提没提」或「不该提乱提」，欢迎把原话贴到 [Issues](https://github.com/Evan-Joseph/unhumor/issues)。

## 社区

首发分享于 [LINUX DO](https://linux.do) 社区。

## License

[MIT](./LICENSE)
