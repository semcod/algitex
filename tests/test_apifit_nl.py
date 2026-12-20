"""Tests for bounded AlgItEx PL/EN ApiFit registry, previews, and read-only CLI handlers."""

from __future__ import annotations

import json
import shlex
from pathlib import Path

from click.testing import CliRunner
import pytest

from algitex import apifit_nl
from algitex.cli import app
from algitex.tools.tickets import Tickets

runner = CliRunner()

CASE_DATA = [
    ("pokaż status projektu", "algitex.project.status", ["algitex", "status"]),
    ("pokaz status projektu?", "algitex.project.status", ["algitex", "status"]),
    ("proszę podsumowanie projektu", "algitex.project.status", ["algitex", "status"]),
    ("show project status", "algitex.project.status", ["algitex", "status"]),
    ("Please project summary?", "algitex.project.status", ["algitex", "status"]),
    ("pokaż listę ticketów", "algitex.ticket.list", ["algitex", "ticket", "list"]),
    ("status ticketow?", "algitex.ticket.list", ["algitex", "ticket", "list"]),
    ("show ticket status", "algitex.ticket.list", ["algitex", "ticket", "list"]),
    ("list tickets", "algitex.ticket.list", ["algitex", "ticket", "list"]),
    ("pokaż tablicę ticketów", "algitex.ticket.board", ["algitex", "ticket", "board"]),
    ("tablica kanban", "algitex.ticket.board", ["algitex", "ticket", "board"]),
    ("show ticket board", "algitex.ticket.board", ["algitex", "ticket", "board"]),
    ("sklasyfikuj mikrozadania", "algitex.microtask.classify", ["algitex", "microtask", "classify"]),
    ("klasyfikacja mikrozadan?", "algitex.microtask.classify", ["algitex", "microtask", "classify"]),
    ("classify microtasks", "algitex.microtask.classify", ["algitex", "microtask", "classify"]),
    ("pokaż plan mikrozadań", "algitex.microtask.plan", ["algitex", "microtask", "plan"]),
    ("zaplanuj mikrozadania", "algitex.microtask.plan", ["algitex", "microtask", "plan"]),
    ("preview microtask plan?", "algitex.microtask.plan", ["algitex", "microtask", "plan"]),
    ("Please plan microtasks", "algitex.microtask.plan", ["algitex", "microtask", "plan"]),
]


@pytest.mark.parametrize("prompt, operation, expected_argv", CASE_DATA)
def test_native_preview_pl_en_parity(monkeypatch, prompt, operation, expected_argv):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    res = apifit_nl.preview(prompt)
    assert res["schema"] == "algitex.nl/v1"
    assert res["source"] == "native"
    assert res["operation"] == operation
    assert res["argv"] == expected_argv
    assert shlex.split(res["shell"]) == expected_argv
    assert res["executed"] is False


def test_native_context_bound_previews(monkeypatch):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    plan_res = apifit_nl.preview(
        "pokaż plan mikrozadań",
        todo="TODO.md",
        tier=1,
        model="qwen3-coder:latest",
    )
    assert plan_res["argv"] == [
        "algitex",
        "microtask",
        "plan",
        "--todo",
        "TODO.md",
        "--tier",
        "1",
        "--model",
        "qwen3-coder:latest",
    ]
    assert shlex.split(plan_res["shell"]) == plan_res["argv"]
    assert plan_res["executed"] is False

    ticket_res = apifit_nl.preview("list tickets", path="proj", status="open")
    assert ticket_res["argv"] == [
        "algitex",
        "ticket",
        "list",
        "--path",
        "proj",
        "--status",
        "open",
    ]


@pytest.mark.parametrize("prompt, operation, expected_argv", CASE_DATA)
def test_apifit_ask_parity(monkeypatch, prompt, operation, expected_argv):
    api = pytest.importorskip("apifit.ask")
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (api.ask, None))
    res = apifit_nl.preview(prompt)
    assert res["source"] == "apifit"
    assert res["operation"] == operation
    assert res["argv"] == expected_argv
    assert res["executed"] is False


