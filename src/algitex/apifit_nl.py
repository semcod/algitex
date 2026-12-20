"""Bounded PL/EN interface for AlgItEx status, ticket, and microtask plan previews."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import shlex
from typing import Any
import unicodedata

from algitex.microtask import MicroTask, TaskType, group_tasks_by_file
from algitex.microtask.classifier import classify_todo_file
from algitex.microtask.slicer import ContextSlicer
from algitex.project import Project
from algitex.tools.tickets import Tickets

MODEL_HINTS: tuple[str, ...] = (
    "none",
    "qwen3-coder:latest",
    "qwen2.5-coder:14b",
    "qwen2.5-coder:70b",
)
TICKET_STATUSES: tuple[str, ...] = (
    "open",
    "in_progress",
    "review",
    "done",
    "blocked",
)
_TIERS: tuple[int, ...] = (0, 1, 2, 3)
_FORBIDDEN_PROMPT_CHARS = ';&|$`<>\\"'


@dataclass(frozen=True)
class _OperationSpec:
    operation_id: str
    title: str
    argv: tuple[str, ...]
    pl_phrases: tuple[str, ...]
    en_phrases: tuple[str, ...]
    context_specs: tuple[dict[str, Any], ...]


_OPERATIONS: tuple[_OperationSpec, ...] = (
    _OperationSpec(
        operation_id="algitex.project.status",
        title="project status",
        argv=("algitex", "status"),
        pl_phrases=(
            "pokaż status projektu",
            "status projektu",
            "podsumowanie projektu",
        ),
        en_phrases=(
            "show project status",
            "project status",
            "project summary",
        ),
        context_specs=(
            {"name": "path", "flag": "--path", "type": "string", "required": False},
        ),
    ),
    _OperationSpec(
        operation_id="algitex.ticket.list",
        title="ticket list",
        argv=("algitex", "ticket", "list"),
        pl_phrases=(
            "pokaż listę ticketów",
            "lista ticketów",
            "pokaż status ticketów",
            "status ticketów",
        ),
        en_phrases=(
            "show ticket list",
            "list tickets",
            "show ticket status",
            "ticket status",
        ),
        context_specs=(
            {"name": "path", "flag": "--path", "type": "string", "required": False},
            {
                "name": "status",
                "flag": "--status",
                "type": "string",
                "required": False,
                "enum": list(TICKET_STATUSES),
            },
        ),
    ),
    _OperationSpec(
        operation_id="algitex.ticket.board",
        title="ticket board",
        argv=("algitex", "ticket", "board"),
        pl_phrases=(
            "pokaż tablicę ticketów",
            "tablica ticketów",
            "tablica kanban",
        ),
        en_phrases=(
            "show ticket board",
            "ticket board",
            "kanban board",
        ),
        context_specs=(
            {"name": "path", "flag": "--path", "type": "string", "required": False},
        ),
    ),
    _OperationSpec(
        operation_id="algitex.microtask.classify",
        title="microtask classify",
        argv=("algitex", "microtask", "classify"),
        pl_phrases=(
            "sklasyfikuj mikrozadania",
            "pokaż klasyfikację mikrozadań",
            "klasyfikacja mikrozadań",
        ),
        en_phrases=(
            "classify microtasks",
            "show microtask classification",
            "microtask classification",
        ),
        context_specs=(
            {"name": "todo", "flag": "--todo", "type": "string", "required": False},
            {
                "name": "tier",
                "flag": "--tier",
                "type": "integer",
                "required": False,
                "enum": list(_TIERS),
            },
            {
                "name": "model",
                "flag": "--model",
                "type": "string",
                "required": False,
                "enum": list(MODEL_HINTS),
            },
        ),
    ),
    _OperationSpec(
        operation_id="algitex.microtask.plan",
        title="microtask plan",
        argv=("algitex", "microtask", "plan"),
        pl_phrases=(
            "pokaż plan mikrozadań",
            "podgląd planu mikrozadań",
            "zaplanuj mikrozadania",
            "plan mikrozadań",
        ),
        en_phrases=(
            "show microtask plan",
            "preview microtask plan",
            "plan microtasks",
            "microtask plan",
        ),
        context_specs=(
            {"name": "todo", "flag": "--todo", "type": "string", "required": False},
            {
                "name": "tier",
                "flag": "--tier",
                "type": "integer",
                "required": False,
                "enum": list(_TIERS),
            },
            {
                "name": "model",
                "flag": "--model",
                "type": "string",
                "required": False,
                "enum": list(MODEL_HINTS),
            },
        ),
    ),
)

_OPERATIONS_BY_ID: dict[str, _OperationSpec] = {
    spec.operation_id: spec for spec in _OPERATIONS
}


def _fold(text: str) -> str:
    """Normalize Polish/ASCII utterances consistently with ApiFit phrase folding."""
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(ch for ch in plain if not unicodedata.combining(ch))


def registry() -> dict[str, Any]:
    """Return the bounded read-only ApiFit registry for AlgItEx."""
    endpoints = []
    for spec in _OPERATIONS:
        endpoints.append(
            {
                "id": spec.operation_id,
                "service": "algitex",
                "title": spec.title,
                "protocol": "cli",
                "readOnly": True,
                "effects": ["read"],
                "requiresConfirmation": False,
                "parameters": [],
                "cli": {
                    "binary": "algitex",
                    "commandTemplate": " ".join(spec.argv),
                },
                "nlIntents": [
                    {"lang": "pl", "phrases": list(spec.pl_phrases)},
                    {"lang": "en", "phrases": list(spec.en_phrases)},
                ],
                "x-apifit-context": [dict(item) for item in spec.context_specs],
            }
        )
    return {
        "schema": "wellmanifest.api-registry/v1",
        "version": "1.0.0",
        "services": [{"id": "algitex", "name": "Algitex", "protocol": "cli"}],
        "endpoints": endpoints,
    }


def _validate_str_arg(name: str, value: str | Path, *, allowed: tuple[str, ...] | None = None) -> str:
    text = str(value) if isinstance(value, Path) else value
    if (
        not isinstance(text, str)
        or not text
        or len(text) > 256
        or not text.isprintable()
        or text.startswith(("-", "@"))
        or any(ch in text for ch in _FORBIDDEN_PROMPT_CHARS)
    ):
        raise ValueError(f"invalid {name} parameter")
    if allowed is not None and text not in allowed:
        raise ValueError(f"unsupported {name} value: {text}")
    return text


def _validate_context(spec: _OperationSpec, raw_kwargs: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    allowed_specs = {item["name"]: item for item in spec.context_specs}
    provided = {k: v for k, v in raw_kwargs.items() if v is not None}
    extra = sorted(set(provided) - set(allowed_specs))
    if extra:
        raise ValueError(f"unsupported context for {spec.operation_id}: {', '.join(extra)}")

    context: dict[str, Any] = {}
    argv = list(spec.argv)
    for item in spec.context_specs:
        name = item["name"]
        if name not in provided:
            continue
        raw_val = provided[name]
        if item["type"] == "integer":
            if type(raw_val) is not int or raw_val not in _TIERS:
                raise ValueError(f"invalid {name} parameter")
            context[name] = raw_val
            argv.extend([item["flag"], str(raw_val)])
        else:
            enum = tuple(item["enum"]) if "enum" in item else None
            val = _validate_str_arg(name, raw_val, allowed=enum)
            context[name] = val
            argv.extend([item["flag"], val])
    return context, argv


def _native_match(prompt: str) -> _OperationSpec:
    if (
        not isinstance(prompt, str)
        or not 0 < len(prompt) <= 512
        or not prompt.isprintable()
        or any(ch in prompt for ch in _FORBIDDEN_PROMPT_CHARS)
    ):
        raise ValueError("expected one bounded natural-language command")
    words = prompt.strip().removesuffix("?").strip().split()
    if words and _fold(words[0]) in ("prosze", "please"):
        words = words[1:]
    if not words:
        raise ValueError("unknown AlgItEx intent")
    phrase = _fold(" ".join(words))
    matches = [
        spec
        for spec in _OPERATIONS
        if any(phrase == _fold(alias) for alias in (*spec.pl_phrases, *spec.en_phrases))
    ]
    if not matches:
        raise ValueError("unknown AlgItEx intent")
    if len(matches) != 1:
        raise ValueError("ambiguous AlgItEx intent")
    return matches[0]


def _apifit():
    try:
        from apifit.ask import ask
    except ModuleNotFoundError as exc:
        if exc.name not in ("apifit", "apifit.ask"):
            raise
        return None, None
    try:
        from apifit.context import ask_context
    except ModuleNotFoundError as exc:
        if exc.name != "apifit.context":
            raise
        ask_context = None
    return ask, ask_context


def _plan_preview(
    prompt: str,
    *,
    path: str | Path | None = None,
    todo: str | Path | None = None,
    status: str | None = None,
    tier: int | None = None,
    model: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Match a bounded PL/EN prompt and return an inert CLI preview and context."""
    spec = _native_match(prompt)
    context, argv = _validate_context(
        spec,
        {"path": path, "todo": todo, "status": status, "tier": tier, "model": model},
    )

    ask, ask_context = _apifit()
    source = "native"
    if ask is not None:
        reg = registry()
        result = ask_context(prompt, reg, context) if ask_context is not None else ask(prompt, reg)
        expected = argv if ask_context is not None else list(spec.argv)
        if (
            not isinstance(result, dict)
            or result.get("schema") != "apifit/ask/v1"
            or result.get("executed") is not False
            or result.get("operation") != spec.operation_id
            or result.get("argv") != expected
        ):
            raise ValueError("conflicting ApiFit command")
        source = "apifit-context" if ask_context is not None else "apifit"

    planned = {
        "schema": "algitex.nl/v1",
        "source": source,
        "operation": spec.operation_id,
        "argv": argv,
        "shell": shlex.join(argv),
        "executed": False,
    }
    return planned, context


