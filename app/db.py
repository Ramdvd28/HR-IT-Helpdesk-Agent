import os

import psycopg


def connect(role):
    port = os.getenv("DB_PORT", "5432")
    if role == "policy_reader":
        port = os.getenv("POLICY_DB_PORT", port)
    password = {
        "postgres": "POSTGRES_PASSWORD",
        "desk_tools": "TOOL_PASSWORD",
        "policy_reader": "READER_PASSWORD",
    }[role]
    return psycopg.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(port),
        user=role,
        password=os.environ[password],
        dbname="helpdesk",
        connect_timeout=4,
        prepare_threshold=None,
        options="-c statement_timeout=5000",
    )
