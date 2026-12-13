# ServiceDesk AI

**A locally hosted, agentic AI service desk platform combining conversational IT support, retrieval-augmented generation (RAG), policy-aware assistance, ticket automation and read-only infrastructure diagnostics.**

ServiceDesk AI is a personal portfolio project designed to demonstrate how generative AI and automation can solve practical enterprise IT support problems. Inspired by my experience providing IT support at the Department of National Defence and developing infrastructure automation during my Algonquin College capstone, the project focuses on reducing repetitive support work while keeping organizational policies, security and human oversight in mind.

> **Project status:** Active development. This is a functional single-user lab prototype, not a production-ready enterprise service. Northstar Enterprises, its policies and all sample support scenarios are fictional. No internal government documentation or employee records are used.

## Features

| Feature | Description |
| --- | --- |
| Conversational IT assistant | Provides general IT guidance, responds to greetings and supports multi-step troubleshooting. |
| Retrieval-Augmented Generation (RAG) | Retrieves relevant internal documentation using vector embeddings and cosine similarity. |
| Source attribution | Displays retrieved knowledge base articles and similarity scores alongside AI responses. |
| Policy-aware routing | Routes recognized software installation requests to mandatory organizational guidance rather than unrestricted consumer IT advice; broader coverage and regression testing remain in progress. |
| Conversation memory | Stores conversation turns in PostgreSQL and uses recent context to support follow-up questions. |
| AI-assisted ticket management | Generates structured ticket drafts, classifies incidents and suggests the appropriate support team. |
| Human confirmation | Allows users to review, edit or cancel ticket drafts before saving them. |
| Security guardrails | Uses application-level pattern checks and prompt rules to discourage credential sharing and unauthorized security bypasses. |
| Native LLM tool calling | Qwen3 selects an allowlisted diagnostic function, the backend validates its arguments, and the model interprets actual results. |
| Infrastructure diagnostics | Read-only HTTP and database connectivity checks for FastAPI, Apache, Ollama and PostgreSQL. |
| Deterministic orchestration | Executes all four checks concurrently for recognized full-health-check requests, independently of LLM tool selection. |
| Protected diagnostics API | Requires a server-configured API key; fails closed when the key is missing. No browser-side secret is required for the current command-line workflow. |
| GPU-accelerated inference | Runs Qwen3 8B locally with Ollama on an NVIDIA GPU passed through to an Ubuntu VM. |

### Example workflow

1. An employee describes an IT issue in the web interface.
2. The backend checks the request against security guardrails and loads recent conversation context.
3. Relevant knowledge base articles are retrieved when appropriate.
4. The local LLM generates troubleshooting guidance based on the request, context and available documentation.
5. If further assistance is required, the employee can request an AI-generated support ticket.
6. The employee reviews and confirms the draft before it is stored in PostgreSQL.

For example, a suspected phishing incident can be classified as **Security**, assigned priority **P2**, and routed to **Security Operations** using predefined business rules. The LLM proposes the category; the backend determines routing and priority.

### Diagnostic agent workflow

1. An operator submits a diagnostic request through the protected API (or the local development CLI).
2. The API verifies the diagnostic key and applies input guardrails.
3. For individual checks, Qwen3 can select the `check_service` tool. For recognized full-health-check requests, Python runs all four predefined checks concurrently.
4. The backend validates tool names and arguments and restricts execution to approved service targets.
5. The response returns actual structured diagnostic results alongside a summary. The full-health-check summary is generated deterministically.

The agent does not have arbitrary shell access, arbitrary network targets, service restart capabilities or infrastructure write permissions. The diagnostics interface is currently CLI/API only; a browser-based administrator dashboard is planned.

## Architecture

```mermaid
flowchart TD
    U[Employee or technician] --> CF[Cloudflare Tunnel and Access]
    CF --> AP[Apache reverse proxy]
    AP --> UI[React and TypeScript frontend]
    AP -->|REST API| API[FastAPI backend]
    UI -->|API requests| AP
    OP[Authorized diagnostic operator] -->|API key| DAPI[Protected diagnostics endpoint]
    API --> G[Security guardrails and request routing]
    G --> DB[(PostgreSQL and pgvector)]
    G --> O[Ollama]
    O --> LLM[Qwen3 8B]
    O --> E[Nomic Embed Text v1.5]
    LLM --> GPU[NVIDIA RTX 3060]
    E --> GPU
    API --> T[Ticket management and human confirmation]
    T --> DB
    API --> DAPI
    DAPI --> A[Diagnostic orchestrator]
    A -->|Individual tool selection| O
    A -->|Full health check| V[Allowlisted read-only tools]
    O -->|Validated diagnostic tool request| V
    V --> H[FastAPI / Apache / Ollama / PostgreSQL checks]
```

