"""Ticket subcommands for algitex CLI."""

from __future__ import annotations

from typing import Optional

from clickmd import command, option, argument
from rich.console import Console
from rich.table import Table

console = Console()


@command()
@argument("title")
@option("--priority", "-p", default="normal")
@option("--type", "-t", default="task")
def ticket_add(title: str, priority: str, type: str):
    """Add a new ticket."""
    from algitex.tools.tickets import Tickets

    ticket = Tickets().add(title, priority=priority, type=type)
    console.print(f"\u2705 Created: [bold]{ticket.id}[/] \u2014 {ticket.title}")


@command()
@option("--path", "-p", default=".", help="Project directory.")
@option("--status", "-s")
def ticket_list(path: str, status: Optional[str]) -> None:
    """List tickets."""
    from algitex.tools.tickets import Tickets

    tickets = Tickets(path).list(status=status)
    if not tickets:
        console.print("No tickets.")
        return
    table = Table(title="Tickets")
    table.add_column("ID")
    table.add_column("Status")
    table.add_column("Priority")
    table.add_column("Type")
    table.add_column("Title")
    for t in tickets:
        table.add_row(t.id, t.status, t.priority, t.type, t.title)
    console.print(table)


@command()
@option("--path", "-p", default=".", help="Project directory.")
def ticket_board(path: str) -> None:
    """Kanban board view."""
    from algitex.tools.tickets import Tickets

    for col, tickets in Tickets(path).board().items():
        if tickets:
            console.print(f"\n[bold]{col.upper()}[/] ({len(tickets)})")
            for t in tickets:
                console.print(f"  [{t.priority}] {t.id}: {t.title}")
