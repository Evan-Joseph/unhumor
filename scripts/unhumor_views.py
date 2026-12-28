#!/usr/bin/env python3
"""Rule compiler, rule-file sync, Markdown digest card, and quiz helpers for unhumor."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import argparse
import os
from pathlib import Path
import re
from typing import Any

ALL_TYPES = ("terms", "concepts", "typos", "slang")
DEFAULT_TYPES = ("terms", "concepts", "typos")
PRESET_TYPES: dict[str, tuple[str, ...]] = {
    "default": ("terms", "concepts", "typos"),
    "balanced": ("terms", "concepts", "typos"),
    "on": ("terms", "concepts", "typos"),
    "concepts-only": ("terms", "concepts"),
    "quiet": ("concepts",),
    "academic": ("terms", "concepts", "typos", "slang"),
    "strict": ("terms", "concepts", "typos", "slang"),
    "off": (),
}
MARKER_BEGIN = "<!-- unhumor:begin -->"
MARKER_END = "<!-- unhumor:end -->"
MASTERY_STREAK = 2

DOMAIN_LABELS: dict[str, tuple[str, str]] = {
    "backend": ("后端", "Backend"),
    "security": ("安全", "Security"),
    "database": ("数据库", "Database"),
    "cs-systems": ("系统", "Systems"),
    "networking": ("网络", "Networking"),
    "frontend": ("前端", "Frontend"),
    "ai-ml": ("AI 与机器学习", "AI & ML"),
    "math": ("数学与统计", "Math & Stats"),
    "software-eng": ("软件工程", "Software Eng"),
    "devops": ("运维", "DevOps"),
    "writing": ("字词与拼写", "Spelling & Usage"),
    "general": ("通用", "General"),
}
DOMAIN_SYNONYMS = {
    "os": "cs-systems",
    "systems": "cs-systems",
    "network": "networking",
    "ai": "ai-ml",
    "ml": "ai-ml",
    "typos": "writing",
    "other": "general",
}


def parse_type_csv(raw: str) -> list[str]:
    items = [x.strip().lower() for x in raw.split(",") if x.strip()]
    unknown = [x for x in items if x not in ALL_TYPES]
    if unknown:
        raise ValueError(f"Unknown reminder type(s): {unknown}. Valid types: {ALL_TYPES}")
    return [t for t in ALL_TYPES if t in items]


def compile_rules_markdown(
    enabled_types: list[str] | tuple[str, ...], ignored_terms: list[str] | None = None
) -> str:
    active = [t for t in ALL_TYPES if t in enabled_types]
    if not active:
        return "# Unhumor\n\nUnhumor is `off`: never prepend alignment or typo blockquotes.\n"

    bullets: list[str] = []
    silent: list[str] = [
        "noted items",
        "valid terms/code (状态下沉, utf8 bom, usr_cfg, umount, Referer)",
        "voice swaps (Docker 栏->Dock, cash->cache)",
    ]

    if "concepts" in active:
        bullets.append("swaps B for A (哈希/加密) or assumes false premises (subset=superset, necessary=sufficient, symptom=cause)")

    if "terms" in active:
        bullets.append("uses outsider words lacking a concept (目录表->索引, 防重复扣款->幂等性; not flags)")
    else:
        silent.append("lay descriptions")

    if "typos" in active:
        bullets.append("has confusable typos (阀值->阈值, 特正值->特征值, 登陆->登录)")
        silent.append("fat-finger slips (pyhton)")
    else:
        silent.append("typos (阀值, 登陆)")

    if "slang" in active:
        bullets.append("uses casual slang in formal text (爆显存->OOM)")
    else:
        silent.append("slang (反代, 爆显存, 搓 prompt, PV)")

    silent.extend(["metaphors (面条)", "ordinary tasks", "diffs", "logs/quotes"])
    clean_ignored = [w.strip() for w in (ignored_terms or []) if w.strip()][:12]
    if clean_ignored:
        silent.append("ignored (" + ", ".join(clean_ignored) + ")")

    numbered = "\n".join(f"{idx}. {text};" for idx, text in enumerate(bullets, 1))
    return (
        "# Unhumor\n\n"
        "Prepend one `>` line ONLY when user's own prompt:\n"
        f"{numbered}\n\n"
        f"Never emit `>` for: {', '.join(silent)}. Unsure: silent.\n\n"
        "Format: top 1; ZERO 你/您/you/your in `>` (concept=subject); <=38 zh/24 en, plain `>`, "
        "no `[...]`/emoji, **标准名 (English)** (typos: x->**y**), blank line, answer. "
        "Log hits via unhumor skill.\n"
    )


def sync_installed_rule_files(rules_md: str, plugin_root: Path, sync_plugin_root: bool = False) -> list[str]:
    synced: list[str] = []
    if sync_plugin_root:
        plugin_rules = plugin_root / "rules" / "AGENTS.md"
        if plugin_rules.parent.exists():
            plugin_rules.write_text(rules_md, encoding="utf-8")
            synced.append(str(plugin_rules))
    codex_agents = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "AGENTS.md"
    if codex_agents.exists():
        txt = codex_agents.read_text(encoding="utf-8")
        if MARKER_BEGIN in txt and MARKER_END in txt:
            pattern = re.escape(MARKER_BEGIN) + r".*?" + re.escape(MARKER_END)
            block = f"{MARKER_BEGIN}\n{rules_md.rstrip()}\n{MARKER_END}"
            codex_agents.write_text(re.sub(pattern, block, txt, flags=re.S), encoding="utf-8")
            synced.append(str(codex_agents))
    cursor_mdc = Path.cwd() / ".cursor" / "rules" / "unhumor.mdc"
    if cursor_mdc.exists():
        header = "---\ndescription: Unhumor peer concept & typo alignment\nalwaysApply: true\n---\n\n"
        cursor_mdc.write_text(header + rules_md, encoding="utf-8")
        synced.append(str(cursor_mdc))
    return synced


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def normalize_key(text: str) -> str:
    lowered = re.sub(r"\s+", " ", (text or "").strip().lower())
    return re.sub(r"[`\"'“”‘’()（）\[\]]", "", lowered)


def normalize_domain(domain: str) -> str:
    raw = normalize_key(domain).replace(" ", "-") or "general"
    return DOMAIN_SYNONYMS.get(raw, raw)


def is_mastered(entry: dict[str, Any]) -> bool:
    return bool(entry.get("mastered")) or int(entry.get("consecutive_ok", 0)) >= MASTERY_STREAK


def filter_entries(
    entries: list[dict[str, Any]],
    *,
    domain: str | None = None,
    days: int = 0,
    include_typos: bool = True,
    include_mastered: bool = False,
) -> list[dict[str, Any]]:
    dom_norm = normalize_domain(domain) if domain else None
    cutoff = (utc_now() - timedelta(days=days)) if days > 0 else None
    out: list[dict[str, Any]] = []
    for e in entries:
        if not include_mastered and is_mastered(e):
            continue
        if not include_typos and e.get("error_type") == "typos":
            continue
        if dom_norm and normalize_domain(str(e.get("domain", "general"))) != dom_norm:
            continue
        seen_dt = parse_iso(e.get("last_seen_at")) if cutoff else None
        if cutoff and seen_dt and seen_dt < cutoff:
            continue
        out.append(e)
    return out


def summarize_entries(
    entries: list[dict[str, Any]], domain: str | None = None, days: int = 0, include_mastered: bool = False
) -> dict[str, Any]:
    mastered_total = sum(1 for e in entries if is_mastered(e))
    filtered = sorted(
        filter_entries(entries, domain=domain, days=days, include_mastered=include_mastered),
        key=lambda x: (-int(x.get("occurrences", 1)), x.get("last_seen_at", "")),
    )
    by_domain = Counter(normalize_domain(str(e.get("domain", "general"))) for e in filtered)
    return {
        "unique_concepts": len(filtered),
        "mastered_count": mastered_total,
        "total_occurrences": sum(int(e.get("occurrences", 1)) for e in filtered),
        "recurring_count": sum(1 for e in filtered if int(e.get("occurrences", 1)) >= 2),
        "domains": dict(by_domain.most_common()),
        "entries": filtered,
    }


def format_term_title(entry: dict[str, Any], lang: str) -> str:
    zh = entry.get("canonical_zh", "").strip()
    en = entry.get("canonical_en", "").strip()
    if lang == "en":
        return en or zh
    return f"{zh} ({en})" if (zh and en) else (zh or en)


def render_digest_markdown(
    entries: list[dict[str, Any]],
    *,
    days: int = 30,
    lang: str | None = None,
    domain: str | None = None,
    show_all: bool = False,
    include_mastered: bool = False,
) -> str:
    mastered_count = sum(1 for e in entries if is_mastered(e))
    filtered = filter_entries(entries, domain=domain, days=days, include_mastered=include_mastered)
    if not lang:
        zh_hits = sum(1 for e in filtered if e.get("canonical_zh"))
        lang = "zh" if (not filtered or zh_hits >= len(filtered) / 2) else "en"
    if not filtered:
        if lang == "en":
            grad = f" ({mastered_count} graduated)" if mastered_count else ""
            return f"No active blindspots in the last {days} days{grad}.\n" if days > 0 else f"No active blindspots{grad}.\n"
        grad = f"（另有 {mastered_count} 项已掌握毕业）" if mastered_count else ""
        return f"近 {days} 天没有待巩固的记录{grad}。\n" if days > 0 else f"暂无待巩固记录{grad}。\n"

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in filtered:
        grouped[normalize_domain(str(e.get("domain", "general")))].append(e)
    domain_order = sorted(
        grouped,
        key=lambda d: (
            -sum(int(x.get("occurrences", 1)) for x in grouped[d]),
            max((x.get("last_seen_at", "") for x in grouped[d]), default=""),
        ),
    )
    total_occ = sum(int(e.get("occurrences", 1)) for e in filtered)
    if lang == "en":
        win = f"Last {days} days" if days > 0 else "All time"
        grad = f" · {mastered_count} graduated" if mastered_count and not include_mastered else ""
        lines = ["## Concept & Usage Notes", "", f"{win}: {len(filtered)} active, {total_occ} times{grad}."]
    else:
        win = f"近 {days} 天" if days > 0 else "累计"
        grad = f"，已掌握毕业 {mastered_count} 项" if mastered_count and not include_mastered else ""
        lines = ["## 概念与字词盲区卡", "", f"{win}，{len(filtered)} 项待巩固，共 {total_occ} 次{grad}。"]

    for dom in domain_order:
        items = sorted(grouped[dom], key=lambda x: (-int(x.get("occurrences", 1)), x.get("last_seen_at", "")))
        dom_occ = sum(int(x.get("occurrences", 1)) for x in items)
        zh_lbl, en_lbl = DOMAIN_LABELS.get(dom, (dom, dom.title()))
        lines += ["", f"### {en_lbl} ({dom_occ})" if lang == "en" else f"### {zh_lbl}（{dom_occ}）"]
        shown = items if show_all else items[:5]
        for item in shown:
            title = format_term_title(item, lang)
            occ = int(item.get("occurrences", 1))
            gist = item.get("distinction", "")
            raw_phrases = (item.get("phrases") or [item.get("misused", "")])[:3]
            phrases = [p if len(p) <= 22 else p[:21] + "…" for p in raw_phrases if p]
            if lang == "en":
                lines.append(f"- **{title}** ×{occ}: {gist}")
                if phrases:
                    lines.append("  In your words: " + ", ".join(f'"{p}"' for p in phrases))
            else:
                lines.append(f"- **{title}** ×{occ}：{gist}")
                if phrases:
                    lines.append("  原话" + "".join(f"「{p}」" for p in phrases))
        extra = len(items) - len(shown)
        if extra > 0:
            lines.append(f"  ({extra} more; pass --all to view all)" if lang == "en" else f"  另有 {extra} 项，加 --all 查看全部。")
    return "\n".join(lines) + "\n"


def rank_for_quiz(entries: list[dict[str, Any]], include_mastered: bool = False) -> list[dict[str, Any]]:
    pool = entries if include_mastered else [e for e in entries if not is_mastered(e)]

    def _key(e: dict[str, Any]) -> tuple[int, int, str]:
        tier = 0 if e.get("last_review_ok") is False else (1 if e.get("last_review_ok") is None else 2)
        return (tier, -int(e.get("occurrences", 1)), str(e.get("reviewed_at") or ""))

    return sorted(pool, key=_key)


def run_interactive_quiz_loop(entries: list[dict[str, Any]], mark_fn: Any) -> int:
    batch = rank_for_quiz(entries)[:5]
    if not batch:
        print("暂无待巩固的记录。")
        return 0
    remembered = 0
    for idx, item in enumerate(batch, 1):
        dom = DOMAIN_LABELS.get(normalize_domain(str(item.get("domain", "general"))), ("通用", "General"))[0]
        cue = (item.get("phrases") or [item.get("misused", "")])[0]
        print(f"\n[{idx}/{len(batch)} · {dom}] 当时写的「{cue}」，对应的规范写法或概念是什么？")
        cmd = input("按回车看答案（s 跳过 / q 退出）：").strip().lower()
        if cmd == "q":
            break
        if cmd == "s":
            continue
        print(f"-> {format_term_title(item, 'zh')}：{item.get('distinction', '')}")
        ok = input("答上来了吗？(y/n): ").strip().lower().startswith("y")
        mark_fn(item["concept_id"], "ok" if ok else "miss")
        remembered += int(ok)
    print(f"\n本轮回顾完成：答对 {remembered}/{len(batch)} 项（连续答对 {MASTERY_STREAK} 次自动毕业移出盲区卡）。")
    return 0


def build_cli_parser(prog: str, home_dirname: str, valid_error_types: tuple[str, ...]) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=prog, description="Manage local blindspot ledger and reminder types.")
    parser.add_argument("--home", help=f"Override data directory (default: ~/{home_dirname})")
    sub = parser.add_subparsers(dest="command", required=True)
    p_rec = sub.add_parser("record")
    for flag, req in (("--misused", True), ("--canonical-zh", False), ("--canonical-en", False), ("--distinction", True), ("--context", False)):
        p_rec.add_argument(flag, required=req, default="" if not req else None)
    p_rec.add_argument("--domain", default="general")
    p_rec.add_argument("--error-type", default="imprecise_naming", choices=valid_error_types)

    p_cfg = sub.add_parser("config")
    for flag in ("--enable", "--disable"):
        p_cfg.add_argument(flag)
    p_cfg.add_argument("--set", dest="set_types")
    p_cfg.add_argument("--preset", choices=tuple(PRESET_TYPES.keys()))
    p_cfg.add_argument("--sync-plugin", action="store_true")

    p_ign = sub.add_parser("ignore")
    p_ign.add_argument("action", choices=("list", "add", "remove"), nargs="?", default="list")
    p_ign.add_argument("terms", nargs="*")

    p_dig = sub.add_parser("digest")
    p_dig.add_argument("--days", type=int, default=30)
    p_dig.add_argument("--lang", choices=("zh", "en"))
    p_dig.add_argument("--domain")
    for flag in ("--no-typos", "--include-mastered", "--all", "--json"):
        p_dig.add_argument(flag, action="store_true")

    p_quiz = sub.add_parser("quiz")
    p_quiz.add_argument("--next", action="store_true")
    p_quiz.add_argument("--mark")
    p_quiz.add_argument("--result", choices=("ok", "miss", "master"), default="ok")
    p_quiz.add_argument("--json", action="store_true")

    p_list = sub.add_parser("list")
    p_list.add_argument("--domain")
    p_list.add_argument("--limit", type=int, default=50)
    sub.add_parser("stats").add_argument("--domain")
    p_mode = sub.add_parser("mode")
    p_mode.add_argument("action", choices=("get", "set"), nargs="?", default="get")
    p_mode.add_argument("value", nargs="?")
    sub.add_parser("session-hook")
    return parser