The application can also be accessed locally during development using Vite's API proxy and an SSH tunnel. Apache and Cloudflare are the lab deployment approach; application-level authentication and authorization are still planned.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, React Markdown, Lucide React |
| Backend | Python, FastAPI, Uvicorn, HTTPX, Pydantic |
| Generative AI | Ollama, Qwen3 8B, structured JSON outputs, native function calling |
| Embeddings and retrieval | Nomic Embed Text v1.5, pgvector, cosine similarity |
| Database | PostgreSQL 16, Psycopg |
| Infrastructure | Proxmox VE, Ubuntu Server 24.04 LTS, VFIO GPU passthrough |
| Deployment | systemd, Apache2, Cloudflare Tunnel and Access |
| Development | Git, GitHub, ESLint, TypeScript compilation, retrieval evaluation scripts |

### Lab hardware

- AMD Ryzen 7 3700X
- NVIDIA GeForce RTX 3060 (12 GB VRAM)
- Ubuntu virtual machine hosted on Proxmox VE

The Qwen3 8B model was verified running with 100% GPU allocation in Ollama. A GPU is recommended for performance but is not required to run the application with a suitable local model.

## AI evaluation

An initial retrieval calibration dataset contains 15 scenarios: 12 IT support questions and three out-of-scope questions. The evaluation compares the highest-ranked article (or no match) against the expected result.

| Cosine similarity threshold | Correct outcomes | Accuracy |
| --- | ---: | ---: |
| 0.50 | 14/15 | 93.3% |
| 0.55 | 14/15 | 93.3% |
| 0.60 | 14/15 | 93.3% |
| **0.65 (selected baseline)** | **14/15** | **93.3%** |
| 0.70 | 9/15 | 60.0% |

The 0.65 threshold was chosen as the highest tested threshold that maintained the best observed result. This is a small calibration dataset, not an independent benchmark or a measure of overall answer accuracy. Further evaluation is needed as the knowledge base and routing logic evolve.

Other development checks include frontend linting and production builds, API smoke tests, conversation persistence, ticket classification and security guardrail tests.

### Agent validation

| Test | Observed result |
| --- | --- |
| FastAPI connectivity | HTTP 200 |
| Apache connectivity | HTTP 200 |
| Ollama connectivity | HTTP 200 |
| PostgreSQL connectivity | Successful database query |
| Unapproved diagnostic service | Rejected by the tool allowlist |
| Natural-language PostgreSQL check | Qwen3 selected and executed `check_service` with the correct argument |
| Diagnostics API without a key | HTTP 403 after configuration |
| Diagnostics API with a valid key | Accepted; initial multi-service attempt returned only two results |
| Full-health-check orchestration | 4/4 healthy results in the corrected CLI test |

The initial multi-service test exposed an incomplete LLM execution sequence. Deterministic orchestration was added to avoid relying on the model to complete every required check. The corrected full-check API regression test is pending confirmation. These checks establish basic connectivity, not comprehensive service health or production reliability. The 93.3% retrieval result above is unrelated to agent accuracy.

## Repository structure

```text
servicedesk-ai/
├── backend/
│   ├── main.py                # FastAPI application and chat orchestration
│   ├── rag.py                 # Embedding generation and initial vector index
│   ├── pg_rag.py              # PostgreSQL vector retrieval
│   ├── migrate_vectors.py     # Import embeddings into PostgreSQL
│   ├── memory.py              # Conversation persistence
│   ├── guardrails.py          # Application-level input checks
│   ├── tickets.py             # Ticket generation and management API
│   ├── policy.py              # Mandatory software policy routing
│   ├── diagnostics.py         # Allowlisted read-only service checks
│   ├── agent.py               # Native tool calling and deterministic orchestration
│   ├── agent_api.py           # Protected diagnostic API
│   ├── evaluate_rag.py        # Retrieval calibration tests
│   ├── test_rag.py            # Interactive retrieval test
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── TicketPanel.tsx
│   │   └── index.css
│   ├── package.json
│   └── vite.config.ts
├── knowledge-base/            # Fictional enterprise IT documentation
├── deployment/               # Database schema and deployment scripts
├── .gitignore
└── README.md
```

The layout reflects the project's development files, including recently added agent modules; the latest local changes may not yet be pushed to GitHub.

## Getting started

The following is a development setup for Ubuntu 24.04 using a local PostgreSQL database and Ollama instance. It assumes Python 3, Git, Node.js 24, npm, PostgreSQL 16 with pgvector, and Ollama are installed. Use an isolated lab environment and fictional data.

### 1. Clone the repository and download the models

```bash
git clone https://github.com/Powzyy/servicedesk-ai.git
cd servicedesk-ai
ollama pull qwen3:8b
ollama pull nomic-embed-text:v1.5
```

### 2. Prepare PostgreSQL

Create a local database role matching your Linux username and a database owned by that role (skip creation if they already exist):

```bash
sudo -u postgres createuser "$USER"
sudo -u postgres createdb -O "$USER" servicedesk_ai
sudo -u postgres psql -d servicedesk_ai \
  -c 'CREATE EXTENSION IF NOT EXISTS vector;'
```

On a fresh database, restore the schema-only export, if included in the repository:

```bash
psql -v ON_ERROR_STOP=1 -d servicedesk_ai -f deployment/schema.sql
```

The backend uses local peer authentication by default. Do not expose PostgreSQL to the internet. Existing databases should not have their schema blindly restored over them.

### 3. Set up the backend and knowledge base

