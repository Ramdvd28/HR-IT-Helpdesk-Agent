# Helpdesk Agent AI

A GoAified internship demo for a fictional employee. Ask a policy question, check your own leave or department, or confirm a support ticket. Policy answers quote one approved section. Employee answers come through the official Python MCP SDK.

## Run locally on Windows

Use Python 3.11 and PostgreSQL with the command-line tools. The launcher checks PATH and the standard Windows installation directory. Run from the repository root as a regular user.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/voice_model.py
.\.venv\Scripts\python.exe scripts/demo.py --test
.\.venv\Scripts\python.exe scripts/demo.py
```

Open [the helpdesk](http://127.0.0.1:8000). Stop with Ctrl+C. Each invocation creates a fresh temporary cluster on loopback port 55453 with random credentials. Tickets disappear on exit. No existing database or API key is needed. The launcher forces offline mode. On Linux use python3.11 and .venv/bin/python with PostgreSQL binaries on PATH.

## Live Windows demo without Docker

Use the Python environment above and Node.js 22. From the project root run these commands once. Skip the configuration helper if you already have a .env file.

```powershell
.\.venv\Scripts\python.exe scripts/configure.py
npm.cmd install --prefix . --no-save --no-package-lock --ignore-scripts --no-audit --no-fund @electric-sql/pglite@0.6.4 @electric-sql/pglite-pgvector@0.2.0 @electric-sql/pglite-socket@0.3.5
```

Set GEMINI_API_KEY in .env locally. Use CHAT_MODEL=gemini-3.1-flash-lite and EMBED_MODEL=gemini-embedding-2. Run `.\.venv\Scripts\python.exe scripts/demo.py --live` and open [the live demo](http://127.0.0.1:8001) after startup. This flag selects Gemini regardless of MODE. Each launch embeds seven fictional passages and may use paid quota. Stop with Ctrl+C.

The optional launcher keeps employee records and tickets in native PostgreSQL on loopback port 55454. Only fictional policy passages and vectors use an in-memory PGlite instance with pgvector on 55455. This local policy socket has no access controls. Use it only on a trusted single-user machine. Each demo has separate temporary tickets. Use Compose for the standard PostgreSQL deployment with role separation.

## Docker Compose and Gemini

Use Docker with Compose v2, Python for the configuration helper, and a free port 8000. The first command generates random local credentials and refuses to overwrite .env.

```sh
python scripts/configure.py
docker compose up --build -d
docker compose logs setup
docker compose ps
```

Wait for setup to load seven sections. Open the same URL. The database stays on the private Compose network. Stop with `docker compose down`. The named volume retains credentials and tickets. Keep the same .env with that volume.

For live retrieval, edit the ignored .env locally. Set `MODE=gemini` and fill GEMINI_API_KEY. Use a key with access to [Gemini Embedding 2](https://ai.google.dev/gemini-api/docs/embeddings) and [Gemini 3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite), or configure compatible model IDs. Requests may incur charges. Run `docker compose down` and `docker compose up --build -d` to re-ingest. Check the setup log and ask “How do I reset my password?” Expect the IT Guide citation. If setup fails, check key permissions, model availability and quotas. Restore offline mode and repeat the restart to operate without Gemini. The application does not silently substitute offline answers during outages.

Only fictional policy text and recognized policy questions go to Gemini. Browser speech services may transmit audio separately. Do not submit real employee data, passwords or secrets.

## Walk through the code

```mermaid
flowchart TD
  UI[Text or final voice transcript] --> API[FastAPI validation]
  API --> G[LangGraph scope and injection checks]
  G --> I{Full question matches an intent?}
  I -->|Policy| R[Section lookup or Gemini embedding and pgvector top 3]
  R --> V[Reviewed text match and optional Gemini support decision]
  I -->|Employee or draft| C[Allowlisted MCP client]
  F[Explicit confirmation with single-use token] --> C
  C --> S[FastMCP stdio subprocess]
  S --> D[(PostgreSQL with row security)]
  D --> T[Validated structured result]
  V --> A[Exact passage or fixed answer template]
  T --> A
  I -->|No| U[Unavailable]
  G -->|Blocked| B[Refusal]
  A --> O[Validate citations and redact PII]
  U --> O
  B --> O
  O --> X[Text and optional browser speech]
