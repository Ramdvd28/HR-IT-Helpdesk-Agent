"""Disposable offline PostgreSQL demo or test run. Run at the repo root."""

import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*args):
    subprocess.run(args, check=True)


def main():
    if not shutil.which("pg_ctl") and sys.platform == "win32":
        folders = sorted(
            Path("C:/Program Files/PostgreSQL").glob("*/bin"), reverse=True
        )
        if folders:
            os.environ["PATH"] = str(folders[0]) + os.pathsep + os.environ["PATH"]
    if not shutil.which("initdb") or not Path("app/api.py").exists():
        sys.exit("Run at the project root with PostgreSQL binaries on PATH.")
    os.environ.update(
        MODE="offline", DB_HOST="127.0.0.1", DB_PORT="55453", INTEGRATION="1"
    )
    for key in ("POSTGRES_PASSWORD", "TOOL_PASSWORD", "READER_PASSWORD"):
        os.environ[key] = secrets.token_hex(24)
    with tempfile.TemporaryDirectory(prefix="desk-") as tmp:
        root = Path(tmp)
        db = root / "cluster"
        secret = root / "password"
        secret.write_text(os.environ["POSTGRES_PASSWORD"] + "\n", encoding="ascii")
        run(
            "initdb",
            "-D",
            db,
            "-U",
            "postgres",
            "--locale=C",
            "-E",
            "UTF8",
            "-A",
            "scram-sha-256",
            f"--pwfile={secret}",
            "--no-sync",
        )
        secret.unlink()
        run(
            "pg_ctl",
            "-D",
            db,
            "-l",
            root / "db.log",
            "-o",
            "-p 55453 -h 127.0.0.1",
            "start",
        )
        try:
            subprocess.run(
                [
                    "createdb",
                    "-h",
                    "127.0.0.1",
                    "-p",
                    "55453",
                    "-U",
                    "postgres",
                    "helpdesk",
                ],
                check=True,
                env=dict(os.environ, PGPASSWORD=os.environ["POSTGRES_PASSWORD"]),
            )
            run(sys.executable, "-m", "app.seed")
            run(sys.executable, "-m", "app.ingest")
            if "--test" in sys.argv:
                run(sys.executable, "-m", "pytest", "-q", "-rs")
                run(sys.executable, "-m", "tests.evaluate")
            else:
                del os.environ["POSTGRES_PASSWORD"]
                run(
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.api:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                )
        except KeyboardInterrupt:
            pass
        finally:
            run("pg_ctl", "-D", db, "-m", "fast", "stop")


if __name__ == "__main__":
    main()
