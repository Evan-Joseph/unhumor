# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] - 2026-12-28

### Fixed
- **Ledger recording trigger**: Added a concise `Log hits via unhumor skill.` directive to the compiled rule so agents reliably persist shown notes to `~/.unhumor/ledger.jsonl` instead of skipping skill invocation.
- **Typo noise alignment**: Narrowed the `typos` rule to recurring confusable typos (e.g., `阀值` -> **阈值**, `登陆` -> **登录**, `recieve` -> **receive**) and explicitly exempted one-off keyboard slips (e.g., `pyhton`), aligning `rules/AGENTS.md` with `skills/unhumor/SKILL.md` while keeping all presets strictly under 220 BPE tokens.

### Changed
- Bumped plugin manifests across Antigravity, Claude Code, Codex, and Cursor to `0.1.1`.
- Aligned `README.md`, `README.en.md`, and `skills/unhumor/SKILL.md` examples with the updated `typos` policy.

## [0.1.0] - 2026-11-26

### Added
- Initial release of **别哄我 (`unhumor`)** with `< 220` token peer alignment rules, configurable reminder switches (`concepts`, `terms`, `typos`, `slang`), personal ignore list, local `0600` blindspot ledger (`digest`), and cued-recall mastery quiz (`quiz`).
- Multi-host plugin manifests and `install.sh` for Antigravity, Claude Code, Codex, and Cursor.
