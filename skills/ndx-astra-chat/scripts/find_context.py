#!/usr/bin/env python3
"""Locate and extract the calling harness's active context window file on disk.

Supports Antigravity CLI (agy), Claude Code, Codex CLI, Cursor, Gemini CLI,
OpenCode, and Hermes using only the Python standard library.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from typing import Any


SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
        "[REDACTED_GITHUB_TOKEN]",
    ),
    (
        re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
        "[REDACTED_GITHUB_PAT]",
    ),
    (
        re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        "[REDACTED_SLACK_TOKEN]",
    ),
    (
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "[REDACTED_AWS_KEY]",
    ),
    (
        re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
        "[REDACTED_GOOGLE_KEY]",
    ),
    (
        re.compile(r"\bops_[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED_OP_TOKEN]",
    ),
    (
        re.compile(
            r"\beyJ[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}\b"
        ),
        "[REDACTED_JWT]",
    ),
    (
        re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{16,}"),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        re.compile(
            r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_KEY|ACCESS_KEY)[A-Z0-9_]*\s*[:=]\s*)(['\"]?)(?!\[REDACTED)[^\s'\"]{8,}\2"
        ),
        r"\1[REDACTED]",
    ),
]


def redact_secrets(text: str) -> str:
    """Apply conservative redaction to obvious tokens and private keys."""
    result = text
    for pattern, replacement in SECRET_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def encode_claude_cwd(cwd: Path) -> str:
    """Encode a working directory the way Claude Code names project folders."""
    return re.sub(r"[^A-Za-z0-9._-]", "-", str(cwd.resolve()))


def encode_cursor_cwd(cwd: Path) -> str:
    """Encode a working directory the way Cursor names project folders."""
    raw = str(cwd.resolve()).lstrip("/")
    return re.sub(r"[^A-Za-z0-9._-]", "-", raw)


def file_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def file_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def locate_agy(env: dict[str, str], home: Path) -> dict[str, Any] | None:
    app_dir = Path(
        env.get("ANTIGRAVITY_APP_DATA_DIR") or (home / ".gemini" / "antigravity-cli")
    ).expanduser()
    brain = app_dir / "brain"
    conv_id = env.get("ANTIGRAVITY_CONVERSATION_ID") or env.get(
        "ANTIGRAVITY_ROOT_CONVERSATION_ID"
    )
    if conv_id:
        logs = brain / conv_id / ".system_generated" / "logs"
        full_p = logs / "transcript_full.jsonl"
        compact_p = logs / "transcript.jsonl"
        chosen = full_p if full_p.is_file() else (compact_p if compact_p.is_file() else None)
        if chosen:
            return {
                "found": True,
                "harness": "agy",
                "session_id": conv_id,
                "path": str(chosen),
                "compact_path": str(compact_p) if compact_p.is_file() else None,
                "size_bytes": file_size(chosen),
                "mtime": file_mtime(chosen),
                "format": "agy-jsonl",
                "confidence": "high",
                "notes": "Matched via ANTIGRAVITY_CONVERSATION_ID.",
            }
        return {
            "found": False,
            "harness": "agy",
            "session_id": conv_id,
            "path": None,
            "compact_path": None,
            "size_bytes": 0,
            "mtime": 0.0,
            "format": "agy-jsonl",
            "confidence": "high",
            "notes": f"ANTIGRAVITY_CONVERSATION_ID={conv_id} set, but transcript not yet on disk under {logs}.",
        }

    if not brain.is_dir():
        return None
    best: tuple[float, str, Path, Path | None] | None = None
    for folder in brain.iterdir():
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", folder.name):
            continue
        logs = folder / ".system_generated" / "logs"
        full_p = logs / "transcript_full.jsonl"
        compact_p = logs / "transcript.jsonl"
        chosen = full_p if full_p.is_file() else (compact_p if compact_p.is_file() else None)
        if not chosen or file_size(chosen) == 0:
            continue
        stamp = file_mtime(chosen)
        if best is None or stamp > best[0]:
            best = (stamp, folder.name, chosen, compact_p if compact_p.is_file() else None)
    if not best:
        return None
    return {
        "found": True,
        "harness": "agy",
        "session_id": best[1],
        "path": str(best[2]),
        "compact_path": str(best[3]) if best[3] else None,
        "size_bytes": file_size(best[2]),
        "mtime": best[0],
        "format": "agy-jsonl",
        "confidence": "medium",
        "notes": "Located newest Antigravity CLI transcript by modification time.",
    }


def locate_claude(env: dict[str, str], home: Path, cwd: Path) -> dict[str, Any] | None:
    cfg_dir = Path(env.get("CLAUDE_CONFIG_DIR") or (home / ".claude")).expanduser()
    projects_dir = cfg_dir / "projects"
    session_id = env.get("CLAUDE_CODE_SESSION_ID") or env.get("CLAUDE_SESSION_ID")
    encoded = encode_claude_cwd(cwd)

    if session_id and projects_dir.is_dir():
        direct = projects_dir / encoded / f"{session_id}.jsonl"
        if direct.is_file():
            return {
                "found": True,
                "harness": "claude",
                "session_id": session_id,
                "path": str(direct),
                "compact_path": None,
                "size_bytes": file_size(direct),
                "mtime": file_mtime(direct),
                "format": "claude-jsonl",
                "confidence": "high",
                "notes": "Matched via CLAUDE_CODE_SESSION_ID and project directory.",
            }
        matches = list(projects_dir.glob(f"*/{session_id}.jsonl"))
        if matches:
            chosen = max(matches, key=file_mtime)
            return {
                "found": True,
                "harness": "claude",
                "session_id": session_id,
                "path": str(chosen),
                "compact_path": None,
                "size_bytes": file_size(chosen),
                "mtime": file_mtime(chosen),
                "format": "claude-jsonl",
                "confidence": "high",
                "notes": "Matched via CLAUDE_CODE_SESSION_ID under ~/.claude/projects.",
            }

    proj_folder = projects_dir / encoded
    if proj_folder.is_dir():
        candidates = [
            p
            for p in proj_folder.glob("*.jsonl")
            if p.is_file() and not p.name.startswith("agent-") and file_size(p) > 0
        ]
        if not candidates:
            candidates = [
                p for p in proj_folder.glob("*.jsonl") if p.is_file() and file_size(p) > 0
            ]
        if candidates:
            chosen = max(candidates, key=file_mtime)
            return {
                "found": True,
                "harness": "claude",
                "session_id": chosen.stem,
                "path": str(chosen),
                "compact_path": None,
                "size_bytes": file_size(chosen),
                "mtime": file_mtime(chosen),
                "format": "claude-jsonl",
                "confidence": "medium",
                "notes": "Located newest Claude Code session JSONL for current workspace.",
            }
    return None


def locate_codex(env: dict[str, str], home: Path) -> dict[str, Any] | None:
    codex_home = Path(env.get("CODEX_HOME") or (home / ".codex")).expanduser()
    sessions_dir = codex_home / "sessions"
    thread_id = env.get("CODEX_THREAD_ID")

    if not sessions_dir.is_dir():
        return None

    if thread_id:
        matches = list(sessions_dir.rglob(f"*{thread_id}*.jsonl")) + list(
            sessions_dir.rglob(f"*{thread_id}*.jsonl.zst")
        )
        if matches:
            chosen = max(matches, key=file_mtime)
            fmt = "codex-jsonl-zst" if chosen.name.endswith(".zst") else "codex-jsonl"
            return {
                "found": True,
                "harness": "codex",
                "session_id": thread_id,
                "path": str(chosen),
                "compact_path": None,
                "size_bytes": file_size(chosen),
                "mtime": file_mtime(chosen),
                "format": fmt,
                "confidence": "high",
                "notes": "Matched via CODEX_THREAD_ID.",
            }

    candidates = [
        p
        for p in sessions_dir.rglob("rollout-*.jsonl*")
        if p.is_file() and (p.name.endswith(".jsonl") or p.name.endswith(".jsonl.zst"))
    ]
    if not candidates:
        return None
    chosen = max(candidates, key=file_mtime)
    fmt = "codex-jsonl-zst" if chosen.name.endswith(".zst") else "codex-jsonl"
    m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F-]{27})", chosen.name)
    sid = m.group(1) if m else chosen.stem
    return {
        "found": True,
        "harness": "codex",
        "session_id": sid,
        "path": str(chosen),
        "compact_path": None,
        "size_bytes": file_size(chosen),
        "mtime": file_mtime(chosen),
        "format": fmt,
        "confidence": "medium",
        "notes": "Located newest Codex CLI rollout session by modification time.",
    }


def locate_cursor(home: Path, cwd: Path) -> dict[str, Any] | None:
    encoded = encode_cursor_cwd(cwd)
    transcripts_dir = home / ".cursor" / "projects" / encoded / "agent-transcripts"
    if not transcripts_dir.is_dir():
        return None
    candidates = [p for p in transcripts_dir.rglob("*") if p.is_file() and file_size(p) > 0]
    if not candidates:
        return None
    chosen = max(candidates, key=file_mtime)
    fmt = "cursor-jsonl" if chosen.suffix == ".jsonl" else "text"
    return {
        "found": True,
        "harness": "cursor",
        "session_id": chosen.stem,
        "path": str(chosen),
        "compact_path": None,
        "size_bytes": file_size(chosen),
        "mtime": file_mtime(chosen),
        "format": fmt,
        "confidence": "medium",
        "notes": "Located newest Cursor agent transcript for current workspace.",
    }


def locate_gemini(home: Path) -> dict[str, Any] | None:
    tmp_dir = home / ".gemini" / "tmp"
    if not tmp_dir.is_dir():
        return None
    candidates = [p for p in tmp_dir.glob("*/chats/session-*.json") if p.is_file() and file_size(p) > 0]
    if not candidates:
        return None
    chosen = max(candidates, key=file_mtime)
    return {
        "found": True,
        "harness": "gemini",
        "session_id": chosen.stem,
        "path": str(chosen),
        "compact_path": None,
        "size_bytes": file_size(chosen),
        "mtime": file_mtime(chosen),
        "format": "gemini-json",
        "confidence": "medium",
        "notes": "Located newest Gemini CLI session JSON by modification time.",
    }


def locate_opencode(env: dict[str, str], home: Path) -> dict[str, Any] | None:
    xdg_data = Path(env.get("XDG_DATA_HOME") or (home / ".local" / "share")).expanduser()
    db_path = xdg_data / "opencode" / "opencode.db"
    if db_path.is_file() and file_size(db_path) > 0:
        return {
            "found": True,
            "harness": "opencode",
            "session_id": None,
            "path": str(db_path),
            "compact_path": None,
            "size_bytes": file_size(db_path),
            "mtime": file_mtime(db_path),
            "format": "opencode-sqlite",
            "confidence": "medium",
            "notes": "Found OpenCode SQLite store.",
        }
    return None


def locate_hermes(env: dict[str, str], home: Path) -> dict[str, Any] | None:
    hermes_home = Path(env.get("HERMES_HOME") or (home / ".hermes")).expanduser()
    sessions_dir = hermes_home / "sessions"
    if sessions_dir.is_dir():
        candidates = [p for p in sessions_dir.rglob("*") if p.is_file() and file_size(p) > 0]
        if candidates:
            chosen = max(candidates, key=file_mtime)
            return {
                "found": True,
                "harness": "hermes",
                "session_id": chosen.stem,
                "path": str(chosen),
                "compact_path": None,
                "size_bytes": file_size(chosen),
                "mtime": file_mtime(chosen),
                "format": "text",
                "confidence": "medium",
                "notes": "Located newest Hermes session file.",
            }
    db_path = hermes_home / "state.db"
    if db_path.is_file() and file_size(db_path) > 0:
        return {
            "found": True,
            "harness": "hermes",
            "session_id": None,
            "path": str(db_path),
            "compact_path": None,
            "size_bytes": file_size(db_path),
            "mtime": file_mtime(db_path),
            "format": "sqlite",
            "confidence": "low",
            "notes": "Found Hermes state.db.",
        }
    return None


def locate_context(
    cwd: Path,
    harness: str = "auto",
    env: dict[str, str] | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    env = dict(os.environ) if env is None else env
    home = Path.home() if home is None else home

    if harness != "auto":
        dispatch = {
            "agy": lambda: locate_agy(env, home),
            "claude": lambda: locate_claude(env, home, cwd),
            "codex": lambda: locate_codex(env, home),
            "cursor": lambda: locate_cursor(home, cwd),
            "gemini": lambda: locate_gemini(home),
            "opencode": lambda: locate_opencode(env, home),
            "hermes": lambda: locate_hermes(env, home),
        }
        result = dispatch[harness]()
        if result:
            return _finalize_locate(result)
        return {
            "found": False,
            "harness": harness,
            "session_id": None,
            "path": None,
            "compact_path": None,
            "size_bytes": 0,
            "format": None,
            "confidence": "none",
            "notes": f"No active context file found for harness '{harness}'.",
        }

    # Priority 1: explicit harness environment signals
    if (
        env.get("ANTIGRAVITY_CONVERSATION_ID")
        or env.get("ANTIGRAVITY_ROOT_CONVERSATION_ID")
        or env.get("ANTIGRAVITY_AGENT")
    ):
        res = locate_agy(env, home)
        if res:
            return _finalize_locate(res)

    if env.get("CLAUDE_CODE_SESSION_ID") or env.get("CLAUDE_SESSION_ID") or env.get("CLAUDECODE"):
        res = locate_claude(env, home, cwd)
        if res:
            return _finalize_locate(res)

    if env.get("CODEX_THREAD_ID") or env.get("CODEX_SANDBOX"):
        res = locate_codex(env, home)
        if res:
            return _finalize_locate(res)

    if env.get("CURSOR_TRACE_ID") or env.get("CURSOR_AGENT"):
        res = locate_cursor(home, cwd)
        if res:
            return _finalize_locate(res)

    if env.get("GEMINI_CLI"):
        res = locate_gemini(home)
        if res:
            return _finalize_locate(res)

    if env.get("OPENCODE"):
        res = locate_opencode(env, home)
        if res:
            return _finalize_locate(res)

    if env.get("HERMES_SESSION_ID") or env.get("HERMES_HOME"):
        res = locate_hermes(env, home)
        if res:
            return _finalize_locate(res)

    # Priority 2: recent modification time fallback (within last 30 minutes)
    now = time.time()
    candidates = []
    for probe in (
        locate_agy(env, home),
        locate_claude(env, home, cwd),
        locate_codex(env, home),
        locate_cursor(home, cwd),
        locate_gemini(home),
    ):
        if probe and probe.get("found") and (now - float(probe.get("mtime", 0.0))) <= 1800:
            candidates.append(probe)

    if candidates:
        chosen = max(candidates, key=lambda item: float(item.get("mtime", 0.0)))
        chosen["confidence"] = "low"
        chosen["notes"] = (
            f"No harness env var set; selected most recently modified session ({chosen['harness']}). Verify before sharing."
        )
        return _finalize_locate(chosen)

    return {
        "found": False,
        "harness": None,
        "session_id": None,
        "path": None,
        "compact_path": None,
        "size_bytes": 0,
        "format": None,
        "confidence": "none",
        "notes": "No active calling-harness context file detected.",
    }


def _finalize_locate(result: dict[str, Any]) -> dict[str, Any]:
    out = dict(result)
    mtime = out.pop("mtime", None)
    if mtime:
        out["modified_utc"] = datetime.fromtimestamp(float(mtime), timezone.utc).isoformat()
    else:
        out["modified_utc"] = None
    return out


def _read_lines_maybe_zst(path: Path) -> list[str]:
    if path.name.endswith(".zst"):
        zstd = shutil.which("zstd")
        if not zstd:
            raise RuntimeError(f"Cannot read compressed transcript {path} without 'zstd' on PATH.")
        proc = subprocess.run(
            [zstd, "-dc", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Failed to decompress {path}: {proc.stderr.strip()}")
        return proc.stdout.splitlines()
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _extract_text_blocks(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                item_type = item.get("type")
                if item_type in ("text", "input_text", "output_text"):
                    text = item.get("text")
                    if isinstance(text, str) and text.strip():
                        parts.append(text.strip())
        return "\n\n".join(parts).strip()
    return ""


def parse_agy_jsonl(path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    roles = {"USER_INPUT": "user", "PLANNER_RESPONSE": "assistant"}
    for line in _read_lines_maybe_zst(path):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        role = roles.get(event.get("type", ""))
        body = event.get("content")
        if not role or not isinstance(body, str):
            continue
        if role == "user":
            body = body.partition("<ADDITIONAL_METADATA>")[0]
            if "<USER_REQUEST>" in body:
                body = body.partition("<USER_REQUEST>")[2].partition("</USER_REQUEST>")[0]
        body = body.strip()
        if body:
            turns.append((role, body))
    return turns


def parse_claude_jsonl(path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for line in _read_lines_maybe_zst(path):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        etype = event.get("type")
        if etype not in ("user", "assistant"):
            continue
        msg = event.get("message")
        if isinstance(msg, dict):
            role = msg.get("role") or etype
            text = _extract_text_blocks(msg.get("content"))
        else:
            role = etype
            text = _extract_text_blocks(event.get("content"))
        if text:
            turns.append((str(role), text))
    return turns


def parse_codex_jsonl(path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for line in _read_lines_maybe_zst(path):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        etype = event.get("type")
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        if etype == "response_item" and payload.get("type") == "message":
            role = payload.get("role")
            if role in ("user", "assistant"):
                text = _extract_text_blocks(payload.get("content"))
                if text:
                    turns.append((role, text))
        elif etype == "event_msg" and payload.get("type") in ("user_message", "agent_message"):
            role = "user" if payload.get("type") == "user_message" else "assistant"
            msg = payload.get("message")
            if isinstance(msg, str) and msg.strip():
                turns.append((role, msg.strip()))
    return turns


def parse_gemini_json(path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except ValueError:
        return turns
    messages = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(messages, list):
        return turns
    for item in messages:
        if not isinstance(item, dict):
            continue
        raw_role = str(item.get("type") or item.get("role") or "").lower()
        role = "user" if "user" in raw_role else ("assistant" if raw_role in ("gemini", "model", "assistant") else "")
        if not role:
            continue
        text = _extract_text_blocks(item.get("content"))
        if text:
            turns.append((role, text))
    return turns


def parse_opencode_sqlite(path: Path, cwd: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error:
        return turns
    try:
        cur = conn.cursor()
        tables = {
            row[0]
            for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "message" not in tables or "session" not in tables:
            return turns
        cols = {row[1] for row in cur.execute("PRAGMA table_info(session)").fetchall()}
        session_id = None
        if "directory" in cols:
            row = cur.execute(
                "SELECT id FROM session WHERE directory = ? ORDER BY rowid DESC LIMIT 1",
                (str(cwd.resolve()),),
            ).fetchone()
            if row:
                session_id = row[0]
        if not session_id:
            row = cur.execute("SELECT id FROM session ORDER BY rowid DESC LIMIT 1").fetchone()
            if row:
                session_id = row[0]
        if not session_id:
            return turns
        msg_cols = {row[1] for row in cur.execute("PRAGMA table_info(message)").fetchall()}
        if "data" in msg_cols and "session_id" in msg_cols:
            for (raw_data,) in cur.execute(
                "SELECT data FROM message WHERE session_id = ? ORDER BY rowid ASC",
                (session_id,),
            ):
                try:
                    parsed = json.loads(raw_data)
                except ValueError:
                    continue
                role = parsed.get("role")
                text = _extract_text_blocks(parsed.get("content"))
                if role in ("user", "assistant") and text:
                    turns.append((role, text))
    except sqlite3.Error:
        return turns
    finally:
        conn.close()
    return turns


def parse_generic_jsonl_or_text(path: Path) -> list[tuple[str, str]]:
    lines = _read_lines_maybe_zst(path)
    turns: list[tuple[str, str]] = []
    parsed_any = False
    for line in lines:
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        role = obj.get("role")
        text = _extract_text_blocks(obj.get("content") or obj.get("text") or obj.get("message"))
        if role in ("user", "assistant") and text:
            parsed_any = True
            turns.append((role, text))
    if parsed_any:
        return turns
    raw = "\n".join(lines).strip()
    return [("context", raw)] if raw else []


def extract_turns(path: Path, fmt: str | None, cwd: Path) -> list[tuple[str, str]]:
    if fmt == "agy-jsonl":
        return parse_agy_jsonl(path)
    if fmt == "claude-jsonl":
        return parse_claude_jsonl(path)
    if fmt in ("codex-jsonl", "codex-jsonl-zst"):
        return parse_codex_jsonl(path)
    if fmt == "gemini-json":
        return parse_gemini_json(path)
    if fmt == "opencode-sqlite":
        return parse_opencode_sqlite(path, cwd)
    return parse_generic_jsonl_or_text(path)


def format_excerpt(
    turns: list[tuple[str, str]],
    meta: dict[str, Any],
    tail_turns: int = 20,
    max_chars: int = 24000,
) -> str:
    """Format visible turns into a bounded, secret-redacted Markdown excerpt."""
    cleaned = [(role, redact_secrets(text)) for role, text in turns if text.strip()]
    if not cleaned:
        return ""

    # Preserve initial user turn (original goal) plus the tail window
    selected: list[tuple[str, str]] = []
    omitted_count = 0
    if len(cleaned) <= tail_turns:
        selected = cleaned
    else:
        first_user_idx = next((i for i, (r, _) in enumerate(cleaned) if r == "user"), 0)
        tail_start = len(cleaned) - tail_turns
        if first_user_idx < tail_start:
            selected.append(cleaned[first_user_idx])
            omitted_count = tail_start - first_user_idx - 1
            selected.extend(cleaned[tail_start:])
        else:
            omitted_count = tail_start
            selected = cleaned[tail_start:]

    header_lines = [
        "# Calling Harness Context Excerpt",
        f"- **Harness:** {meta.get('harness') or 'unknown'}",
    ]
    if meta.get("session_id"):
        header_lines.append(f"- **Session ID:** `{meta['session_id']}`")
    if meta.get("path"):
        header_lines.append(f"- **Source File:** `{meta['path']}`")
    header_lines.append(f"- **Visible Turns Extracted:** {len(selected)} of {len(cleaned)}")
    header_lines.append("")
    header = "\n".join(header_lines)

    blocks: list[str] = []
    for idx, (role, text) in enumerate(selected):
        if idx == 1 and omitted_count > 0:
            blocks.append(f"_[... {omitted_count} earlier turns omitted ...]_")
        label = "User" if role == "user" else ("Assistant" if role == "assistant" else role.title())
        blocks.append(f"### {label}\n\n{text}")

    body = "\n\n".join(blocks)
    full = f"{header}\n{body}\n"

    if len(full) <= max_chars:
        return full

    # Trim from the oldest middle turns first while preserving header, first turn, and most recent turns
    budget = max(500, max_chars - len(header) - 120)
    if len(blocks) == 1:
        trimmed = blocks[0][-budget:]
        return f"{header}\n_[... truncated to last {len(trimmed)} chars ...]_\n\n{trimmed}\n"

    kept_tail: list[str] = []
    used = 0
    first_block = blocks[0]
    first_budget = min(len(first_block), budget // 4)
    first_piece = (
        first_block
        if len(first_block) <= first_budget
        else first_block[:first_budget] + "\n_[... truncated ...]_"
    )
    remaining = budget - len(first_piece)

    for block in reversed(blocks[1:]):
        sep = 2 if kept_tail else 0
        if used + len(block) + sep <= remaining:
            kept_tail.append(block)
            used += len(block) + sep
        else:
            if not kept_tail and remaining > 200:
                kept_tail.append(block[-(remaining - 40) :])
            break

    kept_tail.reverse()
    middle_note = "_[... earlier turns truncated to fit context budget ...]_"
    parts = [first_piece, middle_note] + kept_tail
    return f"{header}\n" + "\n\n".join(parts) + "\n"


def infer_format(path: Path, harness: str | None) -> str:
    if harness == "agy":
        return "agy-jsonl"
    if harness == "claude":
        return "claude-jsonl"
    if harness == "codex":
        return "codex-jsonl-zst" if path.name.endswith(".zst") else "codex-jsonl"
    if harness == "gemini":
        return "gemini-json"
    if harness == "opencode" or path.suffix == ".db":
        return "opencode-sqlite"
    if path.name in ("transcript_full.jsonl", "transcript.jsonl"):
        return "agy-jsonl"
    if path.name.startswith("rollout-"):
        return "codex-jsonl-zst" if path.name.endswith(".zst") else "codex-jsonl"
    return "text"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    loc = sub.add_parser("locate", help="Locate the calling harness's active context file")
    loc.add_argument("--cwd", type=Path, default=Path.cwd())
    loc.add_argument(
        "--harness",
        default="auto",
        choices=("auto", "agy", "claude", "codex", "cursor", "gemini", "opencode", "hermes"),
    )

    ext = sub.add_parser("extract", help="Extract a bounded, sanitized Markdown excerpt")
    ext.add_argument("--path", type=Path, help="Explicit context file path (skips auto-locate)")
    ext.add_argument("--cwd", type=Path, default=Path.cwd())
    ext.add_argument(
        "--harness",
        default="auto",
        choices=("auto", "agy", "claude", "codex", "cursor", "gemini", "opencode", "hermes"),
    )
    ext.add_argument("--tail-turns", type=int, default=20)
    ext.add_argument("--max-chars", type=int, default=24000)
    ext.add_argument("--output", type=Path, help="Write excerpt to file instead of stdout")

    args = parser.parse_args()

    if args.command == "locate":
        result = locate_context(args.cwd, harness=args.harness)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if args.tail_turns < 1 or args.max_chars < 200:
        parser.error("--tail-turns must be >= 1 and --max-chars must be >= 200")

    if args.path:
        target = args.path.expanduser().resolve()
        if not target.is_file():
            print(f"Context file not found: {target}", file=sys.stderr)
            return 1
        meta = {
            "found": True,
            "harness": None if args.harness == "auto" else args.harness,
            "session_id": target.stem,
            "path": str(target),
            "format": infer_format(target, None if args.harness == "auto" else args.harness),
        }
    else:
        meta = locate_context(args.cwd, harness=args.harness)
        if not meta.get("found") or not meta.get("path"):
            print(meta.get("notes") or "No active context file found.", file=sys.stderr)
            return 1
        target = Path(meta["path"])

    try:
        turns = extract_turns(target, meta.get("format"), args.cwd)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    excerpt = format_excerpt(turns, meta, tail_turns=args.tail_turns, max_chars=args.max_chars)
    if not excerpt:
        print(f"No visible conversation turns extracted from {target}", file=sys.stderr)
        return 1

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(excerpt, encoding="utf-8")
        print(
            json.dumps(
                {
                    "output": str(args.output),
                    "chars": len(excerpt),
                    "harness": meta.get("harness"),
                    "session_id": meta.get("session_id"),
                    "source_path": str(target),
                },
                ensure_ascii=False,
            )
        )
    else:
        sys.stdout.write(excerpt)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0)
