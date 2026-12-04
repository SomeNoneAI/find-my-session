"""Kiro desktop sessions stored under ~/.kiro/sessions.

Verified against Kiro 1.6.32 (kiroAgent 1.1.1307) on macOS. Each session has
one session.json metadata file and, after the first turn, one messages.jsonl
event stream. Sub-execution logs, snapshots, and external tool outputs are not
part of the top-level transcript.
"""

from __future__ import annotations

import os
import re
from collections import Counter, OrderedDict, deque
from datetime import datetime
from pathlib import Path
from typing import Any, Deque, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from ..models import Exchange, SessionDetail, SessionSummary, ToolCall, UserPrompt
from ..util import (
    UTC,
    block_text,
    iter_file_records,
    iter_head_records,
    iter_tail_records,
    load_json_object,
    normalize_text,
    one_line,
    parse_timestamp,
)
from .base import HarnessAdapter
from .common import choose_title, file_path, is_generic, tool_detail

HEAD_BYTES = 2_000_000
HEAD_RECORDS = 400
TAIL_BYTES = 1_500_000
TAIL_BYTES_EXTENDED = 4_000_000
MAX_PROMPT_CHARS = 4_000
MAX_SUMMARY_CHARS = 20_000
MAX_ASSISTANT_CHARS = 5_000

COMPACT_PREFIX = (
    "[SYSTEM NOTE: This conversation was summarized to fit into the context "
    "window. Below is the structured output of that summarization.]"
)
EDIT_TOOLS = {"fs_write", "str_replace", "delete_file"}
TEXT_KEYS = (
    "command",
    "path",
    "file_path",
    "description",
    "pattern",
    "prompt",
    "query",
    "url",
)
FILE_KEYS = ("path", "file_path", "target_file")


def _payload(record: Dict[str, Any]) -> Dict[str, Any]:
    payload = record.get("payload")
    return payload if isinstance(payload, dict) else {}


def _timestamp(record: Dict[str, Any]) -> Optional[datetime]:
    return parse_timestamp(record.get("timestamp"))


def _clean_prompt(value: str) -> str:
    text = value.strip()
    for tag in (
        "system-reminder",
        "task-notification",
        "command-message",
        "command-name",
        "user-prompt-submit-hook",
    ):
        text = re.sub(r"<%s\b[^>]*>.*?</%s>" % (tag, tag), "", text, flags=re.S)
    return text.strip()


def _content(payload: Dict[str, Any]) -> str:
    content = payload.get("content")
    return content if isinstance(content, str) else ""


def _compaction_text(record: Dict[str, Any]) -> str:
    payload = _payload(record)
    if payload.get("type") not in ("agent_note", "user", "assistant", "session_start"):
        return ""
    text = _content(payload).strip()
    if not text.startswith(COMPACT_PREFIX):
        return ""
    return text


def _prompt_from_record(record: Dict[str, Any]) -> str:
    payload = _payload(record)
    if payload.get("type") != "user" or _compaction_text(record):
        return ""
    return _clean_prompt(_content(payload))


def _display_id(raw_id: str) -> str:
    return raw_id[5:] if raw_id.startswith("sess_") else raw_id


def _error_text(payload: Dict[str, Any]) -> str:
    if payload.get("type") != "session_metadata" or payload.get("key") != "displayError":
        return ""
    value = payload.get("value")
    if not isinstance(value, dict):
        return one_line(value, 500) if isinstance(value, str) else ""
    message = value.get("message")
    if not isinstance(message, str) or not message.strip():
        return ""
    error_type = value.get("errorType")
    if isinstance(error_type, str) and error_type.strip():
        return one_line(error_type.strip() + ": " + message.strip(), 500)
    return one_line(message, 500)


def _metadata_path(path: Path) -> Path:
    path = Path(path).expanduser()
    if path.is_dir() and path.name.startswith("sess_"):
        return path / "session.json"
    if path.name in ("session.json", "messages.jsonl"):
        return path.parent / "session.json"
    raise ValueError("not a Kiro session source: %s" % path)


def _read_metadata(path: Path) -> Dict[str, Any]:
    try:
        data = load_json_object(path.read_bytes())
    except OSError as exc:
        raise ValueError("cannot read Kiro session metadata: %s" % path) from exc
    if data is None:
        raise ValueError("cannot read Kiro session metadata: %s" % path)
    return data


def _first_string(value: Any) -> str:
    if not isinstance(value, list):
        return ""
    for item in value:
        if isinstance(item, str) and item.strip():
            return item.strip()
    return ""


