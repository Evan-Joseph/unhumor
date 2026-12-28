---
name: unhumor
description: "Record concept and word notes to `~/.unhumor/ledger.jsonl`, display a grouped Markdown blindspot card with mastery graduation (`digest`), run cued-recall quizzes (`quiz`), manage the personal ignore list (`ignore`), and toggle active reminder types (`terms`, `concepts`, `typos`, `slang`) via `config`."
---

# Unhumor (`unhumor`)

`rules/AGENTS.md` governs when to open a reply with a 1-line plain `>` note (strictly `concepts > terms > typos > slang` priority, max 1 note per reply). Use this skill when:
1. A `>` note was just shown — silently record it (skip one-off keyboard transpositions like `pyhton`);
2. The user invokes `/unhumor` (`$unhumor` in Codex) or asks to review recent blindspots — run `digest` and display the Markdown card;
3. The user asks for a quiz — test one active item at a time using their own original wording (`quiz --next --json`), wait for their answer, then mark `ok` (2 consecutive `ok`s graduate the item!) or `miss`;
4. The user adjusts reminder types (e.g. "关掉错别字提醒", "只看概念纠偏") or says "以后别再提醒 XX 这个词" — run `config` or `ignore add`.

## Configurable Reminder Types & Priority (`concepts > terms > typos > slang`)

- `concepts` (default **ON**, highest priority): swapped concepts or faulty premises (`SHA-256 加密` -> **哈希**, HTTPS vs. XSS).
- `terms` (default **ON**): outsider descriptions missing a canonical term (`目录表` -> **索引**, `防重复扣款` -> **幂等性**).
- `typos` (default **ON**): confusable prose typos and recurring misspellings (`阀值` -> **阈值**, `特正值` -> **特征值**, `登陆` -> **登录**; skips one-off keyboard slips like `pyhton` and code identifiers like `usr_cfg`, `umount`, `Referer`).
- `slang` (default **OFF**): casual developer slang in formal/academic writing (`爆显存` -> **OOM**).

## Path Resolution

`<PLUGIN_ROOT>` is two directories above `skills/unhumor/SKILL.md` (or `${CLAUDE_PLUGIN_ROOT}` in Claude Code).

## Commands

```bash
# 1. Toggle reminder types or presets (default | concepts-only | quiet | academic | off)
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" config
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" config --disable typos
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" config --enable slang
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" config --preset concepts-only

# 2. Personal ignore / good-words list (never remind or record these words again)
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" ignore add "阀值" "目录表"
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" ignore remove "阀值"
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" ignore list

# 3. Silently record a shown note (automatically skips ignored terms, redacts secrets/paths)
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" record \
  --misused "防连点重复扣款" \
  --canonical-zh "幂等性" \
  --canonical-en "Idempotency" \
  --distinction "同一操作执行多次结果一致。" \
  --domain "backend" \
  --error-type "imprecise_naming"

# 4. Render the grouped Markdown blindspot card (graduated items hidden unless --include-mastered)
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" digest
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" digest --no-typos

# 5. Cued-recall quiz (2 consecutive 'ok' marks graduate the concept off the active card)
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" quiz --next --json
python3 "<PLUGIN_ROOT>/scripts/unhumor_ledger.py" quiz --mark "<concept_id>" --result ok   # ok | miss | master
```

## Guardrails

- Record silently in the background only when a `>` note was shown; skip obvious one-off fat-finger transpositions (`pyhton`, `josn`).
- Show `digest` Markdown output directly (no JSON dumps, no emojis).
- During a quiz, present only `cue` and `domain` first; wait for the user's answer before revealing the canonical term.
