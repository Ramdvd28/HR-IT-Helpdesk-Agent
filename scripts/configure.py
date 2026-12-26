"""Generate local credentials once, refusing to overwrite a user's .env."""

import secrets
from pathlib import Path

template = Path(".env.example").read_text()
for key in ["POSTGRES_PASSWORD", "READER_PASSWORD", "TOOL_PASSWORD"]:
    template = template.replace(key + "=", key + "=" + secrets.token_hex(24))
with Path(".env").open("x") as file:
    file.write(template)
