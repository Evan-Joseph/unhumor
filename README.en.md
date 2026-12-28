<p align="center">
  <img src="assets/icon.svg" width="72" height="72" alt="unhumor">
</p>

<h1 align="center">unhumor · 别哄我</h1>

<p align="center"><b>Your AI understands your hand-wavy phrasing and typos just fine. It just never gives you the heads-up.</b></p>

<p align="center"><a href="README.md">简体中文</a> · English</p>

---

Nobody knows every technical term, and everyone has blindspots or recurring misspellings. Modern models are smart enough to infer what we meant and quietly write working code — which gets today's ticket done, while leaving the gap untouched until it surfaces in a paper, design doc, or interview.

`unhumor` (*别哄我*, roughly "stop humoring me") is an ultra-light rule (`< 220 tokens`, zero extra API calls, zero latency) plus an optional local review skill for coding agents. When your prompt uses an outsider description for a named concept, mixes up two mechanisms, or contains clear prose misspellings, the agent opens with a single plain `>` footnote and then delivers the complete solution — never lecturing, and never leaving `TODO` blanks that slow you down. Every reminder type and your personal ignore list are independently configurable.

Works natively with **Antigravity (`agy`)**、**Claude Code**、**Codex**、**Cursor**, and any `SKILL.md`-compatible agent.

---

## Three Examples

### 1. Puts a canonical name to an outsider description (`terms`)

**Prompt**: Users double-click the pay button and get charged twice. How do I block that on the backend?

**Reply**:
> Making repeated requests take effect only once is called **Idempotency**; the standard mechanism is an idempotency key.

Here is the middleware implementation using an `Idempotency-Key` header and a unique constraint: ...

### 2. Clarifies swapped concepts or faulty premises (`concepts`)

**Prompt**: Encrypt user passwords with `SHA-256` on signup and decrypt them at login to compare.

**Reply**:
> **SHA-256** is one-way **Hashing**, not reversible encryption; verify logins by hashing the input again.

For passwords, use a salted slow hash (`Argon2id` or `bcrypt`) instead of raw `SHA-256`: ...

<sub>(If a prompt has both a conceptual mix-up and a minor typo, `unhumor` follows `concepts > terms > typos` priority and surfaces only the conceptual note.)</sub>

### 3. Lightly notes confusable typos (`typos`) while skipping fat-finger slips, code identifiers, slang, and voice-ASR

**Prompt**: How do I configure `seperate` retry queues so we don't `recieve` duplicate events?

**Reply**:
> Spelling: `seperate` -> **separate**, `recieve` -> **receive**.

Split the queues by idempotency key and configure consumer deduplication as follows: ...

<sub>(Fast typist who wants zero typo notes? Disable `typos` anytime. Inspired by `crate-ci/typos` and `harper`, `unhumor` skips obvious one-off keyboard slips like `pyhton`, code identifiers like `usr_cfg`, standard Unix/HTTP spellings like `umount` or `Referer`, developer slang like `rev proxy` or `it OOM'd`, voice-dictation swaps like `Dock` -> `Docker` or `cache` -> `cash`, metaphors, pasted logs/comments, or ordinary asks like "write a nightly backup script".)</sub>

---

## Installation

Easiest way — paste this into your agent:

```text
Read https://github.com/Evan-Joseph/unhumor and install it into my current setup.
```

Or install from the terminal in one line:

```bash
# Antigravity (agy)
agy plugin install https://github.com/Evan-Joseph/unhumor

# Claude Code
claude plugin marketplace add Evan-Joseph/unhumor && claude plugin install unhumor@unhumor

# Codex
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- codex

# Cursor (in project root)
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- cursor
```

Universal `SKILL.md` CLI:

```bash
npx skills add Evan-Joseph/unhumor -g
```

---

## Customize Reminder Types, Personal Ignore List & Uninstall

| Type (Priority Order) | What it checks | Default |
| :--- | :--- | :---: |
| `concepts` | Swapped concepts or faulty premises (`SHA-256` encryption -> **Hashing**, HTTPS vs. XSS) | ON |
| `terms` | Outsider descriptions missing a canonical term ("stop double charges" -> **Idempotency**) | ON |
| `typos` | Recurring confusable typos and misspellings (`recieve` -> **receive**, `阀值` -> **阈值**; skips one-off fat-finger slips like `pyhton`) | ON |
| `slang` | Casual shorthand in formal/academic writing (`it OOM'd` -> **Out-of-Memory**) | OFF |

Adjust in plain words (*"turn off unhumor typo notes"*, *"never flag 'myword' again"*) or via CLI:

```bash
# Toggle individual reminder types or presets (default | concepts-only | quiet | academic | off)
python3 scripts/unhumor_ledger.py config
python3 scripts/unhumor_ledger.py config --disable typos
python3 scripts/unhumor_ledger.py config --enable slang
python3 scripts/unhumor_ledger.py config --preset concepts-only

# Personal ignore / good-words list
python3 scripts/unhumor_ledger.py ignore add "myterm"
python3 scripts/unhumor_ledger.py ignore list
```

Uninstall cleanly:

```bash
agy plugin uninstall unhumor                              # Antigravity
claude plugin uninstall unhumor@unhumor                   # Claude Code
curl -fsSL https://raw.githubusercontent.com/Evan-Joseph/unhumor/main/install.sh | sh -s -- --uninstall codex
rm -rf ~/.unhumor                                         # Optional: remove local ledger
```

---

## Review & Graduate Your Blindspots (`/unhumor`)

Notes are quietly saved locally to `~/.unhumor/ledger.jsonl` (`0600` permissions, zero network calls, automatic secret/path redaction). Run `/unhumor` (`$unhumor` in Codex) to view your grouped Markdown card or quiz yourself from your own original phrasing — **answering an item right twice in a row automatically graduates it off your active card**:

```bash
python3 scripts/unhumor_ledger.py digest --lang en
python3 scripts/unhumor_ledger.py digest --no-typos
python3 scripts/unhumor_ledger.py quiz
```

## Principles & Feedback

- **At most one note per reply**, prioritized by `concepts > terms > typos > slang`, and at most once per conversation.
- **Talk about the concept or word, never about "you"** — reads like a crisp footnote, never a lecture.
- **Precision over recall** — zero extra output when your prompt is clean; silent whenever in doubt.

Misfires (false positives or missed blindspots) are super welcome in [Issues](https://github.com/Evan-Joseph/unhumor/issues).

## Community

Shared with the [LINUX DO](https://linux.do) developer community.

## License

[MIT](./LICENSE)