def test_apifit_context_parity(monkeypatch):
    api = pytest.importorskip("apifit.ask")
    ctx = pytest.importorskip("apifit.context")
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (api.ask, ctx.ask_context))

    res = apifit_nl.preview(
        "plan microtasks",
        todo="TODO.md",
        tier=0,
        model="none",
    )
    assert res["source"] == "apifit-context"
    assert res["operation"] == "algitex.microtask.plan"
    assert res["argv"] == [
        "algitex",
        "microtask",
        "plan",
        "--todo",
        "TODO.md",
        "--tier",
        "0",
        "--model",
        "none",
    ]
    assert res["executed"] is False


def test_registry_contract_is_read_only_only():
    reg = apifit_nl.registry()
    assert reg["schema"] == "wellmanifest.api-registry/v1"
    ids = [ep["id"] for ep in reg["endpoints"]]
    assert ids == [
        "algitex.project.status",
        "algitex.ticket.list",
        "algitex.ticket.board",
        "algitex.microtask.classify",
        "algitex.microtask.plan",
    ]
    for ep in reg["endpoints"]:
        assert ep["readOnly"] is True
        assert ep["effects"] == ["read"]
        assert ep["requiresConfirmation"] is False
        assert ep["protocol"] == "cli"
        assert "run" not in ep["cli"]["commandTemplate"].split()


@pytest.mark.parametrize(
    "prompt",
    [
        "",
        "status",
        "plan",
        "run microtasks",
        "execute microtasks",
        "uruchom mikrozadania",
        "wykonaj mikrozadania",
        "algitex go",
        "fix all bugs",
        "pokaż plan mikrozadań i status ticketów",
        "show microtask plan --execute",
        "show ticket status; rm -rf /",
        "plan microtasks\nrun microtasks",
    ],
)
def test_invalid_or_execution_prompts_rejected_before_apifit(monkeypatch, prompt):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: pytest.fail("invalid prompt reached ApiFit"))
    with pytest.raises(ValueError):
        apifit_nl.preview(prompt)


@pytest.mark.parametrize(
    "prompt, kwargs",
    [
        ("plan microtasks", {"status": "open"}),
        ("plan microtasks", {"path": "."}),
        ("plan microtasks", {"tier": 9}),
        ("plan microtasks", {"tier": True}),
        ("plan microtasks", {"model": "evil-model"}),
        ("plan microtasks", {"todo": "-flag.md"}),
        ("plan microtasks", {"todo": "@flag.md"}),
        ("plan microtasks", {"todo": "TODO.md;id"}),
        ("list tickets", {"todo": "TODO.md"}),
        ("list tickets", {"status": "unknown_status"}),
        ("show project status", {"tier": 1}),
    ],
)
def test_invalid_context_rejected(monkeypatch, prompt, kwargs):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    with pytest.raises(ValueError):
        apifit_nl.preview(prompt, **kwargs)


def test_symlinks_rejected_for_execute(monkeypatch, tmp_path):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    real_todo = tmp_path / "real-TODO.md"
    real_todo.write_text("- [ ] src/mod.py:1 - Add docstring for `helper`\n", encoding="utf-8")
    link_todo = tmp_path / "link-TODO.md"
    if hasattr(link_todo, "symlink_to"):
        link_todo.symlink_to(real_todo)
        with pytest.raises(ValueError, match="symlink"):
            apifit_nl.execute("plan microtasks", todo=str(link_todo))


