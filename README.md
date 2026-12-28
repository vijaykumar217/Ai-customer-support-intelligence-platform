# AI Customer Support Intelligence Platform

An AI-powered customer support platform combining knowledge-grounded responses, intelligent ticket investigation, and human-supervised resolution workflows.

## Overview

This project implements a customer support operations platform using a custom AI agent, Retrieval-Augmented Generation (RAG), semantic search, and controlled ticket-resolution workflows.

The AI agent can retrieve relevant knowledge, investigate ticket information, and propose ticket updates. Proposed updates require human approval before execution.


## 🏗️ System Architecture

```mermaid
flowchart TB
    U[Customer / Support Administrator]

    subgraph Frontend
        UI[Streamlit Frontend]
        CHAT[Customer Support Chat]
        OPS[Operations Dashboard]
        APPROVAL[Approval Dashboard]
        UI --> CHAT
        UI --> OPS
        UI --> APPROVAL
    end

    subgraph Backend
        API[FastAPI REST API]
        AUTH[Authentication & RBAC]
        AGENT[Customer Support Agent]
        TC[Tool Calling Service]
        RW[Resolution Workflow]
    end

    subgraph AI Services
        LLM[Groq LLM API]
        RAG[Retrieval Service]
        EMB[Sentence Transformers]
        QD[(Qdrant Vector Database)]
    end

    subgraph Database
        DB[(PostgreSQL)]
        TICKETS[Tickets & Conversations]
        ACTIONS[Resolution Actions]
        REQUESTS[Approval Requests]
        DB --- TICKETS
        DB --- ACTIONS
        DB --- REQUESTS
    end

    U --> UI
    UI --> API
    API --> AUTH
    AUTH --> AGENT
    AGENT --> TC
    TC <--> LLM
    TC --> RAG
    RAG --> EMB
    EMB --> QD
    TC --> RW
    RW --> ACTIONS
    RW --> REQUESTS
    API <--> DB
    RW <--> DB
```


## Features

- **AI Customer Support Agent:** Processes customer questions and coordinates support tools.
- **Retrieval-Augmented Generation:** Grounds responses in retrieved knowledge-base content.
- **Semantic Search:** Uses Sentence Transformers embeddings and Qdrant vector storage.
- **Ticket Management:** Supports ticket creation, tracking, and updates.
- **AI Tool Calling:** Retrieves ticket details, searches knowledge, and proposes ticket updates.
- **Human-in-the-Loop Approval:** Authorized support staff can approve or reject proposed actions.
- **Resolution Workflows:** Tracks proposed, pending, approved, rejected, executed, and failed actions.
- **Role-Based Access Control:** Separates customer and support staff permissions.
- **Operations Dashboard:** Displays ticket and resolution activity.
- **Automated Testing:** Includes unit, integration, and agent-related tests.

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI |
| Frontend | Streamlit |
| Database | PostgreSQL |
| ORM and Migrations | SQLAlchemy, Alembic |
| Vector Database | Qdrant |
| Embeddings | Sentence Transformers |
| LLM Provider | Groq |
| Validation | Pydantic |
| Testing | Pytest |

## Architecture and Agent Workflow

1. A customer submits a question through the support chat.
2. The AI agent determines which support tools are needed.
3. The agent retrieves relevant knowledge or ticket information.
4. It generates a response using available verified context.
5. If a ticket update is appropriate, the agent proposes a resolution action.
6. An authorized support staff member reviews the proposal.
7. Approved actions are executed and recorded; rejected actions are not applied.

## Project Structure

- `backend/` — FastAPI application, APIs, agents, services, models, and workflows.
- `frontend/` — Streamlit application and dashboards.
- `data/` — Development datasets.
- `knowledge_base/` — Support knowledge documents.
- `evaluation/` — Agent evaluation components and reports.
- `tests/` — Automated test suite.
- `scripts/` — Development and maintenance scripts.
- `docs/` — Project documentation.
- `alembic.ini` — Database migration configuration.

## Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- A Groq API key

### 1. Clone the repository

```bash
git clone <repository-url>
cd "AI Customer Support Intelligence Platform"
```

### 2. Create and activate a virtual environment

Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
python -m pip install -e ".[dev]"
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and configure your local values.

Set your PostgreSQL connection string, Groq API key, and a secure JWT secret. Do not commit `.env` or expose credentials.

### 5. Prepare the database

Create the PostgreSQL database specified in `DATABASE_URL`, then apply migrations:

```cmd
alembic upgrade head
```

### 6. Start the backend

```cmd
uvicorn backend.app.main:app
```

API documentation:

`http://127.0.0.1:8000/docs`

### 7. Start the Streamlit frontend

Open another terminal, activate the virtual environment, and run:

```cmd
python -m streamlit run frontend/streamlit_app.py
```

## Testing

Stop the running application servers before running the complete test suite.

```cmd
python -m pytest -q
```

Latest verified result: **361 tests passed**.

## Human Approval and Safety

AI-generated ticket updates are proposals, not automatically trusted operations. Authorized human review is required before proposed updates are executed.

The platform records approval decisions and resolution activity to support traceability.

Customer records and business operations are simulated for development and demonstration purposes. The platform does not perform real financial transactions or send real customer communications.

## Project Status

The core backend, frontend, AI agent, knowledge retrieval, ticket operations, human approval workflows, and automated test suite have been implemented.
