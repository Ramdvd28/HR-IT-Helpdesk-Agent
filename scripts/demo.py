"""Disposable PostgreSQL demo, optional live policy search, or test run."""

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
    live = "--live" in sys.argv
    port = "55454" if live else "55453"
    if live:
        from dotenv import dotenv_values

        config = dotenv_values(".env")
        if "--test" in sys.argv or not config.get("GEMINI_API_KEY"):
            sys.exit("Use --live separately with GEMINI_API_KEY in .env.")
    if not shutil.which("pg_ctl") and sys.platform == "win32":
        folders = sorted(
            Path("C:/Program Files/PostgreSQL").glob("*/bin"), reverse=True
        )
        if folders:
            os.environ["PATH"] = str(folders[0]) + os.pathsep + os.environ["PATH"]
    if not shutil.which("initdb") or not Path("app/api.py").exists():
        sys.exit("Run at the project root with PostgreSQL binaries on PATH.")
    os.environ.update(
        MODE="offline", DB_HOST="127.0.0.1", DB_PORT=port, INTEGRATION="1"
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
            f"-p {port} -h 127.0.0.1",
            "start",
        )
        store = None
        try:
            subprocess.run(
                [
                    "createdb",
                    "-h",
                    "127.0.0.1",
                    "-p",
                    port,
                    "-U",
                    "postgres",
                    "helpdesk",
                ],
                check=True,
                env=dict(os.environ, PGPASSWORD=os.environ["POSTGRES_PASSWORD"]),
            )
            run(sys.executable, "-m", "app.seed")
            if live:
                store = subprocess.Popen(
                    ["node", "scripts/policy.mjs"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                    env={
                        k: v
                        for k, v in os.environ.items()
                        if k.upper()
                        in {"PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME", "USERPROFILE"}
                    },
                )
                if store.stdout.readline().strip() != "ready":
                    sys.exit(
                        "Local vector database failed to start. Check the Node dependencies and port 55455."
                    )
                os.environ.update(
                    MODE="gemini",
                    POLICY_DB_PORT="55455",
                    GEMINI_API_KEY=config["GEMINI_API_KEY"].strip(),
                    CHAT_MODEL=config.get("CHAT_MODEL") or "gemini-3.1-flash-lite",
                    EMBED_MODEL=config.get("EMBED_MODEL") or "gemini-embedding-2",
                )
                subprocess.run(
                    [sys.executable, "-m", "app.ingest"],
                    check=True,
                    env=dict(
                        os.environ,
                        DB_PORT="55455",
                        PGSSLMODE="disable",
                        POSTGRES_PASSWORD="local",
                    ),
                )
                os.environ.update(PGSSLMODE="disable", READER_PASSWORD="local")
            else:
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
                    "8001" if live else "8000",
                )
        except KeyboardInterrupt:
            pass
        finally:
            if store is not None and store.poll() is None:
                store.terminate()
                store.wait()
            run("pg_ctl", "-D", db, "-m", "fast", "stop")


if __name__ == "__main__":
    main()
