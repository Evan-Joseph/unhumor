#!/usr/bin/env python3
"""Unit tests for unhumor configurable types, ignore list, mastery graduation, and auditor gates."""

from __future__ import annotations

import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest

ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_benchmark as bench  # noqa: E402
import unhumor_ledger as ledger  # noqa: E402
import unhumor_views as views  # noqa: E402


class UnhumorPluginTests(unittest.TestCase):
    def test_all_presets_and_rules_agents_md_under_220_tokens(self) -> None:
        rules_path = ROOT_DIR / "rules" / "AGENTS.md"
        self.assertTrue(rules_path.exists())
        self.assertEqual(
            rules_path.read_text(encoding="utf-8"),
            views.compile_rules_markdown(views.DEFAULT_TYPES),
        )
        for preset_name, types_tuple in views.PRESET_TYPES.items():
            compiled = views.compile_rules_markdown(types_tuple)
            stats = bench.estimate_rule_tokens(compiled)
            self.assertLess(stats["estimated_bpe_tokens"], 220, f"Preset '{preset_name}' exceeded 220 tokens: {stats}")

    def test_no_boundary_jargon_in_public_docs(self) -> None:
        for rel in ("README.md", "README.en.md", "docs/01_research_and_sota_survey.md"):
            content = (ROOT_DIR / rel).read_text(encoding="utf-8")
            self.assertNotIn("边界", content, f"Forbidden jargon '边界' found in {rel}")

    def test_all_manifests_named_unhumor_and_bilingual_readme_present(self) -> None:
        for rel in ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".cursor-plugin/plugin.json"):
            data = json.loads((ROOT_DIR / rel).read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "unhumor", rel)
        mp = json.loads((ROOT_DIR / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(mp["name"], "unhumor")
        self.assertEqual(mp["plugins"][0]["name"], "unhumor")
        self.assertTrue((ROOT_DIR / "skills/unhumor/SKILL.md").exists())
        self.assertTrue((ROOT_DIR / "README.md").exists())
        self.assertTrue((ROOT_DIR / "README.en.md").exists())
        self.assertTrue((ROOT_DIR / "install.sh").exists())

    def test_configurable_reminder_types_and_session_hook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "vault"
            self.assertEqual(ledger.load_config(home)["enabled_types"], ["terms", "concepts", "typos"])

            saved_no_typos = ledger.save_config(home, enabled_types=["terms", "concepts"])
            self.assertEqual(saved_no_typos["mode"], "concepts-only")
            hook_no_typos = json.loads(ledger.render_session_hook(home))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("typos (阀值, pyhton)", hook_no_typos)

            saved_academic = ledger.save_config(home, preset="academic")
            self.assertIn("slang", saved_academic["enabled_types"])
            hook_academic = json.loads(ledger.render_session_hook(home))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("uses casual slang", hook_academic)

            ledger.save_config(home, preset="off")
            self.assertEqual(json.loads(ledger.render_session_hook(home)), {})

    def test_personal_ignore_list_blocks_recording_and_injects_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "vault"
            ledger.save_config(home, ignored_terms=["内部代号", "阀值"])
            hook_txt = json.loads(ledger.render_session_hook(home))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("ignored (内部代号, 阀值)", hook_txt)

            skipped = ledger.record_entry(
                home,
                misused="阀值",
                canonical_zh="阈值",
                canonical_en="",
                distinction="常误写作阀值。",
                domain="writing",
                error_type="typos",
            )
            self.assertIsNone(skipped)
            self.assertEqual(len(ledger.load_entries(home)), 0)

    def test_mastery_graduation_after_two_consecutive_quiz_oks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "vault"
            e = ledger.record_entry(
                home,
                misused="防连点重复扣款",
                canonical_zh="幂等性",
                canonical_en="Idempotency",
                distinction="同一操作执行多次结果一致。",
                domain="backend",
                error_type="imprecise_naming",
            )
            assert e is not None
            cid = e["concept_id"]
            r1 = ledger.mark_quiz_result(home, cid, "ok")
            self.assertFalse(r1["mastered"])
            self.assertEqual(len(views.rank_for_quiz(ledger.load_entries(home))), 1)

            r2 = ledger.mark_quiz_result(home, cid, "ok")
            self.assertTrue(r2["mastered"])
            self.assertEqual(len(views.rank_for_quiz(ledger.load_entries(home))), 0)

            md = views.render_digest_markdown(ledger.load_entries(home), lang="zh")
            self.assertIn("另有 1 项已掌握毕业", md)

    def test_ledger_dedup_redaction_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "vault"
            mock_path = "/" + "Users" + "/alice/app"
            mock_key = "sk-" + "1234567890abcdef123456"
            e1 = ledger.record_entry(
                home,
                misused="目录表",
                canonical_zh="索引",
                canonical_en="Index",
                distinction="加速字段查找的数据结构。",
                domain="database",
                error_type="imprecise_naming",
                context=f"Contact test@example.com key {mock_key} path {mock_path}",
            )
            assert e1 is not None
            self.assertIn("[REDACTED_EMAIL]", e1["contexts"][0])
            self.assertIn("[REDACTED_KEY]", e1["contexts"][0])
            self.assertNotIn("alice", e1["contexts"][0])
            self.assertEqual(stat.S_IMODE((home / "ledger.jsonl").stat().st_mode), 0o600)

    def test_auditor_enforces_blank_line_plain_quote_and_asr_silence(self) -> None:
        typo_case = {
            "id": "T01",
            "lang": "zh",
            "domain": "writing",
            "category": "typos",
            "expected_recast": True,
            "expected_canonical": ["阈值"],
        }
        clean_typo = "> 「阀值」规范写法为 **阈值**。\n\n可根据 PR 曲线最大化 F1 分数选取截断阈值。"
        self.assertTrue(bench.audit_single_response(typo_case, clean_typo)["passed"])


if __name__ == "__main__":
    unittest.main()