class KiroAdapter(HarnessAdapter):
    name = "kiro"
    aliases = ("kiro", "kiro-desktop")
    variants = "desktop"
    store_hint = "~/.kiro/sessions"
    home_env = "FMS_KIRO_HOME"

    def home(self) -> Path:
        override = os.environ.get(self.home_env)
        if override:
            return Path(override).expanduser()
        return Path.home() / ".kiro"

    def session_roots(self) -> List[Path]:
        return [self.home() / "sessions"]

    def iter_session_paths(self) -> Iterator[Path]:
        root = self.home() / "sessions"
        if not root.is_dir():
            return
        pending: List[Tuple[float, Path]] = []
        for path in root.glob("*/*/session.json"):
            if not path.is_file() or not path.parent.name.startswith("sess_"):
                continue
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0
            pending.append((mtime, path))
        pending.sort(key=lambda item: item[0], reverse=True)
        for _, path in pending:
            yield path

    def session_id_for(self, path: Path) -> str:
        try:
            metadata = _metadata_path(path)
        except ValueError:
            return ""
        return _display_id(metadata.parent.name)

    def find(self, needle: str) -> List[SessionSummary]:
        wanted = needle.strip().casefold()
        if wanted.startswith("sess_"):
            wanted = wanted[5:]
        matches: List[SessionSummary] = []
        for path in self.iter_session_paths():
            raw_id = path.parent.name
            keys = (raw_id, _display_id(raw_id))
            if not any(key.casefold().startswith(wanted) for key in keys):
                continue
            try:
                matches.append(self.summarize(path))
            except (OSError, ValueError):
                continue
        return matches

    def summarize(self, path: Path) -> SessionSummary:
        metadata_path = _metadata_path(path)
        metadata = _read_metadata(metadata_path)
        messages = metadata_path.parent / "messages.jsonl"
        head = list(iter_head_records(messages, HEAD_BYTES, HEAD_RECORDS))
        tail = iter_tail_records(messages, TAIL_BYTES)

        head_prompts = [
            (text, _timestamp(record))
            for record in head
            for text in (_prompt_from_record(record),)
            if text
        ]
        tail_prompts = [
            (text, _timestamp(record))
            for record in tail
            for text in (_prompt_from_record(record),)
            if text
        ]
        for window in (TAIL_BYTES_EXTENDED,):
            if tail_prompts or not messages.is_file():
                break
            tail = iter_tail_records(messages, window)
            tail_prompts = [
                (text, _timestamp(record))
                for record in tail
                for text in (_prompt_from_record(record),)
                if text
            ]

        first_prompt = (
            block_text(head_prompts[0][0], MAX_PROMPT_CHARS) if head_prompts else ""
        )
        last_prompt = (
            block_text(tail_prompts[-1][0], MAX_PROMPT_CHARS) if tail_prompts else ""
        )
        if not first_prompt:
            first_prompt = last_prompt
        if not last_prompt:
            last_prompt = first_prompt

        title = one_line(str(metadata.get("title") or ""), 100)
        if not title or is_generic(title):
            title = choose_title(first_prompt, last_prompt)
        raw_id = metadata_path.parent.name
        session_id = _display_id(raw_id)
        if not title:
            title = session_id

        started = parse_timestamp(metadata.get("createdAt"))
        updated = parse_timestamp(metadata.get("lastModifiedAt"))
        if started is None:
            started = next(
                (stamp for stamp in (_timestamp(record) for record in head) if stamp),
                None,
            )
        if updated is None:
            updated = next(
                (
                    stamp
                    for stamp in (_timestamp(record) for record in reversed(tail))
                    if stamp
                ),
                None,
            )
        if updated is None:
            try:
                source = messages if messages.is_file() else metadata_path
                updated = datetime.fromtimestamp(source.stat().st_mtime, tz=UTC)
            except OSError:
                updated = started or datetime.now(tz=UTC)
        if started is None:
            started = updated

        try:
            size = messages.stat().st_size
        except OSError:
            size = 0
        return SessionSummary(
            harness=self.name,
            session_id=session_id,
            path=metadata_path,
            cwd=_first_string(metadata.get("workspacePaths"))
            or _first_string(metadata.get("rootPaths")),
            updated=updated,
            title=title,
            first_prompt=first_prompt,
            last_prompt=last_prompt,
            started=started,
            branch="",
            model=str(metadata.get("modelId") or ""),
            entrypoint="desktop",
            version=str(metadata.get("schemaVersion") or ""),
            size=size,
            variants=self.variants,
            archived=False,
        )

    def iter_prompts(self, summary: SessionSummary) -> Iterator[UserPrompt]:
        messages = summary.path.parent / "messages.jsonl"
        for record in iter_file_records(messages):
            text = _prompt_from_record(record)
            if text:
                yield UserPrompt(text=text, timestamp=_timestamp(record))

    def load(self, summary: SessionSummary) -> SessionDetail:
        messages = summary.path.parent / "messages.jsonl"
        exchanges: Deque[Exchange] = deque(maxlen=50)
        current: Optional[Exchange] = None
        compact_summary = ""
        tool_counts: Counter = Counter()
        recent_tools: Deque[ToolCall] = deque(maxlen=20)
        edited: "OrderedDict[str, int]" = OrderedDict()
        first_prompt = summary.first_prompt
        last_prompt = summary.last_prompt
        started = summary.started
        updated = summary.updated
        turn_count = 0

        def append_current() -> None:
            nonlocal current
            if current is None:
                return
            if current.user_text or current.assistant_texts or current.tools:
                exchanges.append(current)
            current = None

        for record in iter_file_records(messages):
            timestamp = _timestamp(record)
            if timestamp is not None:
                if started is None or timestamp < started:
                    started = timestamp
                if updated is None or timestamp > updated:
                    updated = timestamp
            payload = _payload(record)

            compact = _compaction_text(record)
            if compact:
                compact_summary = block_text(compact, MAX_SUMMARY_CHARS)
                continue

            prompt = _prompt_from_record(record)
            if prompt:
                append_current()
                cleaned = block_text(prompt, MAX_PROMPT_CHARS)
                current = Exchange(user_text=cleaned, timestamp=timestamp)
                turn_count += 1
                last_prompt = cleaned
                if not first_prompt:
                    first_prompt = cleaned
                continue

            payload_type = payload.get("type")
            if payload_type == "assistant":
                if payload.get("operationType") == "Reasoning":
                    continue
                text = _content(payload).strip()
                if text:
                    if current is None:
                        current = Exchange(timestamp=timestamp)
                    current.assistant_texts.append(
                        block_text(text, MAX_ASSISTANT_CHARS)
                    )
                    if len(current.assistant_texts) > 3:
                        current.assistant_texts = current.assistant_texts[-3:]
                continue

            if payload_type == "tool_call":
                name = str(payload.get("toolName") or "tool")
                arguments = payload.get("args")
                tool = ToolCall(
                    name=name,
                    detail=tool_detail(arguments, TEXT_KEYS),
                    timestamp=timestamp,
                )
                if current is None:
                    current = Exchange(timestamp=timestamp)
                current.tools.append(tool)
                if len(current.tools) > 8:
                    current.tools = current.tools[-8:]
                tool_counts[name] += 1
                recent_tools.append(tool)
                if name in EDIT_TOOLS:
                    edited_path = file_path(arguments, summary.cwd, FILE_KEYS)
                    if edited_path:
                        edited[edited_path] = edited.pop(edited_path, 0) + 1
                continue

            error = _error_text(payload)
            if error:
                if current is None:
                    current = Exchange(timestamp=timestamp)
                current.assistant_texts.append("[API error] " + error)
                if len(current.assistant_texts) > 3:
                    current.assistant_texts = current.assistant_texts[-3:]

        append_current()
        if not first_prompt:
            first_prompt = last_prompt
        summary.first_prompt = first_prompt
        summary.last_prompt = last_prompt
        summary.started = started
        summary.updated = updated or summary.updated
        return SessionDetail(
            summary=summary,
            compact_summary=compact_summary,
            todos=[],
            exchanges=list(exchanges),
            edited_files=[
                {"path": path, "count": count}
                for path, count in list(edited.items())[-30:]
            ],
            tool_counts=dict(tool_counts.most_common()),
            recent_tools=list(recent_tools),
            turn_count=turn_count,
        )

    def contains(self, summary: SessionSummary, tokens: Sequence[str]) -> bool:
        remaining: Set[str] = {normalize_text(token) for token in tokens if token}
        remaining.discard("")
        if not remaining:
            return True
        messages = summary.path.parent / "messages.jsonl"
        for path in (summary.path, messages):
            overlap = b""
            try:
                with open(path, "rb") as handle:
                    while remaining:
                        chunk = handle.read(4 * 1024 * 1024)
                        if not chunk:
                            break
                        data = overlap + chunk
                        text = normalize_text(data.decode("utf-8", "ignore"))
                        for token in tuple(remaining):
                            if token in text:
                                remaining.discard(token)
                        overlap = data[-512:]
            except OSError:
                continue
            if not remaining:
                return True
        return not remaining