From the repository root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python rag.py
python migrate_vectors.py
uvicorn main:app --host 127.0.0.1 --port 8000
```

Keep Ollama running locally on port 11434. The ingestion commands generate the vector index from the fictional Markdown knowledge base and migrate it into PostgreSQL.

FastAPI's interactive documentation is available at `http://127.0.0.1:8000/docs`.

### 4. Start the frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

If there is no npm lockfile, use `npm install` instead of `npm ci`.

Open `http://localhost:5173` on the development machine. For remote development, use SSH port forwarding rather than exposing the unauthenticated development servers.

### 5. Run development checks

```bash
# Backend — from backend/ with the virtual environment active
python -m py_compile main.py rag.py pg_rag.py memory.py guardrails.py tickets.py
python -m py_compile agent.py agent_api.py diagnostics.py
python evaluate_rag.py
curl --max-time 5 http://127.0.0.1:8000/health
```

```bash
# Frontend — from frontend/
npm run lint
npm run build
```

The deployment setup uses Apache to serve the compiled frontend and proxy `/api/` requests to FastAPI. FastAPI runs as a non-root systemd service. Cloudflare Access is intended to restrict external access during the lab phase; do not publish the unauthenticated application directly.

### 6. Try the diagnostic agent (optional)

With the backend virtual environment active and the lab services running:

```bash
python agent.py
```

Enter `Can you check if PostgreSQL is working?` to exercise native LLM tool calling, or `Check the health of all four services` to exercise deterministic orchestration. The configured checks expect local FastAPI on port 8000, Apache on port 8080, Ollama on port 11434 and the local PostgreSQL database. A service that is not running may report unhealthy or unreachable.

The diagnostic API is disabled unless `DIAGNOSTICS_API_KEY` is configured in the backend process environment. For systemd deployments, provision a strong random key in a restricted environment file outside the repository, then configure the service to load it. Supply the key through the `X-Diagnostics-Key` request header only from an authorized client over a trusted connection. Never embed it in frontend code or commit it to Git. Keep the diagnostic endpoint private during development; do not expose it to untrusted users before administrator authorization is implemented.

## Core API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Basic application health check |
| POST | `/api/chat` | Conversational AI and knowledge retrieval |
| POST | `/api/tickets/draft` | Generate a structured support ticket draft |
| POST | `/api/tickets` | Confirm and save a ticket |
| GET | `/api/tickets` | List recent support tickets |
| POST | `/api/diagnostics` | Run approved read-only diagnostics (API key required) |

## Responsible AI and security

The project separates AI-generated suggestions from deterministic business rules. It uses structured output validation, knowledge grounding, restricted application behavior and a human confirmation step for ticket creation. Organizational policy should take precedence over general model knowledge, including software installation on managed devices.

Diagnostic tools use a fixed service allowlist, argument validation, bounded execution and request timeouts. A server-side API key protects the diagnostic endpoint. Full health checks use deterministic execution; individual checks use model-selected tools. Tool results are returned separately from generated text so callers can inspect actual observations. The shared API key is a temporary access control, not individual authentication or role-based authorization.

Current safeguards are preliminary. Pattern-based checks can miss sensitive inputs, retrieved sources do not prove every generated claim, and the application does not yet enforce per-user ownership of tickets or conversations. Cloudflare Access is not a substitute for application-level authorization. This project must not be used with real employee data or connected to privileged enterprise systems in its current state.

Secrets, private keys, database records and deployment credentials should never be committed to this repository.

## Development roadmap

- [x] GPU passthrough and local LLM deployment
- [x] Python REST API and React web interface
- [x] RAG, source attribution and initial retrieval evaluation
- [x] PostgreSQL and pgvector integration
- [x] Persistent backend conversation memory
- [x] Conversational AI with optional knowledge retrieval
- [x] AI ticket classification and draft review interface
- [x] Application-level security guardrails
- [ ] Expand and validate mandatory organizational policy routing
- [ ] Streaming responses and improved follow-up query rewriting
- [ ] Conversation history and ticket lifecycle management
- [x] Native LLM tool calling and allowlisted read-only diagnostic functions
- [x] API-key-protected diagnostic endpoint
- [x] Deterministic multi-service orchestration (CLI verified)
- [ ] Confirm full-health-check API regression and expand diagnostic tests
- [ ] Administrator diagnostics dashboard and conversational agent integration
- [ ] Human-approved remediation workflows (not yet implemented)
- [ ] Microsoft Foundry / Azure OpenAI and Power Automate integration
- [ ] Application authentication, role-based authorization and audit logging
- [ ] Expanded automated tests, CI/CD and deployment documentation

## Business value

ServiceDesk AI is designed to reduce repetitive support requests, improve consistency with organizational procedures, reduce the manual effort required to prepare and route support tickets, and accelerate basic infrastructure triage through validated diagnostic tools. Future pilot testing will measure ticket preparation time, classification quality, answer groundedness and user satisfaction. These are intended outcomes, not measured business savings.

## Author

**Kyle Vachon** — [GitHub](https://github.com/Powzyy)

Personal project focused on AI application development, enterprise IT support, infrastructure automation and responsible AI.
