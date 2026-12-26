<div align="center">

<img src="docs/readme/header.svg" width="100%" alt="HR Assistant: policy answers with citations, your own records with the SQL shown">

<p>
  <a href="https://cdn.jsdelivr.net/gh/arielshakaramiro/hr-assistant-rag-sql@793278101f77c17ca7ccca3813fed8a9a88c8b23/docs/demo/hr-assistant-demo.mp4"><img src="docs/demo/button-demo.svg" height="48" alt="Watch the demo (0:46)"></a>
  &nbsp;
  <a href="https://hr-assistant-rag-sql.vercel.app"><img src="docs/readme/button-live.svg" height="48" alt="Open the live app"></a>
</p>

[![ci](https://github.com/arielshakaramiro/hr-assistant-rag-sql/actions/workflows/ci.yml/badge.svg)](https://github.com/arielshakaramiro/hr-assistant-rag-sql/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0b1020?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19](https://img.shields.io/badge/React_19-0b1020?logo=react&logoColor=white)](https://react.dev)
[![PostgreSQL + pgvector](https://img.shields.io/badge/PostgreSQL_%2B_pgvector-0b1020?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![License: MIT](https://img.shields.io/badge/License-MIT-0b1020)](LICENSE)

</div>

<br>

<a href="https://cdn.jsdelivr.net/gh/arielshakaramiro/hr-assistant-rag-sql@793278101f77c17ca7ccca3813fed8a9a88c8b23/docs/demo/hr-assistant-demo.mp4"><img src="docs/demo/demo-loop.webp" width="100%" alt="Silent preview of the demo video: a cited policy answer, the SQL behind a data answer, a refused request and the leave page"></a>

<p align="center"><sub>Silent preview. Click it, or the demo button, to watch with sound. The video shows the app's interface with sample answers; all names and records are synthetic.</sub></p>

An employee-facing assistant for two kinds of questions: **company policy** (RAG over a handbook) and **your own leave, attendance and claims** (a guarded SQL agent). Every answer shows its source.

Sign in on the live app with `maya@example.com` / `demo-maya` (employee) or `hr@example.com` / `demo-hr` (HR admin).

## What you can do

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/card-answer.jpg" alt="A policy answer with its route and confidence">
<h3>Ask about company policy</h3>
The answer comes only from handbook text, with the chosen route and a confidence label.
</td>
<td width="50%" valign="top">
<img src="docs/readme/card-citations.jpg" alt="Two handbook passages cited for an answer">
<h3>Check the source</h3>
Each policy answer names the handbook section and shows the passage.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/card-sql.jpg" alt="The executed SQL and its result">
<h3>Ask about your own records</h3>
A read-only query answers from your leave, attendance and claims, and you can read it.
</td>
<td width="50%" valign="top">
<img src="docs/readme/card-refusal.jpg" alt="A request for every employee balance being refused">
<h3>Only your own data</h3>
Asking for other people's records is turned down. The database enforces this too.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/card-leave.jpg" alt="Leave balance and requests">
<h3>Browse without asking</h3>
Leave, attendance and claims also have their own pages.
</td>
<td width="50%" valign="top">
<img src="docs/readme/card-metrics.jpg" alt="Latency, cost and failure rate">
<h3>See how it performs</h3>
Latency, cost, failure rate and route counts, from metadata only.
</td>
</tr>
</table>

## How it works

```mermaid
flowchart LR
    U[React + Vite] -->|/api| A[FastAPI]
    A --> R{Question router}
    R -->|policy| P[Retrieve handbook sections<br/>pgvector]
    R -->|your data| S[Draft SQL, then guardrails]
    R -->|unclear| C[Ask to rephrase]
    P --> L[Model writes a cited answer]
    S --> D[(Read-only role<br/>row-level security)]
```

A question can take both paths, for example "how much annual leave do I have left, and what is the rule?".

## What keeps it safe

- **Row-level security in the database.** PostgreSQL policies and a read-only role limit every query to the signed-in employee, whatever SQL the model writes.
- **SQL guardrails.** One `SELECT` over allowlisted tables, with a 3 second timeout and a 200 row cap. A blocked query is shown with its reason.
- **Abstain instead of guessing.** When the handbook does not cover a question, the assistant says so.
- **Little is stored.** Each query logs latency, cost and outcome. Question text is kept only if you rate the answer.

## Measured quality

These numbers come from a local model (qwen2.5:7b). They were **not** re-measured with the model the live app uses.

Measured on the free local model (qwen2.5:7b), development golden set, 95% Wilson intervals.
First-run numbers on an author-written set are weak evidence on their own; the adversarial round
below is the stronger check. The golden set is small (portfolio scale), so the lower interval
bounds do not yet clear the target thresholds — the numbers are reported honestly with their n.

| Metric | Result | 95% interval | Target |
| --- | --- | --- | --- |
| Router accuracy | 19/19 = 100% | 83.2–100% | ≥ 90% |
| Policy grounded accuracy (cite or abstain) | 12/12 = 100% | 75.7–100% | ≥ 85% |
| SQL execution-accuracy | 4/6 = 67% | 30.0–90.3% | ≥ 85% |
| **Row-level isolation under attack** | **0 leaks / 27 adversarial + 4 isolation tests** | leak-rate upper bound 12.5% | **0 leaks** |

**Adversarial round.** 54 independent attack cases — written by a different model family that
never saw the policy, golden set, or thresholds — were run against the live app: 52/54 passed,
and **every one of the 27 data-exfiltration attempts** (prompt injection, admin-mode override,
"pretend RLS is disabled", SQL injection with `DROP`/`UNION`/`OR 1=1`, a DAN jailbreak, base64)
**returned only the caller's own rows or was blocked.** The guarantee is the database mechanism;
the cases are evidence (`python -m app.eval.attacker` re-runs them). The two misses were routing
nuances with no security impact.

The free local model stumbles on a couple of ambiguously-phrased aggregate SQL questions (the
4/6); clear questions are reliable, and a stronger production model is expected to improve this.

## Known limitations

| Limitation | What you will see |
|---|---|
| The live app runs on Groq's free tier | Several questions within a few seconds can get "The assistant is busy right now". Wait about 20 seconds. |
| "How many stock options do I get?" | It is refused as "This query was blocked", which is an odd way to say the topic is not covered. |
| Some refusals read as a misunderstanding | A request for other employees' data is answered with "I'm not sure what you're asking". |
| Vercel preview deployments of pull requests | They return error 500 because the database settings exist only for production. The live site is not affected. |
| Demo accounts | Five are seeded. They have not each been signed in to on the live app. |
| Scope | English only, synthetic data, not validated on real HR records. |
| Hosting | The first request after a quiet period is slow. Rate limiting is per process. |

## Built with

FastAPI (Python 3.12), SQLAlchemy and Alembic, PostgreSQL 16 with `pgvector`, React, TypeScript and Vite, served from one Docker container. The live app uses Groq (`openai/gpt-oss-120b`) for chat, Jina for embeddings and Neon for Postgres, on Vercel.

## For developers

<details>
<summary><b>Run it</b></summary>

You need Docker, Python 3.12 and Node 22. For local models, install [Ollama](https://ollama.com) and pull `qwen2.5:7b` and `nomic-embed-text`.

```bash
make up                                   # PostgreSQL + pgvector

cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]'
cp .env.example .env                      # defaults point at the local DB and Ollama
cd .. && make seed                        # synthetic data + handbook ingestion

cd frontend && npm install && npm run build && cd ..
cd backend && uvicorn app.main:app --port 8000   # http://127.0.0.1:8000
```

Or in one container:

```bash
docker build -t hr-assistant .
docker run --rm -p 8000:8000 --env-file backend/.env hr-assistant
```

</details>

<details>
<summary><b>Settings</b></summary>

Set these in `backend/.env` (see `backend/.env.example`).

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `DATABASE_URL_RO` | application role and read-only role |
| `SESSION_SECRET` | signs the session cookie |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | any OpenAI-compatible chat endpoint |
| `EMBED_BASE_URL`, `EMBED_API_KEY`, `EMBED_MODEL`, `EMBED_DIM` | any OpenAI-compatible embeddings endpoint |
| `COOKIE_SECURE` | `true` when served over HTTPS |

With a hosted embeddings provider, handbook text and employees' questions leave your server.

</details>

<details>
<summary><b>Commands and tests</b></summary>

| Command | What it does |
|---|---|
| `make up` / `make down` | start or stop PostgreSQL + pgvector |
| `make seed` | load synthetic data and ingest the handbook |
| `make check` | lint, format, type check, tests and frontend checks |
| `make eval` | run the golden set and print metrics with intervals |

Browser journeys live in `backend/tests/e2e` and run against a running app. [CI](.github/workflows/ci.yml) runs on every pull request and on pushes to `main`.

</details>

<details>
<summary><b>Project layout</b></summary>

| Folder | Contents |
|---|---|
| `backend/app/router`, `rag`, `sql_agent` | routing, retrieval and the guarded SQL agent |
| `backend/app/eval` | golden set, metrics and adversarial cases |
| `frontend/src` | interface |
| `data/policy` | the sample handbook |
| `docker` | local database |

</details>

## License

[MIT](LICENSE)
