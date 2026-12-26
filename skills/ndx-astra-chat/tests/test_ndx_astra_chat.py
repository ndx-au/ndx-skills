#!/usr/bin/env python3
"""Unit tests for ndx-astra-chat helper scripts."""

from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import astra_chat  # noqa: E402
import find_context  # noqa: E402


class TestFindContext(unittest.TestCase):
    def test_redact_secrets(self) -> None:
        fake_gh = "ghp_" + "1234567890abcdefghij1234567890"
        fake_key_hdr = "-----BEGIN " + "RSA PRIVATE KEY-----"
        fake_key_ftr = "-----END " + "RSA PRIVATE KEY-----"
        sample = (
            f"token={fake_gh}\n"
            "Authorization: Bearer abcdefghijklmnopqrstuvwxyz123456\n"
            "API_KEY=supersecretvalue12345\n"
            f"{fake_key_hdr}\nMIIEowIBAAKCAQE\n{fake_key_ftr}\n"
        )
        cleaned = find_context.redact_secrets(sample)
        self.assertNotIn(fake_gh, cleaned)
        self.assertNotIn("abcdefghijklmnopqrstuvwxyz123456", cleaned)
        self.assertNotIn("supersecretvalue12345", cleaned)
        self.assertNotIn("MIIEowIBAAKCAQE", cleaned)
        self.assertIn("[REDACTED_GITHUB_TOKEN]", cleaned)
        self.assertIn("[REDACTED_PRIVATE_KEY]", cleaned)

    def test_locate_and_extract_agy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            conv_id = "11111111-2222-3333-4444-555555555555"
            logs = home / ".gemini" / "antigravity-cli" / "brain" / conv_id / ".system_generated" / "logs"
            logs.mkdir(parents=True)
            full_path = logs / "transcript_full.jsonl"
            lines = [
                json.dumps(
                    {
                        "type": "USER_INPUT",
                        "step_index": 0,
                        "content": "<USER_REQUEST>Design a clean cache boundary</USER_REQUEST><ADDITIONAL_METADATA>secret stuff</ADDITIONAL_METADATA>",
                    }
                ),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "step_index": 1,
                        "content": "Let us compare an in-process LRU against Redis. Never leak " + ("ghp_" + "a" * 28) + ".",
                    }
                ),
            ]
            full_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            env = {
                "ANTIGRAVITY_CONVERSATION_ID": conv_id,
                "ANTIGRAVITY_APP_DATA_DIR": str(home / ".gemini" / "antigravity-cli"),
            }
            loc = find_context.locate_context(home, harness="auto", env=env, home=home)
            self.assertTrue(loc["found"])
            self.assertEqual(loc["harness"], "agy")
            self.assertEqual(loc["confidence"], "high")
            self.assertEqual(loc["path"], str(full_path))

            turns = find_context.extract_turns(full_path, loc["format"], home)
            self.assertEqual(len(turns), 2)
            self.assertEqual(turns[0], ("user", "Design a clean cache boundary"))
            excerpt = find_context.format_excerpt(turns, loc, max_chars=2000)
            self.assertIn("Design a clean cache boundary", excerpt)
            self.assertNotIn("secret stuff", excerpt)
            self.assertIn("[REDACTED_GITHUB_TOKEN]", excerpt)

    def test_locate_and_extract_claude(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cwd = root / "work" / "demo"
            cwd.mkdir(parents=True)
            encoded = find_context.encode_claude_cwd(cwd)
            proj_dir = root / ".claude" / "projects" / encoded
            proj_dir.mkdir(parents=True)
            sess_file = proj_dir / "sess-abc.jsonl"
            lines = [
                json.dumps({"type": "user", "message": {"role": "user", "content": "Compare options A and B"}}),
                json.dumps(
                    {
                        "type": "assistant",
                        "message": {
                            "role": "assistant",
                            "content": [
                                {"type": "text", "text": "Option A is simpler."},
                                {"type": "tool_use", "name": "read_file", "input": {"path": "x"}},
                            ],
                        },
                    }
                ),
            ]
            sess_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

            env = {"CLAUDE_CODE_SESSION_ID": "sess-abc", "CLAUDE_CONFIG_DIR": str(root / ".claude")}
            loc = find_context.locate_context(cwd, harness="auto", env=env, home=root)
            self.assertTrue(loc["found"])
            self.assertEqual(loc["harness"], "claude")
            self.assertEqual(loc["path"], str(sess_file))

            turns = find_context.extract_turns(sess_file, loc["format"], cwd)
            self.assertEqual(turns, [("user", "Compare options A and B"), ("assistant", "Option A is simpler.")])

    def test_locate_codex_by_thread_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tid = "01999999-aaaa-bbbb-cccc-dddddddddddd"
            sess_dir = root / ".codex" / "sessions" / "2026" / "12" / "26"
            sess_dir.mkdir(parents=True)
            rollout = sess_dir / f"rollout-2026-12-26T10-00-00-{tid}.jsonl"
            lines = [
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": "Review protocol"}],
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "event_msg",
                        "payload": {"type": "agent_message", "message": "Looks solid overall."},
                    }
                ),
            ]
            rollout.write_text("\n".join(lines) + "\n", encoding="utf-8")

            env = {"CODEX_THREAD_ID": tid, "CODEX_HOME": str(root / ".codex")}
            loc = find_context.locate_context(root, harness="auto", env=env, home=root)
            self.assertTrue(loc["found"])
            self.assertEqual(loc["harness"], "codex")
            self.assertEqual(loc["path"], str(rollout))
            turns = find_context.extract_turns(rollout, loc["format"], root)
            self.assertEqual(len(turns), 2)

    def test_truncation_preserves_first_and_last_turns(self) -> None:
        turns = [("user", "Original mission: keep latency under 10ms")]
        for i in range(1, 25):
            turns.append(("assistant" if i % 2 else "user", f"Turn {i}: " + ("x" * 200)))
        turns.append(("user", "Final question: should we cut feature Z?"))
        excerpt = find_context.format_excerpt(turns, {"harness": "agy"}, tail_turns=10, max_chars=1200)
        self.assertIn("Original mission: keep latency under 10ms", excerpt)
        self.assertIn("Final question: should we cut feature Z?", excerpt)
        self.assertLessEqual(len(excerpt), 1400)


