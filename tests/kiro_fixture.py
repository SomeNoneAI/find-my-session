"""Build a synthetic Kiro desktop store for tests.

Every identifier, path, prompt, and tool payload is invented. The store is
generated at runtime so malformed records and large-session cases stay easy to
change without committing real session data.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

SESSION_MAIN = "e71a0001-1111-4a1b-8c1d-111111111111"
SESSION_PLAIN = "e71a0002-2222-4b2c-9d2e-222222222222"
SESSION_METADATA = "e71a0003-3333-4c3d-9e4f-333333333333"
SESSION_BAD = "deadbeef-4444-4d4e-8f4a-444444444444"

PROJECT_ALPHA = "/Users/example/project-alpha"
PROJECT_BETA = "/Users/example/project-beta"
TITLE_MAIN = "Inspect the synthetic Kiro session adapter"
TITLE_METADATA = "Metadata-only Kiro session"
MODEL_MAIN = "kiro-synthetic-1"
VERSION_MAIN = "1.0.0"

PROMPTS_MAIN = (
    "Inspect the Kiro session layout and keep the parser bounded.",
    "继续",
    "Add prompt paging and preserve API errors.",
)
PROMPTS_PLAIN = (
    "Opening request for the second synthetic project.",
    "继续",
)
COMPACT_SUMMARY = "## Goal\nKeep the synthetic handoff digest bounded and accurate."
COMPACT_PREFIX = (
    "[SYSTEM NOTE: This conversation was summarized to fit into the context "
    "window. Below is the structured output of that summarization.]"
)
COMPACT_SUFFIX = (
    "[SYSTEM NOTE: This is the end of the conversation summary. "
    "Resume the conversation as outlined above.]"
)
NEEDLE_TOOL_OUTPUT = "synthetic-tool-output-only-needle"
NEEDLE_PLAIN = "synthetic-other-session-only-needle"
NEEDLE_SUBEXECUTION = "synthetic-subexecution-only-needle"
NEEDLE_ATTACHMENT = "synthetic-external-output-only-needle"
NEEDLE_SUBAGENT = "synthetic-subagent-prompt-needle"
NEEDLE_REASONING = "synthetic-private-reasoning-needle"


def _event(timestamp: Any, payload_type: str, **payload: Any) -> Dict[str, Any]:
    payload["type"] = payload_type
    return {"id": "record-synthetic", "timestamp": timestamp, "payload": payload}


def _user(timestamp: Any, text: str) -> Dict[str, Any]:
    return _event(
        timestamp,
        "user",
        content=text,
        documents=[{"name": "ignored-synthetic.pdf"}],
        images=[{"name": "ignored-synthetic.png"}],
        _meta={"kiro": {"peerPromptGeneration": 1, "userMessageTag": "prompt-test"}},
    )


def _assistant(timestamp: Any, text: str, operation: str = "Say") -> Dict[str, Any]:
    return _event(
        timestamp,
        "assistant",
        content=text,
        operationType=operation,
        executionId="execution-synthetic",
    )


def _tool(timestamp: Any, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    return _event(
        timestamp,
        "tool_call",
        toolCallId="call-synthetic-" + name,
        toolName=name,
        args=arguments,
        status="completed",
        executionId="execution-synthetic",
    )


def main_records() -> List[Dict[str, Any]]:
    return [
        _event(
            "2026-10-20T09:00:00Z",
            "agent_note",
            content="<session_context>Injected environment context.</session_context>",
        ),
        _user(
            "2026-10-20T09:01:00Z",
            "<system-reminder> synthetic environment </system-reminder>\n"
            + PROMPTS_MAIN[0],
        ),
        _event("2026-10-20T09:01:01Z", "turn_start", executionId="execution-a"),
        _assistant("2026-10-20T09:01:02Z", NEEDLE_REASONING, "Reasoning"),
        _assistant("2026-10-20T09:01:03Z", "I will inspect the session layout."),
        _tool(
            "2026-10-20T09:02:00Z",
            "read_file",
            {"path": PROJECT_ALPHA + "/src/kiro.py"},
        ),
        _event(
            "2026-10-20T09:02:01Z",
            "tool_result",
            toolCallId="call-synthetic-read_file",
            content=NEEDLE_TOOL_OUTPUT,
            success=True,
        ),
        _tool(
            "2026-10-20T09:03:00Z",
            "str_replace",
            {"path": "src/kiro.py", "old_string": "old", "new_string": "new"},
        ),
        _tool(
            "2026-10-20T09:04:00Z",
            "fs_write",
            {"path": PROJECT_ALPHA + "/docs/kiro.md", "text": "synthetic docs"},
        ),
        _tool(
            "2026-10-20T09:05:00Z",
            "delete_file",
            {"path": PROJECT_ALPHA + "/src/old.py"},
        ),
        _event(
            "2026-10-20T09:06:00Z",
            "sub_agent_start",
            prompt=NEEDLE_SUBAGENT,
            subSessionId="sess_child-synthetic",
            subAgentName="synthetic-agent",
        ),
        _event(
            "2026-10-20T09:06:01Z",
            "sub_agent_complete",
            response="Synthetic sidechain response.",
            subSessionId="sess_child-synthetic",
        ),
        _user("2026-10-20T09:07:00Z", PROMPTS_MAIN[1]),
        _assistant("2026-10-20T09:07:01Z", "Continuing with the synthetic task."),
        _event(
            "2026-10-20T09:08:00Z",
            "agent_note",
            content=COMPACT_PREFIX + "\n" + COMPACT_SUMMARY + "\n" + COMPACT_SUFFIX,
            noteUserRequests=[PROMPTS_MAIN[0]],
        ),
        _event(
            "2026-10-20T09:08:01Z",
            "tombstone",
            kind="summarization",
            effectiveFromMessageId="record-synthetic",
        ),
        _user("2026-10-20T09:09:00Z", PROMPTS_MAIN[2]),
        _assistant("2026-10-20T09:09:01Z", "Prompt paging is ready."),
        _tool(
            "2026-10-20T09:10:00Z",
            "execute_bash",
            {"command": "python3 -m unittest tests.test_kiro", "description": "Run tests"},
        ),
        _event(
            "2026-10-20T09:10:01Z",
            "session_metadata",
            key="displayError",
            value={"message": "synthetic provider quota exceeded", "errorType": "QUOTA"},
        ),
        _event(
            "2026-10-20T09:10:02Z",
            "session_metadata",
            key="contextUsage",
            value={"usagePercentage": 42.5},
        ),
        _event(
            "2026-10-20T09:10:03Z",
            "usage_summary",
            promptTurnSummaries=[
                {"unit": "credit", "unitPlural": "credits", "usage": 1.25}
            ],
            elapsedTime=1000,
        ),
        _event(
            "2026-10-20T09:10:04Z",
            "session_start",
            content="Injected session-start content, not a human prompt.",
            forcedRole="user",
        ),
        _event("2026-10-20T09:10:05Z", "turn_end", stopReason="end_turn"),
    ]


def write_session(
    home: Path,
    session_id: str,
    *,
    title: str,
    cwd: str,
    created: str,
    updated: Any,
    records: Optional[Iterable[Dict[str, Any]]] = None,
    model: str = MODEL_MAIN,
    workspace: str = "synthetic-workspace",
    partial_final_line: bool = False,
) -> Path:
    session_dir = home / "sessions" / workspace / ("sess_" + session_id)
    session_dir.mkdir(parents=True, exist_ok=True)
    metadata = {
        "schemaVersion": VERSION_MAIN,
        "dataModelVersion": 1,
        "id": "sess_" + session_id,
        "title": title,
        "agentMode": "vibe",
        "workspacePaths": [cwd],
        "rootPaths": [cwd],
        "createdAt": created,
        "lastModifiedAt": updated,
        "status": "idle",
    }
    if model:
        metadata["modelId"] = model
    path = session_dir / "session.json"
    path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if records is not None:
        with (session_dir / "messages.jsonl").open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            if partial_final_line:
                handle.write('{"id":"partial-synthetic"')
    if isinstance(updated, str):
        stamp = datetime.fromisoformat(updated.replace("Z", "+00:00")).timestamp()
    else:
        stamp = float(updated) / 1000.0
    for item in (path, session_dir / "messages.jsonl"):
        if item.is_file():
            os.utime(item, (stamp, stamp))
    return path


def build_kiro_home(home: Path) -> Path:
    home.mkdir(parents=True, exist_ok=True)
    main_path = write_session(
        home,
        SESSION_MAIN,
        title=TITLE_MAIN,
        cwd=PROJECT_ALPHA,
        created="2026-10-20T09:00:00Z",
        updated="2026-10-27T15:30:00Z",
        records=main_records(),
        partial_final_line=True,
    )
    write_session(
        home,
        SESSION_PLAIN,
        title="继续",
        cwd=PROJECT_BETA,
        created="2026-10-21T10:00:00Z",
        updated="2026-10-25T11:00:00Z",
        records=[
            _user(1792790000000, PROMPTS_PLAIN[0]),
            _event(
                1792790001000,
                "tool_result",
                toolCallId="call-plain",
                content=NEEDLE_PLAIN,
                success=True,
            ),
            _user(1792790002000, PROMPTS_PLAIN[1]),
        ],
        model="",
        workspace="synthetic-workspace-beta",
    )
    write_session(
        home,
        SESSION_METADATA,
        title=TITLE_METADATA,
        cwd=PROJECT_BETA,
        created="2026-10-26T12:00:00Z",
        updated="2026-10-26T12:00:00Z",
        records=None,
        model="",
        workspace="synthetic-workspace-beta",
    )
    bad_dir = home / "sessions" / "synthetic-workspace-beta" / ("sess_" + SESSION_BAD)
    bad_dir.mkdir(parents=True, exist_ok=True)
    (bad_dir / "session.json").write_text('{"title": "broken"', encoding="utf-8")

    main_dir = main_path.parent
    subexecution = main_dir / "sub-executions" / "child-synthetic.jsonl"
    subexecution.parent.mkdir(parents=True, exist_ok=True)
    subexecution.write_text(
        json.dumps(_user("2026-10-20T09:06:00Z", NEEDLE_SUBEXECUTION)) + "\n",
        encoding="utf-8",
    )
    output = main_dir / "tool-outputs" / "execute_bash-call-synthetic.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(NEEDLE_ATTACHMENT, encoding="utf-8")
    snapshot = main_dir / "snapshots" / "synthetic" / "notes.md"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(NEEDLE_ATTACHMENT, encoding="utf-8")

    index = home / "sessions" / "synthetic-workspace" / ".index" / "index.json"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(
        json.dumps(
            {
                "schemaVersion": 3,
                "entries": [
                    {
                        "id": "sess_" + SESSION_MAIN,
                        "title": "Stale synthetic cache title must not win",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    session_index = home / "session-index" / "synthetic-workspace.jsonl"
    session_index.parent.mkdir(parents=True, exist_ok=True)
    session_index.write_text(
        json.dumps(
            {
                "op": "add",
                "sessionPath": "synthetic-workspace/sess_" + SESSION_MAIN,
                "at": 1792790000000,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return home
