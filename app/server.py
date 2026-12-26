"""Private stdio server. Each process serves the single demo principal."""

import secrets

from mcp.server.fastmcp import FastMCP

from .contracts import (
    DESCRIPTIONS,
    Balance,
    Confirmation,
    Department,
    Receipt,
    SelfLookup,
    Ticket,
)
from .db import connect

mcp = FastMCP("Employee services")


@mcp.tool()
def get_leave_balance(employee_id: str) -> Balance:
    who = SelfLookup(employee_id=employee_id)
    with connect("desk_tools") as db:
        days = db.execute(
            "SELECT days FROM balances WHERE employee_id=%s", (who.employee_id,)
        ).fetchone()[0]
        return Balance(days=days)


@mcp.tool()
def get_employee_department(employee_id: str) -> Department:
    who = SelfLookup(employee_id=employee_id)
    with connect("desk_tools") as db:
        department = db.execute(
            "SELECT department FROM employees WHERE id=%s", (who.employee_id,)
        ).fetchone()[0]
        return Department(department=department)


@mcp.tool()
def prepare_ticket(category: str) -> Confirmation:
    draft = Ticket(category=category)
    token = secrets.token_hex(16)
    with connect("desk_tools") as db:
        db.execute("DELETE FROM drafts WHERE expires<=now()")
        db.execute(
            "INSERT INTO drafts(token,employee_id,category) VALUES (%s,%s,%s)",
            (token, "E001", draft.category),
        )
    return Confirmation(token=token)


@mcp.tool()
def create_ticket(token: str) -> Receipt:
    request = Confirmation(token=token)
    with connect("desk_tools") as db:
        row = db.execute(
            "DELETE FROM drafts WHERE token=%s AND employee_id=%s AND expires>now() RETURNING category",
            (request.token, "E001"),
        ).fetchone()
        if not row:
            raise ValueError("Invalid confirmation")
        category = Ticket(category=row[0]).category
        number = db.execute(
            "INSERT INTO tickets(employee_id,category,description) VALUES (%s,%s,%s) RETURNING id",
            ("E001", category, DESCRIPTIONS[category]),
        ).fetchone()[0]
        return Receipt(ticket=number)


if __name__ == "__main__":
    mcp.run(transport="stdio")