```

1. Start in [app/graph.py](app/graph.py). Each request builds fresh state. [app/safety.py](app/safety.py) normalizes input, rejects suspicious instructions and requires an entire supported question pattern to match before retrieval or a tool call. An unknown modifier such as “roll over” makes the request unavailable.
2. Follow [app/ingest.py](app/ingest.py) and [app/rag.py](app/rag.py). Each Markdown H2 becomes a chunk with document, section, text and embedding model metadata. Reviewed document hashes live in [approved.json](policies/approved.json). Review policy changes and the corresponding hashes together. Re-ingestion replaces the corpus atomically. Offline mode reads the requested section by name. Live mode stores 768-dimensional vectors and ranks by cosine distance. The requested section must occur in the top three and match the checked-in source. Gemini returns a structured support decision. The graph renders the exact passage and checks the citation again.
3. Trace “What is my leave balance?” from [client.py](app/client.py) through [contracts.py](app/contracts.py) into [server.py](app/server.py). Each operation starts a private standalone `python -m app.server` process, initializes an MCP session and calls one tool. The graph never queries employee tables. The stdio child receives tool credentials and database coordinates. Its SQL is fixed and parameterized. Tool output must match a strict schema.
4. Review [schema.sql](db/schema.sql) and [seed.sql](db/seed.sql). PostgreSQL roles separate ingestion, policy lookup and employee tools. Fixed E001 authorization is enforced in the MCP server and row policies. A second employee tests isolation. Never attach this demo to a production database.
5. Try “Open a VPN ticket”. The prepare tool stores a draft with a random five-minute token. The interface shows the exact category-specific description. Only the confirmation endpoint invokes create_ticket. It consumes the draft and inserts a ticket in one transaction. Replays fail. Cancel discards the UI control and leaves the draft to expire. No unrestricted descriptions, SQL, model-generated commands or shell tools.

## API and voice

| Route | Purpose |
| --- | --- |
| GET / and /docs | Chat interface and FastAPI documentation |
| GET /health | Process and retrieval mode, without dependency checks |
| POST /chat | JSON `{"text":"How do I connect to VPN?"}`, up to 320 characters |
| POST /confirm | JSON with the token returned by a draft, after explicit confirmation |
| POST /transcribe | Up to 10 seconds of mono 16 kHz signed 16-bit little-endian PCM, application/octet-stream. Returns editable text only |

Chat returns status, answer, citations and an optional draft token. Refusals and unavailable answers use HTTP 200. Invalid chat input returns 422. Dependency failures and unusable confirmations return 503 with a generic message. Verify ticket state with IT if a response was lost.

**Local mic** uses Whisper base.en on the local CPU. Run `python scripts/voice_model.py` once from the repository root before starting native or Compose mode. This optional download verifies SHA-256 hashes for the [pinned English model](https://huggingface.co/Systran/faster-whisper-base.en/tree/3d3d5dee26484f91867d81cb899cfcf72b96be6c). Compose mounts .models read-only. No model weights are committed. Without the model you can type or use **Browser mic** if Web Speech is available.

Use localhost or HTTPS, grant microphone access and enable **Read aloud**. Click **Local mic**, ask one short question, then pause for about a second or click **Finish**. The app submits the completed transcript automatically. Click **Cancel recording** to discard it. Speech detection can miss quiet speakers or stop during long pauses. The recording limit is 9.5 seconds. Short clips go to the local server for in-memory recognition. Browser mic may use the browser vendor’s speech service. Both submit through the same chat validation. A ticket still requires a click on **Confirm ticket**. **Stop speech** cancels playback.

## Verification

[Actual 15-question evaluation](EVALUATION.md) includes expected behavior, response, citation, verdict and reason. All 15 passed in offline mode using the FastAPI test client, real PostgreSQL and MCP. This is a small acceptance set for the supported wording.

| Check | Observed result |
| --- | --- |
| Native Python 3.11.9 and PostgreSQL 18.6, scripts/demo.py --test | 25 passed, 1 skipped because native pgvector was absent. 15/15 evaluation questions passed |
| Separate test_vector_path run | 1 passed on temporary PGlite with pgvector, using fixture embeddings and a stub support decision |
| Google SDK contract | Local HTTP fixture exercised batched embedding serialization and structured inference parsing |
| Live Gemini smoke checks | Gemini Embedding 2 indexed seven sections. Gemini 3.1 Flash-Lite and pgvector returned cited answers for password resets, annual leave and VPN. VPN returned HTTP 503 twice before a successful retry. Availability and quota can vary |
| Chrome on localhost | Mobile-width citation rendered. Confirming a device ticket created ticket #1 in a disposable database |
| Voice with Whisper | Headless Chrome with synthetic microphone audio transcribed “How do I request annual leave?” exactly, posted once to /chat, displayed HR Handbook / Annual leave and emitted the speech synthesis end event. The synthetic injection was refused. A synthetic device ticket request stopped at confirmation. Human microphone accuracy on this updated recognizer is unverified |
| [GitHub Actions on Ubuntu](https://github.com/Ramdvd28/HR-IT-Helpdesk-Agent/actions/runs/51942107867) | Docker build, Compose startup and HTTP health check passed. All 26 pytest tests passed with PostgreSQL 16 and pgvector, including the fixture-based vector test. Offline acceptance passed 15/15 |
| Packaging | pip check passed. Linux x86-64 wheels downloaded for the pins. The public repository was cloned and checked against the local commit |

See the [five live API results](LIVE_CHECK.md). To regenerate them run `python scripts/live_check.py` against the running port 8001 demo. The first run passed 3/5 because a nine-second provider timeout was rejected. After setting a 15-second per-request timeout the rerun passed 5/5. Policy retrieval has a 25-second response deadline and a maximum of two SDK attempts per request for transient server failures. No fallback to fabricated or uncited answers occurs.

Run `python -m pytest -q -rs` without a database for unit tests and `node --test tests/voice.test.cjs` for speech callback tests. For integration use the native command above or these commands on a disposable **offline** Compose instance. The integration suite writes a ticket and temporarily replaces policy rows for the vector fixture.

```sh
docker compose run --rm --no-deps -e INTEGRATION=1 setup python -m pytest -q -rs
docker compose exec -T api python -m tests.evaluate
docker compose cp api:/desk/EVALUATION.md EVALUATION.md
```

The [workflow](.github/workflows/tests.yml) builds Compose with temporary credentials, checks HTTP health and runs the suite and evaluation. No cloud key is required.

## Limits and next steps

- This is a single-principal local demo. Everyone with access is E001. Add authenticated sessions, per-user database policy context, rate limits and audit trails before deployment.
- The request grammar prioritizes precision. Paraphrases, multipart requests and other languages may be rejected. Extend it using labeled false negatives. The injection patterns alone cannot identify every attack. The main protections are constrained routing, approved evidence and fixed capabilities.
- Redaction covers employee-style IDs, email and phone-like strings. It cannot identify arbitrary personal details. Reviewed source control and strict output types are essential. Compromise of both policy files and the approval manifest defeats document validation.
- A new MCP process per operation costs startup time. A supervised connection pool would need explicit identity isolation. The API launches the server and therefore holds its tool credential.
- The model judges evidence only. It cannot write policy prose or invoke tools. Validate real retrieval recall, refusal rates, cost and latency on unseen questions before expanding scope.

## AI assistance

OpenAI Codex assisted with architecture, implementation, synthetic policies, tests, debugging and documentation. This project should be reviewed and explained by the applicant. See the [walkthrough checklist](WALKTHROUGH.md).
