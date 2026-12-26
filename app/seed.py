import os
from pathlib import Path

from psycopg import sql

from .db import connect


def seed():
    with connect("postgres") as db:
        for role, key in [
            ("desk_tools", "TOOL_PASSWORD"),
            ("policy_reader", "READER_PASSWORD"),
        ]:
            if not db.execute(
                "SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)
            ).fetchone():
                db.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(role), sql.Literal(os.environ[key])
                    )
                )
        for script in ("schema", "seed"):
            db.execute(Path(f"db/{script}.sql").read_text())


if __name__ == "__main__":
    seed()
