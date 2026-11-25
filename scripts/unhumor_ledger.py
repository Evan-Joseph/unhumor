#!/usr/bin/env python3
"""Local JSONL blindspot ledger, configurable reminder types, ignore list, and SessionStart hook."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from unhumor_views import (  # noqa: E402
    ALL_TYPES,
    DEFAULT_TYPES,
    MASTERY_STREAK,
    PRESET_TYPES,
    build_cli_parser,
    compile_rules_markdown,
    filter_entries,
    normalize_domain,
    normalize_key,
    parse_type_csv,
    rank_for_quiz,
    render_digest_markdown,
    run_interactive_quiz_loop,
    summarize_entries,
    sync_installed_rule_files,
    utc_now,
)

PLUGIN_SLUG = "unhumor"
ENV_HOME_VAR = "UNHUMOR_HOME"
DEFAULT_HOME_DIRNAME = ".unhumor"
VALID_ERROR_TYPES = (
    "imprecise_naming",
    "term_swap",
    "wrong_premise",
    "typos",
    "slang",
    "boundary_confusion",
    "symptom_as_cause",
)
SECRET_PATTERNS = [
    (re.compile(r"\b(?:sk|rk|pk)-[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}\b"), "Bearer [REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?<!\d)1[3-9]\d[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)"), "[REDACTED_PHONE]"),
    (re.compile(r"/(?:Users|home)/[^/\s\"']+"), "~"),
]
PLUGIN_ROOT = SCRIPT_DIR.parent


def utc_now_iso() -> str:
    return utc_now().isoformat()


def get_home_dir(override: str | None = None) -> Path:
    raw = override or os.environ.get(ENV_HOME_VAR)
    home = Path(raw).expanduser().resolve() if raw else (Path.home() / DEFAULT_HOME_DIRNAME).resolve()
    home.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(home, 0o700)
    except OSError:
        pass
    return home


def sanitize_text(text: str, max_len: int = 200) -> str:
    cleaned = " ".join((text or "").strip().split())
    for pattern, repl in SECRET_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    return (cleaned[: max_len - 1].rstrip() + "…") if len(cleaned) > max_len else cleaned


def compute_concept_id(misused: str, canonical_zh: str, canonical_en: str) -> str:
    anchor = normalize_key(canonical_en) or normalize_key(canonical_zh) or normalize_key(misused)
    return hashlib.sha1(anchor.encode("utf-8")).hexdigest()[:10]


def write_private_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    try:
        os.chmod(path.parent, 0o700)
        os.chmod(tmp_path, 0o600)
    except OSError:
        pass
    tmp_path.replace(path)


def load_config(home: Path) -> dict[str, Any]:
    config_path = home / "config.json"
    if not config_path.exists():
        return {"mode": "default", "enabled_types": list(DEFAULT_TYPES), "ignored_terms": [], "updated_at": None}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        raw_types = data.get("enabled_types")
        if isinstance(raw_types, list):
            enabled = [t for t in ALL_TYPES if t in raw_types]
        else:
            preset = str(data.get("mode", "default")).lower()
            enabled = list(PRESET_TYPES.get(preset, DEFAULT_TYPES))
        ignored = [sanitize_text(str(w), 40) for w in (data.get("ignored_terms") or []) if str(w).strip()]
        mode = data.get("mode") or ("off" if not enabled else "custom")
        return {"mode": mode, "enabled_types": enabled, "ignored_terms": ignored, "updated_at": data.get("updated_at")}
    except (OSError, json.JSONDecodeError):
        return {"mode": "default", "enabled_types": list(DEFAULT_TYPES), "ignored_terms": [], "updated_at": None}


def save_config(
    home: Path,
    *,
    preset: str | None = None,
    enabled_types: list[str] | None = None,
    ignored_terms: list[str] | None = None,
    sync_plugin_root: bool = False,
) -> dict[str, Any]:
    cur = load_config(home)
    final_ignored = cur["ignored_terms"] if ignored_terms is None else [sanitize_text(w, 40) for w in ignored_terms if w.strip()]
    if preset is not None:
        key = preset.strip().lower()
        if key not in PRESET_TYPES:
            raise ValueError(f"Unsupported preset '{preset}'. Choose from {tuple(PRESET_TYPES.keys())}.")
        final_types = list(PRESET_TYPES[key])
        mode_name = "off" if key == "off" else ("balanced" if key in ("on", "default") else key)
    elif enabled_types is not None:
        final_types = [t for t in ALL_TYPES if t in enabled_types]
        mode_name = "off" if not final_types else "custom"
        for p_name, p_vals in PRESET_TYPES.items():
            if tuple(final_types) == p_vals and p_name not in ("on", "default", "strict"):
                mode_name = p_name
                break
    else:
        final_types, mode_name = cur["enabled_types"], cur["mode"]
    payload: dict[str, Any] = {
        "mode": mode_name,
        "enabled_types": final_types,
        "ignored_terms": final_ignored[:24],
        "updated_at": utc_now_iso(),
    }
    write_private_text(home / "config.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    compiled = compile_rules_markdown(final_types, final_ignored)
    synced = sync_installed_rule_files(compiled, PLUGIN_ROOT, sync_plugin_root)
    if synced:
        payload["synced_files"] = synced
    return payload


def load_entries(home: Path) -> list[dict[str, Any]]:
    ledger_path = home / "ledger.jsonl"
    if not ledger_path.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict) and "concept_id" in item:
                out.append(item)
        except json.JSONDecodeError:
            continue
    return out


def save_entries(home: Path, entries: list[dict[str, Any]]) -> None:
    lines = [json.dumps(item, ensure_ascii=False) for item in entries]
    write_private_text(home / "ledger.jsonl", ("\n".join(lines) + "\n") if lines else "")


def record_entry(
    home: Path,
    *,
    misused: str,
    canonical_zh: str,
    canonical_en: str,
    distinction: str,
    domain: str = "general",
    error_type: str = "imprecise_naming",
    context: str = "",
) -> dict[str, Any] | None:
    misused_c = sanitize_text(misused, 80)
    zh_c, en_c = sanitize_text(canonical_zh, 80), sanitize_text(canonical_en, 80)
    dist_c, dom_c, ctx_c = sanitize_text(distinction, 220), normalize_domain(domain), sanitize_text(context, 160)
    if not misused_c or not (zh_c or en_c) or not dist_c:
        raise ValueError("misused, canonical term (zh or en), and distinction are required.")
    if error_type not in VALID_ERROR_TYPES:
        raise ValueError(f"error_type must be one of {VALID_ERROR_TYPES}")

    ignored_norms = {normalize_key(w) for w in load_config(home).get("ignored_terms", [])}
    if {normalize_key(misused_c), normalize_key(zh_c), normalize_key(en_c)} & ignored_norms - {""}:
        return None

    cid, now = compute_concept_id(misused_c, zh_c, en_c), utc_now_iso()
    entries = load_entries(home)
    target = next((x for x in entries if x.get("concept_id") == cid), None)
    if target is None:
        target = {
            "concept_id": cid,
            "misused": misused_c,
            "phrases": [misused_c],
            "canonical_zh": zh_c,
            "canonical_en": en_c,
            "distinction": dist_c,
            "domain": dom_c,
            "error_type": error_type,
            "occurrences": 1,
            "consecutive_ok": 0,
            "mastered": False,
            "first_seen_at": now,
            "last_seen_at": now,
            "contexts": [ctx_c] if ctx_c else [],
        }
        entries.append(target)
    else:
        target["occurrences"] = int(target.get("occurrences", 1)) + 1
        target["consecutive_ok"] = 0
        target["mastered"] = False
        target["last_seen_at"] = now
        target["misused"] = misused_c
        phrases = [p for p in (target.get("phrases") or [target.get("misused", "")]) if p and p != misused_c]
        target["phrases"] = [misused_c, *phrases][:3]
        if zh_c:
            target["canonical_zh"] = zh_c
        if en_c:
            target["canonical_en"] = en_c
        target["distinction"] = dist_c
        if dom_c and dom_c != "general":
            target["domain"] = dom_c
        target["error_type"] = error_type
        if ctx_c:
            contexts = [c for c in (target.get("contexts") or []) if c != ctx_c]
            target["contexts"] = [*contexts, ctx_c][-3:]
    save_entries(home, entries)
    return target


def mark_quiz_result(home: Path, key: str, result: str | bool) -> dict[str, Any]:
    entries = load_entries(home)
    norm = normalize_key(key)
    target = next(
        (
            e
            for e in entries
            if e.get("concept_id") == key
            or normalize_key(e.get("canonical_en", "")) == norm
            or normalize_key(e.get("canonical_zh", "")) == norm
        ),
        None,
    )
    if target is None:
        raise ValueError(f"Concept '{key}' not found in ledger.")
    res_str = ("ok" if result else "miss") if isinstance(result, bool) else result
    passed = res_str in ("ok", "master")
    target["last_review_ok"] = passed
    target["reviewed_at"] = utc_now_iso()
    target["review_count"] = int(target.get("review_count", 0)) + 1
    if res_str == "master":
        target["consecutive_ok"] = MASTERY_STREAK
        target["mastered"] = True
    elif passed:
        streak = int(target.get("consecutive_ok", 0)) + 1
        target["consecutive_ok"] = streak
        target["mastered"] = streak >= MASTERY_STREAK
    else:
        target["consecutive_ok"] = 0
        target["mastered"] = False
    save_entries(home, entries)
    return target


def render_session_hook(home: Path) -> str:
    cfg = load_config(home)
    enabled = cfg.get("enabled_types", list(DEFAULT_TYPES))
    if not enabled or cfg.get("mode") == "off":
        return "{}\n"
    compiled = compile_rules_markdown(enabled, cfg.get("ignored_terms", [])).strip()
    payload = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": compiled}}
    return json.dumps(payload, ensure_ascii=False) + "\n"


def build_parser() -> argparse.ArgumentParser:
    return build_cli_parser(PLUGIN_SLUG, DEFAULT_HOME_DIRNAME, VALID_ERROR_TYPES)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    home = get_home_dir(args.home)
    sync_root = not (PLUGIN_ROOT / ".git").exists()
    if args.command == "record":
        entry = record_entry(
            home,
            misused=args.misused,
            canonical_zh=args.canonical_zh,
            canonical_en=args.canonical_en,
            distinction=args.distinction,
            domain=args.domain,
            error_type=args.error_type,
            context=args.context,
        )
        print(json.dumps({"ok": True, "ignored": entry is None, "entry": entry}, ensure_ascii=False, indent=2))
    elif args.command == "config":
        do_sync = bool(args.sync_plugin or sync_root)
        if args.preset:
            res = save_config(home, preset=args.preset, sync_plugin_root=do_sync)
        elif args.set_types is not None:
            res = save_config(home, enabled_types=parse_type_csv(args.set_types), sync_plugin_root=do_sync)
        elif args.enable or args.disable:
            cur = set(load_config(home).get("enabled_types", list(DEFAULT_TYPES)))
            if args.enable:
                cur.update(parse_type_csv(args.enable))
            if args.disable:
                cur.difference_update(parse_type_csv(args.disable))
            res = save_config(home, enabled_types=[t for t in ALL_TYPES if t in cur], sync_plugin_root=do_sync)
        else:
            res = {"available_types": list(ALL_TYPES), **load_config(home)}
        print(json.dumps({"ok": True, **res}, ensure_ascii=False, indent=2))
    elif args.command == "ignore":
        cur_ign = list(load_config(home).get("ignored_terms", []))
        if args.action == "add":
            for w in args.terms:
                if w.strip() and normalize_key(w) not in {normalize_key(x) for x in cur_ign}:
                    cur_ign.append(w.strip())
            res = save_config(home, ignored_terms=cur_ign, sync_plugin_root=sync_root)
        elif args.action == "remove":
            rm_norms = {normalize_key(w) for w in args.terms}
            res = save_config(home, ignored_terms=[x for x in cur_ign if normalize_key(x) not in rm_norms], sync_plugin_root=sync_root)
        else:
            res = {"ignored_terms": cur_ign}
        print(json.dumps({"ok": True, **res}, ensure_ascii=False, indent=2))
    elif args.command == "digest":
        raw_all = load_entries(home)
        if args.no_typos:
            raw_all = [e for e in raw_all if e.get("error_type") != "typos"]
        if args.json:
            summary = summarize_entries(raw_all, domain=args.domain, days=args.days, include_mastered=args.include_mastered)
            summary["ledger_file"] = str(home / "ledger.jsonl")
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            sys.stdout.write(
                render_digest_markdown(
                    raw_all, days=args.days, lang=args.lang, domain=args.domain, show_all=args.all, include_mastered=args.include_mastered
                )
            )
    elif args.command == "quiz":
        if args.mark:
            res = mark_quiz_result(home, args.mark, args.result)
            print(json.dumps({"ok": True, "entry": res}, ensure_ascii=False, indent=2))
        elif args.next or args.json or not sys.stdin.isatty():
            ranked = rank_for_quiz(load_entries(home))
            if not ranked:
                print(json.dumps({"empty": True}, ensure_ascii=False))
            else:
                t = ranked[0]
                cue = (t.get("phrases") or [t.get("misused", "")])[0]
                out = {"empty": False, "concept_id": t["concept_id"], "domain": t.get("domain", "general"), "cue": cue, "canonical_zh": t.get("canonical_zh", ""), "canonical_en": t.get("canonical_en", ""), "distinction": t.get("distinction", ""), "occurrences": t.get("occurrences", 1)}
                print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            return run_interactive_quiz_loop(load_entries(home), lambda cid, r: mark_quiz_result(home, cid, r))
    elif args.command == "list":
        entries = sorted(filter_entries(load_entries(home), domain=args.domain, include_mastered=True), key=lambda x: (-int(x.get("occurrences", 1)), x.get("last_seen_at", "")))
        print(json.dumps(entries[: max(1, args.limit)], ensure_ascii=False, indent=2))
    elif args.command == "stats":
        summary = summarize_entries(load_entries(home), domain=args.domain)
        summary["ledger_file"] = str(home / "ledger.jsonl")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.command == "mode":
        if args.action == "set":
            if not args.value:
                parser.error(f"mode set requires one of: {tuple(PRESET_TYPES.keys())}")
            print(json.dumps({"ok": True, **save_config(home, preset=args.value, sync_plugin_root=sync_root)}, ensure_ascii=False))
        else:
            print(json.dumps({"ok": True, **load_config(home)}, ensure_ascii=False))
    elif args.command == "session-hook":
        sys.stdout.write(render_session_hook(home))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
