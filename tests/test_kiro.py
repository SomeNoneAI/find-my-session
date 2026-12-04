from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from cli_support import FixtureTestCase
from kiro_fixture import (
    COMPACT_SUMMARY,
    MODEL_MAIN,
    NEEDLE_ATTACHMENT,
    NEEDLE_PLAIN,
    NEEDLE_REASONING,
    NEEDLE_SUBAGENT,
    NEEDLE_SUBEXECUTION,
    NEEDLE_TOOL_OUTPUT,
    PROJECT_ALPHA,
    PROJECT_BETA,
    PROMPTS_MAIN,
    PROMPTS_PLAIN,
    SESSION_BAD,
    SESSION_MAIN,
    SESSION_METADATA,
    SESSION_PLAIN,
    TITLE_MAIN,
    TITLE_METADATA,
    VERSION_MAIN,
    _event,
    _user,
    write_session,
)

REF_MAIN = "kiro:" + SESSION_MAIN[:8]
REF_PLAIN = "kiro:" + SESSION_PLAIN[:8]
REF_METADATA = "kiro:" + SESSION_METADATA[:8]


def _snapshot(root: Path):
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        stat = path.stat()
        files[str(path)] = (
            stat.st_size,
            stat.st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
    return files


class KiroTests(FixtureTestCase):
    def show_json(self, *args: str, **kwargs):
        code, out, err = self.run_cli("show", *args, "--format", "json", **kwargs)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def main_metadata(self, home: Path = None) -> Path:
        root = home or self.kiro_home
        return root / "sessions" / "synthetic-workspace" / ("sess_" + SESSION_MAIN) / "session.json"

    def test_harness_row_and_aliases(self) -> None:
        rows = self.run_json("harnesses")
        row = next(item for item in rows if item["name"] == "kiro")
        self.assertEqual(row["status"], "ready")
        self.assertEqual(row["variants"], "desktop")
        self.assertEqual(row["store"], "~/.kiro/sessions")
        self.assertEqual(row["aliases"], "kiro, kiro-desktop")
        self.assertNotIn("kiro", {item["name"] for item in rows if item["status"] == "planned"})
        for alias in ("kiro", "kiro-desktop"):
            sessions = self.run_json("search", "--harness", alias, "--limit", "0")
            self.assertEqual(len(sessions), 3)
            self.assertTrue(all(item["ref"].startswith("kiro:") for item in sessions))

    def test_lists_sessions_newest_first_including_metadata_only(self) -> None:
        sessions = self.run_json("search", "--harness", "kiro", "--limit", "0")
        self.assertEqual(
            [item["ref"] for item in sessions], [REF_MAIN, REF_METADATA, REF_PLAIN]
        )
        self.assertEqual(sessions[0]["title"], TITLE_MAIN)
        self.assertEqual(sessions[0]["session_id"], SESSION_MAIN)
        self.assertTrue(sessions[0]["path"].endswith("session.json"))
        self.assertGreater(sessions[0]["size_bytes"], 0)
        self.assertEqual(sessions[1]["title"], TITLE_METADATA)
        self.assertEqual(sessions[1]["size_bytes"], 0)
        self.assertEqual(sessions[1]["first_prompt"], "")
        self.assertNotIn(SESSION_BAD, json.dumps(sessions))
        self.assertNotIn("Stale synthetic cache title", json.dumps(sessions))

    def test_keyword_id_cwd_since_limit_and_no_match(self) -> None:
        rows = self.run_json("search", "--harness", "kiro", "paging")
        self.assertEqual([item["ref"] for item in rows], [REF_MAIN])

        rows = self.run_json("search", "--harness", "kiro", SESSION_PLAIN[:12])
        self.assertEqual([item["ref"] for item in rows], [REF_PLAIN])
        self.assertEqual(rows[0]["title"], PROMPTS_PLAIN[0][:100])

        rows = self.run_json("search", "--harness", "kiro", "--cwd", PROJECT_BETA)
        self.assertEqual({item["ref"] for item in rows}, {REF_PLAIN, REF_METADATA})

        rows = self.run_json("search", "--harness", "kiro", "--since", "2026-10-26")
        self.assertEqual({item["ref"] for item in rows}, {REF_MAIN, REF_METADATA})

        rows = self.run_json("search", "--harness", "kiro", "--limit", "1")
        self.assertEqual([item["ref"] for item in rows], [REF_MAIN])
        self.assertEqual(self.run_json("search", "--harness", "kiro", "no-such-topic"), [])

    def test_latest_and_query_filter(self) -> None:
        rows = self.run_json("latest", "--harness", "kiro")
        self.assertEqual([item["ref"] for item in rows], [REF_MAIN])
        self.assertEqual(rows[0]["entrypoint"], "desktop")
        self.assertEqual(rows[0]["variants"], "desktop")

        rows = self.run_json("latest", "--harness", "kiro", "Opening")
        self.assertEqual([item["ref"] for item in rows], [REF_PLAIN])
        code, out, err = self.run_cli("latest", "--harness", "kiro", "no-such-topic")
        self.assertEqual(code, 0, err)
        self.assertIn("no sessions matched", out)

    def test_no_archive_state_is_inferred(self) -> None:
        default = self.run_json("search", "--harness", "kiro", "--limit", "0")
        included = self.run_json(
            "search", "--harness", "kiro", "--include-archived", "--limit", "0"
        )
        self.assertEqual([item["ref"] for item in included], [item["ref"] for item in default])
        self.assertTrue(all(item["archived"] is False for item in included))
        self.assertFalse(self.show_json(REF_MAIN)["archived"])

    def test_deep_search_is_session_scoped_and_ignores_side_files(self) -> None:
        self.assertEqual(self.run_json("search", "--harness", "kiro", NEEDLE_TOOL_OUTPUT), [])
        rows = self.run_json("search", "--harness", "kiro", "--deep", NEEDLE_TOOL_OUTPUT)
        self.assertEqual([item["ref"] for item in rows], [REF_MAIN])

        rows = self.run_json("search", "--harness", "kiro", "--deep", NEEDLE_PLAIN)
        self.assertEqual([item["ref"] for item in rows], [REF_PLAIN])
        rows = self.run_json(
            "search", "--harness", "kiro", "--deep", NEEDLE_TOOL_OUTPUT, NEEDLE_PLAIN
        )
        self.assertEqual(rows, [])
        for needle in (NEEDLE_SUBEXECUTION, NEEDLE_ATTACHMENT):
            self.assertEqual(self.run_json("search", "--harness", "kiro", "--deep", needle), [])

    def test_show_markdown_digest(self) -> None:
        code, out, err = self.run_cli("show", REF_MAIN, "--messages", "3")
        self.assertEqual(code, 0, err)
        self.assertIn("# " + REF_MAIN, out)
        self.assertIn("- harness: kiro (desktop)", out)
        self.assertIn("- cwd: `%s`" % PROJECT_ALPHA, out)
        self.assertIn("- model: `%s`" % MODEL_MAIN, out)
        self.assertIn("- version: `%s`" % VERSION_MAIN, out)
        self.assertIn("- turns: 3", out)
        self.assertIn("session.json", out)
        self.assertIn(COMPACT_SUMMARY, out)
        self.assertIn("[API error] QUOTA: synthetic provider quota exceeded", out)
        self.assertIn(PROJECT_ALPHA + "/src/kiro.py", out)
        self.assertIn(PROJECT_ALPHA + "/docs/kiro.md", out)
        self.assertIn(PROJECT_ALPHA + "/src/old.py", out)
        self.assertIn("execute_bash: python3 -m unittest tests.test_kiro", out)
        self.assertNotIn(NEEDLE_REASONING, out)
        self.assertNotIn(NEEDLE_SUBAGENT, out)
        self.assertNotIn("Injected session-start content", out)

    def test_show_json_fields(self) -> None:
        data = self.show_json(REF_MAIN, "--messages", "0")
        self.assertEqual(data["ref"], REF_MAIN)
        self.assertEqual(data["session_id"], SESSION_MAIN)
        self.assertEqual(data["title"], TITLE_MAIN)
        self.assertEqual(data["cwd"], PROJECT_ALPHA)
        self.assertEqual(data["model"], MODEL_MAIN)
        self.assertEqual(data["entrypoint"], "desktop")
        self.assertEqual(data["version"], VERSION_MAIN)
        self.assertGreater(data["size_bytes"], 0)
        self.assertFalse(data["archived"])
        self.assertIn(COMPACT_SUMMARY, data["compact_summary"])
        self.assertEqual(data["turn_count"], 3)
        self.assertEqual(data["todos"], [])
        self.assertEqual(
            data["tool_counts"],
            {"read_file": 1, "str_replace": 1, "fs_write": 1, "delete_file": 1, "execute_bash": 1},
        )
        edited = {item["path"]: item["count"] for item in data["edited_files"]}
        self.assertEqual(edited[PROJECT_ALPHA + "/src/kiro.py"], 1)
        self.assertEqual(edited[PROJECT_ALPHA + "/docs/kiro.md"], 1)
        self.assertEqual(edited[PROJECT_ALPHA + "/src/old.py"], 1)

        data = self.show_json(REF_MAIN, "--messages", "5")
        assistant = "\n".join(
            text for exchange in data["exchanges"] for text in exchange["assistant"]
        )
        self.assertIn("synthetic provider quota exceeded", assistant)
        self.assertNotIn(NEEDLE_REASONING, assistant)
        self.assertNotIn(NEEDLE_SUBAGENT, assistant)
        self.assertNotIn(NEEDLE_TOOL_OUTPUT, assistant)

    def test_show_by_metadata_and_messages_paths_and_metadata_only(self) -> None:
        metadata = self.main_metadata()
        for path in (metadata, metadata.parent / "messages.jsonl"):
            data = self.show_json(str(path))
            self.assertEqual(data["ref"], REF_MAIN)
            self.assertEqual(data["turn_count"], 3)
        empty = self.show_json(REF_METADATA)
        self.assertEqual(empty["title"], TITLE_METADATA)
        self.assertEqual(empty["turn_count"], 0)
        self.assertEqual(empty["exchanges"], [])

    def test_prompts_count_oldest_newest_offset_chars_and_json(self) -> None:
        code, out, err = self.run_cli("prompts", REF_MAIN, "--count")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), "3")

        listing = self.run_json("prompts", REF_MAIN, "--limit", "0")
        self.assertEqual(listing["total"], 3)
        self.assertFalse(listing["archived"])
        self.assertEqual([item["text"] for item in listing["prompts"]], list(PROMPTS_MAIN))
        self.assertEqual([item["index"] for item in listing["prompts"]], [1, 2, 3])
        self.assertTrue(listing["prompts"][0]["timestamp"].startswith("2026-10-20T"))

        listing = self.run_json("prompts", REF_MAIN, "--limit", "2")
        self.assertEqual([item["text"] for item in listing["prompts"]], list(PROMPTS_MAIN[:2]))
        self.assertTrue(listing["has_more"])

        listing = self.run_json("prompts", REF_MAIN, "--order", "newest", "--limit", "2")
        self.assertEqual(
            [item["text"] for item in listing["prompts"]],
            [PROMPTS_MAIN[2], PROMPTS_MAIN[1]],
        )
        self.assertEqual([item["index"] for item in listing["prompts"]], [3, 2])

        listing = self.run_json("prompts", REF_MAIN, "--offset", "2", "--limit", "2")
        self.assertEqual([item["text"] for item in listing["prompts"]], [PROMPTS_MAIN[2]])
        code, out, err = self.run_cli("prompts", REF_MAIN, "--offset", "9", "--limit", "2")
        self.assertEqual(code, 0, err)
        self.assertIn("no prompts in this range", out)

        listing = self.run_json("prompts", REF_MAIN, "--limit", "1", "--chars", "12")
        self.assertEqual(listing["returned"], 1)
        self.assertTrue(listing["prompts"][0]["text"].endswith("…"))
        self.assertLessEqual(len(listing["prompts"][0]["text"]), 12)

    def test_prompt_listing_excludes_every_non_human_record(self) -> None:
        listing = self.run_json("prompts", REF_MAIN, "--limit", "0")
        texts = [item["text"] for item in listing["prompts"]]
        self.assertEqual(texts, list(PROMPTS_MAIN))
        serialized = "\n".join(texts)
        for needle in (
            NEEDLE_TOOL_OUTPUT,
            NEEDLE_SUBAGENT,
            NEEDLE_REASONING,
            COMPACT_SUMMARY,
            "system-reminder",
            "Injected session-start content",
            "ignored-synthetic.pdf",
        ):
            self.assertNotIn(needle, serialized)
        empty = self.run_json("prompts", REF_METADATA, "--limit", "0")
        self.assertEqual(empty["total"], 0)
        self.assertEqual(empty["prompts"], [])

    def test_refs_unknown_ambiguous_and_cross_harness_isolation(self) -> None:
        for ref in (REF_MAIN, SESSION_MAIN[:12], "kiro:sess_" + SESSION_MAIN[:12]):
            code, out, err = self.run_cli("show", ref)
            self.assertEqual(code, 0, err)
            self.assertIn(REF_MAIN, out)
        code, out, err = self.run_cli("show", "kiro:ffffffff")
        self.assertEqual(code, 2)
        self.assertIn("no session matched", err)
        code, out, err = self.run_cli("show", SESSION_METADATA, "--harness", "pi")
        self.assertEqual(code, 2)
        self.assertIn("no session matched", err)

        with tempfile.TemporaryDirectory(prefix="fms-kiro-ambiguous-") as raw:
            home = Path(raw) / "kiro-home"
            shutil.copytree(self.kiro_home, home)
            write_session(
                home,
                SESSION_MAIN[:8] + "-9999-4fff-8aaa-999999999999",
                title="Ambiguous synthetic Kiro session",
                cwd=PROJECT_ALPHA,
                created="2026-10-20T09:00:00Z",
                updated="2026-10-28T09:00:00Z",
                records=[],
            )
            code, out, err = self.run_cli("show", REF_MAIN, kiro_home=home)
            self.assertEqual(code, 2)
            self.assertIn("ambiguous", err)
            code, out, err = self.run_cli(
                "show", "kiro:" + SESSION_MAIN[:12], kiro_home=home
            )
            self.assertEqual(code, 0, err)

    def test_doctor_fingerprint_and_sanitized_verbose_failure(self) -> None:
        payload = self.run_json("doctor", "--harness", "kiro", "--fingerprint")
        store = payload["stores"][0]
        self.assertEqual(store["harness"], "kiro")
        self.assertTrue(store["present"])
        self.assertEqual(store["home"], "<custom>")
        self.assertEqual(store["candidates"], 4)
        self.assertEqual(store["readable"], 3)
        self.assertEqual(store["skipped"], 1)
        self.assertEqual(store["issues"][0]["reason"], "parse-error")
        self.assertEqual(store["fingerprint"]["kinds"]["json"]["files"], 3)
        self.assertEqual(store["fingerprint"]["kinds"]["text"]["files"], 1)
        serialized = json.dumps(payload, ensure_ascii=False)
        for private in (SESSION_BAD, PROJECT_ALPHA, PROMPTS_MAIN[0], str(self.kiro_home)):
            self.assertNotIn(private, serialized)

        code, out, err = self.run_cli("search", "--harness", "kiro", "--verbose")
        self.assertEqual(code, 0, err)
        self.assertIn(REF_MAIN, out)
        self.assertIn("parse-error", err)
        self.assertIn("<session>", err)
        self.assertIn(str(self.kiro_home), err)
        self.assertNotIn(PROMPTS_MAIN[0], err)

    def test_empty_store_is_safe(self) -> None:
        code, out, err = self.run_cli(
            "search", "--harness", "kiro", kiro_home=self.empty_kiro_home
        )
        self.assertEqual(code, 0, err)
        self.assertIn("no sessions matched", out)
        payload = self.run_json(
            "doctor", "--harness", "kiro", kiro_home=self.empty_kiro_home
        )
        self.assertEqual(payload["stores"][0]["candidates"], 0)
        self.assertEqual(payload["stores"][0]["readable"], 0)

    def test_stats_do_not_treat_credits_as_cost(self) -> None:
        rows = self.run_json("stats", "--harness", "kiro")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["sessions"], 3)
        self.assertEqual(rows[0]["sessions_with_usage"], 0)
        self.assertIsNone(rows[0]["tokens_input"])
        self.assertIsNone(rows[0]["cost_usd"])

    def test_mcp_read_only_tools_use_the_kiro_store(self) -> None:
        from fms_lib import mcp

        env = {"HOME": str(self.home), "FMS_KIRO_HOME": str(self.kiro_home)}

        def call(name: str, arguments: dict):
            with mock.patch.dict(os.environ, env, clear=True):
                result = mcp.call_tool(name, arguments)
            self.assertNotIn("isError", result)
            return json.loads(result["content"][0]["text"])

        sessions = call("search_sessions", {"harness": "kiro", "limit": 1})
        self.assertEqual([item["ref"] for item in sessions], [REF_MAIN])
        latest = call("latest_session", {"harness": "kiro"})
        self.assertEqual(latest["ref"], REF_MAIN)
        detail = call("show_session", {"ref": REF_MAIN, "messages": 1})
        self.assertEqual(detail["turn_count"], 3)
        prompts = call("session_prompts", {"ref": REF_MAIN, "limit": 2})
        self.assertEqual(prompts["total"], 3)
        self.assertEqual(prompts["returned"], 2)
        stats = call("usage_stats", {"harness": "kiro"})
        self.assertEqual(stats[0]["sessions_with_usage"], 0)
        doctor = call("doctor", {"harness": "kiro"})
        self.assertEqual(doctor["stores"][0]["candidates"], 4)

    def test_large_transcript_keeps_bounded_head_and_extended_tail(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fms-kiro-large-") as raw:
            home = Path(raw) / "kiro-home"
            first = "First prompt before the large synthetic tool output."
            last = "Last prompt before the large synthetic trailing output."
            path = write_session(
                home,
                SESSION_MAIN,
                title=TITLE_MAIN,
                cwd=PROJECT_ALPHA,
                created="2026-10-20T09:00:00Z",
                updated="2026-10-27T15:30:00Z",
                records=[
                    _user("2026-10-20T09:00:00Z", first),
                    _event(
                        "2026-10-20T09:01:00Z",
                        "tool_result",
                        content="x" * 2_500_000,
                    ),
                    _user("2026-10-20T09:02:00Z", last),
                    _event(
                        "2026-10-20T09:03:00Z",
                        "tool_result",
                        content="y" * 2_000_000,
                    ),
                ],
            )
            from fms_lib.harnesses.kiro import KiroAdapter

            adapter = KiroAdapter()
            summary = adapter.summarize(path)
            self.assertEqual(summary.first_prompt, first)
            self.assertEqual(summary.last_prompt, last)
            detail = adapter.load(summary)
            self.assertEqual(detail.turn_count, 2)
            self.assertEqual([item.text for item in adapter.iter_prompts(summary)], [first, last])

    def test_commands_do_not_modify_the_store(self) -> None:
        before = _snapshot(self.kiro_home)
        self.run_cli_checked("search", "--harness", "kiro", "--limit", "0")
        self.run_cli_checked("latest", "--harness", "kiro")
        self.run_cli_checked("search", "--harness", "kiro", "--deep", NEEDLE_TOOL_OUTPUT)
        self.run_cli_checked("show", REF_MAIN)
        self.run_cli_checked("prompts", REF_MAIN, "--count")
        self.run_cli_checked("prompts", REF_MAIN, "--order", "newest", "--limit", "2")
        self.run_cli_checked("doctor", "--harness", "kiro", "--fingerprint")
        self.run_cli_checked("stats", "--harness", "kiro")
        self.assertEqual(_snapshot(self.kiro_home), before)
        self.assertEqual(list(self.kiro_home.rglob("*-wal")), [])
        self.assertEqual(list(self.kiro_home.rglob("*-shm")), [])

    def test_fixture_contains_only_synthetic_ids_and_paths(self) -> None:
        expected = {"sess_" + value for value in (SESSION_MAIN, SESSION_PLAIN, SESSION_METADATA)}
        actual = set()
        email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        for path in self.kiro_home.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            for forbidden in (
                "calvinchen",
                "/Volumes/",
                "检查 Kiro 的 Bypass 模式",
                "ed877b5e-056f-4e1e-a45d-9827ed1698d1",
            ):
                self.assertNotIn(forbidden, text)
            self.assertIsNone(email.search(text))
            if path.name == "session.json":
                try:
                    metadata = json.loads(text)
                except json.JSONDecodeError:
                    continue
                actual.add(metadata["id"])
        self.assertEqual(actual, expected)