def test_execute_microtask_classify_and_plan_never_run_executor(monkeypatch, tmp_path):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    src_file = tmp_path / "sample.py"
    src_file.write_text(
        "def helper(x):\n"
        "    return x + 1\n",
        encoding="utf-8",
    )
    todo_file = tmp_path / "TODO.md"
    todo_file.write_text(
        f"- [ ] {src_file}:1 - unused import sys\n"
        f"- [ ] {src_file}:1 - add docstring for helper `helper`\n",
        encoding="utf-8",
    )

    classified = apifit_nl.execute("sklasyfikuj mikrozadania", todo=str(todo_file))
    assert classified["readOnly"] is True
    assert classified["executed"] is True
    assert classified["data"]["summary"]["total"] == 2

    planned = apifit_nl.execute("pokaż plan mikrozadań", todo=str(todo_file), tier=1)
    assert planned["readOnly"] is True
    assert planned["data"]["summary"]["total"] == 1
    assert planned["data"]["tasks"][0]["tier"] == 1
    assert planned["data"]["tasks"][0]["model"] == "qwen3-coder:latest"
    assert planned["data"]["tasks"][0]["context_tokens"] > 0
    assert len(planned["data"]["file_batches"]) == 1


def test_execute_project_status_and_tickets(monkeypatch, tmp_path):
    monkeypatch.setattr(apifit_nl, "_apifit", lambda: (None, None))
    (tmp_path / "app.py").write_text("def ok():\n    return 1\n", encoding="utf-8")
    t = Tickets(str(tmp_path))
    t.add("Inspect status", priority="high", type="task")

    listed = apifit_nl.execute("show ticket status", path=str(tmp_path), status="open")
    assert len(listed["data"]["tickets"]) == 1
    assert listed["data"]["tickets"][0]["title"] == "Inspect status"

    board = apifit_nl.execute("tablica ticketów", path=str(tmp_path))
    assert len(board["data"]["board"]["open"]) == 1

    proj = apifit_nl.execute("pokaż status projektu", path=str(tmp_path))
    assert proj["data"]["tickets"]["open"] == 1
    assert "health" in proj["data"]


def test_cli_api_registry_nl_and_subcommands(tmp_path):
    src_file = tmp_path / "demo.py"
    src_file.write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
    todo_file = tmp_path / "TODO.md"
    todo_file.write_text(
        f"- [ ] {src_file}:1 - unused import os\n"
        f"- [ ] {src_file}:1 - add docstring for helper `greet`\n",
        encoding="utf-8",
    )
    Tickets(str(tmp_path)).add("Open item", priority="normal", type="task")

    reg_res = runner.invoke(app, ["api-registry"])
    assert reg_res.exit_code == 0, reg_res.output
    reg_doc = json.loads(reg_res.stdout)
    assert reg_doc["schema"] == "wellmanifest.api-registry/v1"
    assert len(reg_doc["endpoints"]) == 5

    prev_res = runner.invoke(app, ["nl", "pokaż plan mikrozadań", "--todo", str(todo_file), "--tier", "1"])
    assert prev_res.exit_code == 0, prev_res.output
    prev_doc = json.loads(prev_res.stdout)
    assert prev_doc["executed"] is False
    assert prev_doc["operation"] == "algitex.microtask.plan"

    run_res = runner.invoke(app, ["nl", "plan microtasks", "--todo", str(todo_file), "--model", "none", "--run"])
    assert run_res.exit_code == 0, run_res.output
    run_doc = json.loads(run_res.stdout)
    assert run_doc["readOnly"] is True
    assert run_doc["data"]["summary"]["total"] == 1
    assert run_doc["data"]["tasks"][0]["tier"] == 0

    bad_res = runner.invoke(app, ["nl", "execute microtasks"])
    assert bad_res.exit_code == 2
    bad_doc = json.loads(bad_res.stdout)
    assert bad_doc["status"] == "blocked"

    mt_res = runner.invoke(app, ["microtask", "plan", "--todo", str(todo_file), "--tier", "1"])
    assert mt_res.exit_code == 0, mt_res.output
    assert "Execution plan" in mt_res.stdout

    tk_res = runner.invoke(app, ["ticket", "list", "--path", str(tmp_path), "--status", "open"])
    assert tk_res.exit_code == 0, tk_res.output
    assert "DLP-0001" in tk_res.stdout
