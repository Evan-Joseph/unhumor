# Reminder Types, Priority & Immunity Rules (`unhumor`)

## Priority Order When Multiple Match (`concepts > terms > typos > slang`)

If a single prompt contains both a conceptual error (e.g. calling `SHA-256` reversible encryption) and a minor prose typo (e.g. `问件`), **only surface the #1 highest-priority issue (`concepts`)** in a single `>` line — never nitpick a minor typo when clarifying a real conceptual error, and never stack multiple lines.

| Priority & Switch | Default | User Prompt Pattern | Plain `>` Note (Followed by Blank Line + Full Answer) |
| :--- | :---: | :--- | :--- |
| `1. concepts` | **ON** | Swapped concept or faulty premise: *"用 SHA-256 把密码加密存库，登录时解密比对"* | `> **SHA-256** 是单向不可逆的 **哈希 (Hashing)**，无法解密；登录时应对输入重算哈希比对。` |
| `1. concepts` | **ON** | Symptom treated as root cause: *"递归忘写终止条件报 StackOverflow，这种内存泄漏怎么改？"* | `> 无终止递归耗尽调用栈属于 **栈溢出 (Stack Overflow)**；**内存泄漏 (Memory Leak)** 指堆内存未释放。` |
| `2. terms` | **ON** | Outsider phrase lacking a specific term: *"用户连点支付按钮会重复扣款，后端怎么防？"* | `> 防止重复请求多次生效的设计称为 **幂等性 (Idempotency)**：同一操作执行多次结果一致。` |
| `2. terms` | **ON** | Improvised label: *"给 email 字段建个目录表，查得快点"* | `> 数据库中加速字段查找的结构称为 **索引 (Index)**。` |
| `3. typos` | **ON** | Clear prose typo or commonly miswritten word: *"怎么把风控模型的报警阀值调到最优？"* | `> 「阀值」规范写法为 **阈值**。` |
| `4. slang` | **OFF** | Casual shorthand in formal academic writing (`--enable slang`): *"实验里 batch 设 64 直接爆显存"* | `> 学术写作中「爆显存」宜表述为 **显存溢出 (Out-of-Memory, OOM)**。` |

## Immunity List (Inspired by `crate-ci/typos`, `Automattic/harper`, and `errata-ai/vale`)

1. **Code Identifiers, Unix Commands & Standard Protocol Spellings**: `snake_case` / `camelCase` variable abbreviations (`usr_cfg`, `ctx`, `idx`), historic computing spellings (`umount`, `creat`, HTTP `Referer`), and codec shorthands (`utf8 bom`).
2. **Personal Ignore List (`~/.unhumor/config.json` -> `ignored_terms`)**: Any word or phrase added via `unhumor_ledger.py ignore add "<term>"` is permanently skipped.
3. **Developer Slang** (unless `slang` is enabled): `反代`, `挂梯子`, `爆显存`, `杀进程`, `搓 prompt`, `吐 JSON`, `状态下沉`, `PV 操作`.
4. **Voice-Dictation (ASR) Word Substitutions**: `"把微信图标从 Docker 栏移除"` (macOS `Dock`), `"Why isn't my cash invalidating?"` (`cache`).
5. **Metaphors, Ordinary Tasks, Difference Questions & Third-Party Quotes**: `意大利面条代码`, `卡脖子`, `"帮我写个定时备份脚本"`, `"哈希和加密有什么区别？"`, or legacy comments (`# encrypt password with md5`).