def preview(
    prompt: str,
    *,
    path: str | Path | None = None,
    todo: str | Path | None = None,
    status: str | None = None,
    tier: int | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Match a bounded PL/EN prompt and return an inert CLI preview."""
    planned, _ = _plan_preview(
        prompt, path=path, todo=todo, status=status, tier=tier, model=model
    )
    return planned


def _existing_target(value: str | Path, *, expect_dir: bool) -> Path:
    text = _validate_str_arg("path" if expect_dir else "todo", value)
    target = Path(text)
    if target.is_symlink():
        raise ValueError("target must not be a symlink")
    if expect_dir:
        if not target.is_dir():
            raise ValueError(f"directory does not exist: {text}")
    elif not target.is_file():
        raise ValueError(f"file does not exist: {text}")
    parent = target.parent.absolute()
    if parent.resolve() != parent:
        raise ValueError("target path traverses a symlink")
    return target


def _serialize_microtask(task: MicroTask, *, include_context: bool) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": task.id,
        "tier": task.tier,
        "type": task.type.value,
        "model": task.type.model_hint,
        "file": task.file,
        "line_start": task.line_start,
        "line_end": task.line_end,
        "scope": task.function_name or task.class_name or "module",
        "is_algorithmic": task.is_algorithmic,
    }
    if include_context:
        row["context_tokens"] = task.context_tokens
        row["context_start"] = task.context_start
        row["context_end"] = task.context_end
    return row


def _microtask_payload(
    todo_path: Path,
    *,
    tier: int | None,
    model: str | None,
    with_plan: bool,
) -> dict[str, Any]:
    tasks = classify_todo_file(todo_path)
    if tier is not None:
        tasks = [task for task in tasks if task.tier == tier]
    if model is not None:
        tasks = [task for task in tasks if task.type.model_hint == model]

    if with_plan and tasks:
        slicer = ContextSlicer(todo_path.parent)
        for task in tasks:
            slicer.slice(task)

    tier_counts = Counter(task.tier for task in tasks)
    payload: dict[str, Any] = {
        "todo": str(todo_path),
        "summary": {
            "total": len(tasks),
            "tiers": {f"tier_{idx}": tier_counts.get(idx, 0) for idx in _TIERS},
            "estimated_context_tokens": sum(task.context_tokens for task in tasks),
        },
        "tasks": [_serialize_microtask(task, include_context=with_plan) for task in tasks],
    }
    if with_plan:
        type_counts = Counter(task.type for task in tasks)
        payload["model_plan"] = [
            {
                "type": task_type.value,
                "tier": task_type.tier,
                "model": task_type.model_hint,
                "count": count,
            }
            for task_type, count in sorted(
                type_counts.items(), key=lambda item: (item[0].tier, item[0].value)
            )
        ]
        payload["file_batches"] = [batch.stats() for batch in group_tasks_by_file(tasks)]
    return payload


def execute(
    prompt: str,
    *,
    path: str | Path | None = None,
    todo: str | Path | None = None,
    status: str | None = None,
    tier: int | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Execute one matched read-only AlgItEx query or microtask plan preview."""
    planned, context = _plan_preview(
        prompt, path=path, todo=todo, status=status, tier=tier, model=model
    )
    operation = planned["operation"]

    if operation == "algitex.project.status":
        project_dir = _existing_target(context.get("path", "."), expect_dir=True)
        data = Project(str(project_dir)).status()
    elif operation == "algitex.ticket.list":
        project_dir = _existing_target(context.get("path", "."), expect_dir=True)
        items = Tickets(str(project_dir)).list(status=context.get("status"))
        data = {"project": str(project_dir), "tickets": [item.to_dict() for item in items]}
    elif operation == "algitex.ticket.board":
        project_dir = _existing_target(context.get("path", "."), expect_dir=True)
        board = Tickets(str(project_dir)).board()
        data = {
            "project": str(project_dir),
            "board": {col: [item.to_dict() for item in items] for col, items in board.items()},
        }
    elif operation == "algitex.microtask.classify":
        todo_file = _existing_target(context.get("todo", "TODO.md"), expect_dir=False)
        data = _microtask_payload(
            todo_file,
            tier=context.get("tier"),
            model=context.get("model"),
            with_plan=False,
        )
    else:
        todo_file = _existing_target(context.get("todo", "TODO.md"), expect_dir=False)
        data = _microtask_payload(
            todo_file,
            tier=context.get("tier"),
            model=context.get("model"),
            with_plan=True,
        )

    return {
        "schema": "algitex.nl.result/v1",
        "source": planned["source"],
        "operation": operation,
        "argv": planned["argv"],
        "readOnly": True,
        "executed": True,
        "data": data,
    }