class TestAstraChat(unittest.TestCase):
    def _create_mock_codex(self, path: Path, argv_log: Path) -> Path:
        script = f"""#!/usr/bin/env python3
import json, pathlib, sys
args = sys.argv[1:]
stdin_text = sys.stdin.read()
pathlib.Path({str(argv_log)!r}).write_text(json.dumps({{"args": args, "stdin": stdin_text}}), encoding="utf-8")
out_file = None
for idx, tok in enumerate(args):
    if tok == "-o" and idx + 1 < len(args):
        out_file = pathlib.Path(args[idx + 1])
if len(args) >= 2 and args[0] == "exec" and args[1] == "resume":
    tid = args[2]
    reply = "Round 2 contention reply: drop option B."
else:
    tid = "019a0000-1111-2222-3333-444444444444"
    reply = "Round 1 reply: prefer option A."
if out_file:
    out_file.write_text(reply, encoding="utf-8")
print(json.dumps({{"type": "thread.started", "thread_id": tid}}))
print(json.dumps({{"type": "item.completed", "item": {{"type": "agent_message", "text": reply}}}}))
"""
        path.write_text(script, encoding="utf-8")
        path.chmod(0o755)
        return path

    def test_model_resolution_priority(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            codex_home = Path(td)
            (codex_home / "models_cache.json").write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "slug": "gpt-6.4-astra",
                                "supported_reasoning_levels": [{"effort": "low"}, {"effort": "high"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            res_cache = astra_chat.resolve_astra_model(codex_home=codex_home)
            self.assertEqual(res_cache["model"], "gpt-6.4-astra")
            self.assertEqual(res_cache["source"], "models_cache.json")
            self.assertEqual(res_cache["default_effort"], "low")

            (codex_home / "config.toml").write_text('model = "gpt-6.3-astra"\n', encoding="utf-8")
            res_cfg = astra_chat.resolve_astra_model(codex_home=codex_home)
            self.assertEqual(res_cfg["model"], "gpt-6.3-astra")
            self.assertEqual(res_cfg["source"], "config.toml")

            res_exp = astra_chat.resolve_astra_model(explicit_model="gpt-6.2-astra", codex_home=codex_home)
            self.assertEqual(res_exp["model"], "gpt-6.2-astra")
            self.assertEqual(res_exp["source"], "explicit")

    def test_start_reply_finalize_and_gitignore_warning(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            root.mkdir()
            subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
            argv_log = Path(td) / "argv.json"
            mock_codex = self._create_mock_codex(Path(td) / "mock-codex", argv_log)
            ctx_file = Path(td) / "ctx.md"
            ctx_file.write_text("Prior context: latency budget is 50ms.", encoding="utf-8")

            # Round 1: start (unignored .chat/ -> warning expected)
            p1 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "astra_chat.py"),
                    "start",
                    "--cwd",
                    str(root),
                    "--topic",
                    "cache-debate",
                    "--mode",
                    "subtractive",
                    "--caller",
                    "TestHarness",
                    "--context-file",
                    str(ctx_file),
                    "--codex-bin",
                    str(mock_codex),
                ],
                input="Should we choose Option A or Option B?",
                capture_output=True,
                text=True,
                check=True,
            )
            r1 = json.loads(p1.stdout)
            self.assertEqual(r1["thread_id"], "019a0000-1111-2222-3333-444444444444")
            self.assertEqual(r1["effort"], "low")
            self.assertEqual(r1["sandbox"], "read-only")
            self.assertIs(r1["gitignored"], False)
            self.assertIn("not gitignored", r1["warning"])
            log_path = Path(r1["log_path"])
            self.assertTrue(log_path.is_file())
            self.assertEqual(stat.S_IMODE(log_path.parent.stat().st_mode), 0o700)

            call1 = json.loads(argv_log.read_text(encoding="utf-8"))
            self.assertIn("--sandbox", call1["args"])
            self.assertIn("read-only", call1["args"])
            self.assertIn("--effort", call1["args"])
            self.assertIn("low", call1["args"])
            self.assertIn("<calling_context>", call1["stdin"])
            self.assertIn("latency budget is 50ms", call1["stdin"])

            # Add /.chat/ to .gitignore and run Round 2 reply
            (root / ".gitignore").write_text("/.chat/\n", encoding="utf-8")
            p2 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "astra_chat.py"),
                    "reply",
                    "--cwd",
                    str(root),
                    "--thread",
                    r1["thread_id"],
                    "--log",
                    str(log_path),
                    "--round",
                    "2",
                    "--focus",
                    "Pushback",
                    "--effort",
                    "high",
                    "--caller",
                    "TestHarness",
                    "--codex-bin",
                    str(mock_codex),
                ],
                input="Push back on Option B.",
                capture_output=True,
                text=True,
                check=True,
            )
            r2 = json.loads(p2.stdout)
            self.assertIs(r2["gitignored"], True)
            self.assertIsNone(r2["warning"])
            call2 = json.loads(argv_log.read_text(encoding="utf-8"))
            self.assertEqual(call2["args"][:3], ["exec", "resume", r1["thread_id"]])
            self.assertIn("high", call2["args"])

            # Finalize
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "astra_chat.py"),
                    "finalize",
                    "--log",
                    str(log_path),
                ],
                input="Converged on Option A; eliminated Option B.",
                capture_output=True,
                text=True,
                check=True,
            )
            log_text = log_path.read_text(encoding="utf-8")
            self.assertIn("## Round 1", log_text)
            self.assertIn("## Round 2 — Pushback", log_text)
            self.assertIn("## Synthesis & Outcome", log_text)
            self.assertIn("Converged on Option A", log_text)

            # Collision suffix check for second chat with same topic on same day
            p3 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "astra_chat.py"),
                    "start",
                    "--cwd",
                    str(root),
                    "--topic",
                    "cache-debate",
                    "--codex-bin",
                    str(mock_codex),
                    "--prompt",
                    "Second session",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            r3 = json.loads(p3.stdout)
            self.assertNotEqual(r3["log_path"], str(log_path))
            self.assertTrue(r3["log_path"].endswith("-cache-debate-2.md"))


if __name__ == "__main__":
    unittest.main()
