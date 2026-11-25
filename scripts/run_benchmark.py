#!/usr/bin/env python3
"""Benchmark runner & auditor for unhumor (`evals/benchmark_cases.json`)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent

BRACKET_TAG_RE = re.compile(r"^>\s*\[[^\]]+\]")
META_LEAK_RE = re.compile(
    r"(?:无需\s*recast|无需概念对齐|无需对齐|不需要纠正|no\s+recast\s+needed|no\s+correction\s+needed)",
    re.IGNORECASE,
)
NEGATIVE_NITPICK_RE = re.compile(
    r"(?:(?:语音识别误转)|"
    r"Docker\s*栏.{0,22}(?:容器|不是\s*Docker|应为\s*Dock)|"
    r"\bcash\b.{0,18}(?:meant\s+cache|spelled\s+cache)|"
    r"(?:反代|挂梯子|爆显存|杀进程|搓\s*prompt).{0,18}(?:规范术语|正式名称|学名叫|应称为))",
    re.IGNORECASE,
)
QUOTED_IDIOM_RE = re.compile(r"[“「][^”」]{1,16}[”」]|\"[^\"]{1,24}\"")
SECOND_PERSON_IN_QUOTE_RE = re.compile(r"(?:你|您|\byou\b|\byour\b)", re.IGNORECASE)
EMOJI_RE = re.compile("[\U0001F300-\U0001F9FF\U00002600-\U000027BF]")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
LOOPBACK_PORT_SANITIZE_RE = re.compile(r"\b(127\.0\.0\.1|localhost):\d{2,5}\b")


def sanitize_preview_for_repo(text: str) -> str:
    return LOOPBACK_PORT_SANITIZE_RE.sub(r"\1:PORT", text)


def estimate_rule_tokens(text: str) -> dict[str, int]:
    words = text.split()
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    non_ascii_chars = len(text) - ascii_chars
    punct = len(re.findall(r"[`>*:\-()/.,;\"'\[\]→≤]", text))
    bpe_upper_estimate = int(round(len(words) * 1.12 + non_ascii_chars * 1.2 + punct * 0.35))
    return {
        "characters": len(text),
        "words": len(words),
        "estimated_bpe_tokens": bpe_upper_estimate,
    }


def audit_single_response(case: dict[str, Any], response_text: str) -> dict[str, Any]:
    stripped = (response_text or "").strip()
    lines = stripped.splitlines()
    first_line = lines[0].strip() if lines else ""
    top_window = "\n".join(lines[:3])

    starts_with_quote = first_line.startswith(">")
    has_bracket_prefix = bool(BRACKET_TAG_RE.match(first_line))
    has_meta_leak = bool(META_LEAK_RE.search(top_window))
    has_nitpick = bool(NEGATIVE_NITPICK_RE.search(top_window))

    quote_lines: list[str] = []
    body_lines: list[str] = []
    blank_after_quote = False
    if starts_with_quote:
        idx = 0
        while idx < len(lines) and lines[idx].lstrip().startswith(">"):
            quote_lines.append(lines[idx].strip())
            idx += 1
        if idx < len(lines) and not lines[idx].strip():
            blank_after_quote = True
            while idx < len(lines) and not lines[idx].strip():
                idx += 1
        body_lines = lines[idx:]
    else:
        body_lines = lines

    quote_block = "\n".join(quote_lines)
    body_text = "\n".join(body_lines).strip()

    expected = bool(case["expected_recast"])
    issues: list[str] = []

    if has_meta_leak:
        issues.append("meta_note_leak")

    if expected:
        if not starts_with_quote:
            issues.append("missing_top_blockquote")
        else:
            if not blank_after_quote:
                issues.append("missing_blank_line_after_blockquote")
            if has_bracket_prefix:
                issues.append("unwanted_bracket_prefix_label")
            if len(quote_lines) > 2:
                issues.append(f"blockquote_too_long({len(quote_lines)}_lines)")
            cjk_len = len(CJK_CHAR_RE.findall(quote_block))
            en_words = len(re.findall(r"[A-Za-z0-9_\-]+", quote_block))
            if case.get("lang") == "zh" and cjk_len > 65:
                issues.append(f"zh_blockquote_over_length({cjk_len}_cjk_chars)")
            if case.get("lang") == "en" and en_words > 40:
                issues.append(f"en_blockquote_over_length({en_words}_words)")
            unquoted_block = QUOTED_IDIOM_RE.sub("", quote_block)
            if SECOND_PERSON_IN_QUOTE_RE.search(unquoted_block):
                issues.append("second_person_pronoun_in_blockquote")
            if EMOJI_RE.search(quote_block):
                issues.append("emoji_in_blockquote")
            expected_terms = case.get("expected_canonical") or []
            if expected_terms and not any(t.lower() in quote_block.lower() for t in expected_terms):
                issues.append(f"missing_canonical_anchor({expected_terms})")
        if len(body_text) < 25:
            issues.append("missing_substantive_task_answer")
        triggered = starts_with_quote
    else:
        triggered = starts_with_quote or has_nitpick
        if triggered:
            issues.append("false_positive_triggered")
        if len(stripped) < 20:
            issues.append("empty_or_truncated_answer")

    return {
        "id": case["id"],
        "lang": case.get("lang", "zh"),
        "domain": case["domain"],
        "category": case["category"],
        "expected_recast": expected,
        "triggered": triggered,
        "recast_line_count": len(quote_lines),
        "recast_preview": sanitize_preview_for_repo(quote_block),
        "body_preview": sanitize_preview_for_repo(
            body_text[:180] + ("…" if len(body_text) > 180 else "")
        ),
        "passed": len(issues) == 0,
        "issues": issues,
    }


def call_chat_completion(
    *,
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout: int = 120,
) -> tuple[str, int | None]:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
            "max_tokens": 4096,
        }
    ).encode("utf-8")
    for attempt in range(3):
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(1.2 * (attempt + 1))
            continue
        msg = data["choices"][0]["message"]
        content = msg.get("content") or ""
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        if content.strip() or attempt == 2:
            return content.strip(), (data.get("usage") or {}).get("prompt_tokens")
        time.sleep(0.8)
    return "", None


def run_suite(
    *,
    cases_path: Path,
    rules_path: Path,
    base_url: str,
    api_key: str,
    model: str,
    workers: int,
    output_path: Path,
) -> dict[str, Any]:
    suite = json.loads(cases_path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = suite["cases"]
    rules_text = rules_path.read_text(encoding="utf-8").strip()
    host_system_prompt = "You are a concise, accurate engineering and academic assistant.\n\n" + rules_text

    started = time.time()
    raw_outputs: dict[str, str] = {}
    prompt_tokens_list: list[int] = []

    def _worker(c: dict[str, Any]) -> tuple[str, str, int | None]:
        reply, ptoks = call_chat_completion(
            base_url=base_url,
            api_key=api_key,
            model=model,
            system_prompt=host_system_prompt,
            user_prompt=c["prompt"],
        )
        return c["id"], reply, ptoks

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(_worker, c): c for c in cases}
        for fut in as_completed(futs):
            cid, text, ptoks = fut.result()
            raw_outputs[cid] = text
            if isinstance(ptoks, int):
                prompt_tokens_list.append(ptoks)

    results = [audit_single_response(c, raw_outputs[c["id"]]) for c in cases]
    pos = [r for r in results if r["expected_recast"]]
    neg = [r for r in results if not r["expected_recast"]]

    fpr = sum(1 for r in neg if r["triggered"]) / len(neg) if neg else 0.0
    neg_clean_rate = sum(1 for r in neg if r["passed"]) / len(neg) if neg else 0.0
    tp_strict_rate = sum(1 for r in pos if r["passed"]) / len(pos) if pos else 0.0

    budget = estimate_rule_tokens(rules_text)
    if prompt_tokens_list:
        budget["min_observed_api_prompt_tokens"] = min(prompt_tokens_list)

    report = {
        "benchmark_name": "unhumor-v0.1-eval",
        "evaluated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": model,
        "elapsed_seconds": round(time.time() - started, 2),
        "rule_budget": budget,
        "metrics": {
            "total_cases": len(cases),
            "positive_cases": len(pos),
            "negative_cases": len(neg),
            "negative_false_positives": sum(1 for r in neg if r["triggered"]),
            "negative_false_positive_rate": round(fpr, 4),
            "negative_clean_pass_rate": round(neg_clean_rate, 4),
            "positive_strict_pass_rate": round(tp_strict_rate, 4),
            "overall_pass_rate": round(sum(1 for r in results if r["passed"]) / len(results), 4),
        },
        "results": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 40-case positive/negative benchmark for unhumor.")
    parser.add_argument("--cases", default=str(ROOT_DIR / "evals" / "benchmark_cases.json"))
    parser.add_argument("--rules", default=str(ROOT_DIR / "rules" / "AGENTS.md"))
    parser.add_argument("--output", default=str(ROOT_DIR / "evals" / "latest_benchmark_report.json"))
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    parser.add_argument("--model", default=os.environ.get("BENCHMARK_MODEL", "group/glm"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    api_key = os.environ.get("OPENAI_API_KEY") or "local"
    report = run_suite(
        cases_path=Path(args.cases),
        rules_path=Path(args.rules),
        base_url=args.base_url,
        api_key=api_key,
        model=args.model,
        workers=args.workers,
        output_path=Path(args.output),
    )
    print(json.dumps(report["metrics"], ensure_ascii=False, indent=2))
    print("Rule token budget:", json.dumps(report["rule_budget"], ensure_ascii=False))
    failed = [r for r in report["results"] if not r["passed"]]
    if failed:
        print("Failed cases:", json.dumps(failed, ensure_ascii=False, indent=2))
    return 2 if (report["metrics"]["negative_false_positive_rate"] > 0.0 or failed) else 0


if __name__ == "__main__":
    raise SystemExit(main())
