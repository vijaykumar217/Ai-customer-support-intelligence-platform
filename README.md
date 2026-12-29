# AI Customer Support Intelligence Platform

An AI-powered customer support platform combining **Generative AI, Retrieval-Augmented Generation (RAG), semantic search, intelligent ticket investigation, and human-in-the-loop resolution workflows**.

## Overview

The AI Customer Support Intelligence Platform is designed to improve customer support operations through an LLM-powered agent that can retrieve knowledge, investigate ticket information, and propose structured support actions.

Built with FastAPI, Streamlit, PostgreSQL, Qdrant, and Groq, the platform combines knowledge-grounded AI responses with controlled resolution workflows.

Unlike a basic chatbot, the system supports tool calling, ticket investigation, and human-supervised actions. Proposed ticket updates require authorized human approval before execution.

## System Architecture

```mermaid
flowchart TB
    USER[Customer / Support Administrator]

    subgraph FRONTEND["Frontend Layer"]
        UI[Streamlit Application]
        CHAT[Customer Support Chat]
        OPS[Operations Dashboard]
        APPROVAL[Human Approval Center]

        UI --> CHAT
        UI --> OPS
        UI --> APPROVAL
    end

    subgraph BACKEND["Backend Layer"]
        API[FastAPI REST API]
        AUTH[Authentication and RBAC]
        AGENT[AI Agent]
        TOOLS[Tool Calling Service]
        WORKFLOW[Resolution Workflow]
    end

    subgraph AI["AI and Retrieval Layer"]
        GROQ[Groq LLM API]
        RETRIEVAL[RAG Retrieval Service]
        EMBEDDINGS[Sentence Transformers]
        QDRANT[(Qdrant Vector Database)]
        KNOWLEDGE[Knowledge Base Documents]

        KNOWLEDGE --> EMBEDDINGS
        EMBEDDINGS --> QDRANT
        RETRIEVAL --> EMBEDDINGS
        RETRIEVAL --> QDRANT
    end

    subgraph DATA["Data Layer"]
        DB[(PostgreSQL)]
        TICKETS[Customers and Tickets]
        CONVERSATIONS[Conversations]
        ACTIONS[Resolution Actions]
        APPROVALS[Approval Requests]

        DB --- TICKETS
        DB --- CONVERSATIONS
        DB --- ACTIONS
        DB --- APPROVALS
    end

    USER --> UI
    UI <--> API
    API --> AUTH
    AUTH --> AGENT
    AGENT --> TOOLS
    TOOLS <--> GROQ
    TOOLS --> RETRIEVAL
    TOOLS --> WORKFLOW
    API <--> DB
    WORKFLOW <--> DB
```


## Application Screenshots

### Customer Support Chat

The customer interface provides ticket creation and an AI-powered support conversation experience.

![Customer Support Chat](docs/screenshots/customer-chat.webp)

### Human Approval Center

Support staff can review AI-proposed actions, inspect resolution activity, and manage pending approval requests.

![Human Approval Center](docs/screenshots/approval-center.webp)

### Operations Dashboard

The operations dashboard provides an overview of support tickets, ticket statuses, priorities, and AI resolution activity.

![Operations Dashboard](docs/screenshots/operations-dashboard.webp)


## Key Features

### AI-Powered Customer Support
- LLM-powered customer support assistant.
- Custom tool-calling agent for coordinating support operations.
- Context-aware responses based on available ticket and knowledge information.
- Grounded responses with safeguards against unsupported answers.

### Retrieval-Augmented Generation
- Semantic retrieval from customer support knowledge documents.
- Sentence Transformers for text embeddings.
- Qdrant vector database for similarity search.
- Knowledge-grounded response generation with source visibility.

### Intelligent Ticket Management
- Ticket creation and tracking.
- Ticket detail investigation.
- Ticket status and priority management.
- Customer-specific ticket access.

### AI Tool Calling
The agent supports the following tools:

- `get_ticket_details` — retrieves relevant ticket information.
- `search_knowledge_base` — searches the support knowledge base.
- `propose_ticket_update` — proposes a ticket update for human review.

### Human-in-the-Loop Approval
- AI-generated ticket updates are submitted as proposals.
- Authorized support staff can approve or reject proposed actions.
- Approved actions proceed through the resolution workflow.
- Rejected actions are not applied.
- Approval decisions and action statuses are recorded.

### Operations and Monitoring
- Streamlit dashboards for customer conversations and ticket operations.
- Human Approval Center.
- Resolution action tracking.
- Agent diagnostics and evaluation support.

### Security and Reliability
- Authentication and role-based access control.
- Customer and support staff permission separation.
- Controlled action execution.
- Error handling and automated test coverage.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.12 |
| Backend Framework | FastAPI |
| Frontend Framework | Streamlit |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Vector Database | Qdrant |
| Embedding Model | Sentence Transformers (`all-MiniLM-L6-v2`) |
| LLM Provider | Groq API |
| Data Validation | Pydantic |
| API Communication | HTTPX |
| Testing Framework | Pytest |

## AI Agent Workflow

1. A customer submits a support question through the Streamlit interface.
2. The FastAPI backend authenticates the request and applies access controls.
3. The AI agent analyzes the request and determines which tools are required.
4. The agent retrieves relevant knowledge or investigates ticket details.
5. The LLM generates a response using the available context.
6. When a ticket update is appropriate, the agent proposes a structured resolution action.
7. An authorized support staff member reviews the proposed action.
8. Approved actions are executed and recorded; rejected actions remain unapplied.

## Human-in-the-Loop Resolution Lifecycle

```mermaid
flowchart TD
    A[Customer Support Request]
    B[AI Agent Investigation]
    C[Resolution Action Proposed]
    D[Pending Human Approval]
    E{Authorized Staff Decision}
    F[Approved]
    G[Rejected]
    H[Execute Action]
    I[Record Execution]
    J[Record Rejection]

    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Approve| F
    E -->|Reject| G
    F --> H
    H --> I
    G --> J
```

## Project Structure

```text
AI Customer Support Intelligence Platform/
│
├── backend/          # FastAPI application, agents, APIs, services and workflows
├── frontend/         # Streamlit application and dashboards
├── data/             # Development datasets
├── knowledge_base/   # Customer support knowledge documents
├── evaluation/       # Agent evaluation components and reports
├── tests/            # Unit and integration tests
├── scripts/          # Development and maintenance scripts
├── docs/             # Project documentation
├── storage/          # Local vector database storage (generated)
├── alembic.ini       # Database migration configuration
├── pyproject.toml    # Project dependencies and configuration
├── .env.example      # Environment variable template
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- Groq API key
- Git

### 1. Clone the repository

```cmd
git clone https://github.com/vijaykumar217/Ai-customer-support-intelligence-platform.git
cd Ai-customer-support-intelligence-platform
```

### 2. Create and activate a virtual environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install project dependencies

```cmd
python -m pip install -e ".[dev]"
```

### 4. Configure environment variables

Copy `.env.example` to `.env`:

```cmd
copy .env.example .env
```

Configure the required local settings in `.env`, including:

- PostgreSQL database connection.
- Groq API key.
- Secure JWT secret.
- Other application-specific settings provided in `.env.example`.

Never commit `.env` or expose API keys and credentials.

### 5. Prepare the PostgreSQL database

Create the PostgreSQL database specified by `DATABASE_URL` in your environment configuration.

Apply database migrations:

```cmd
alembic upgrade head
```

### 6. Start the FastAPI backend

```cmd
uvicorn backend.app.main:app
```

Backend API:

`http://127.0.0.1:8000`

Interactive Swagger documentation:

`http://127.0.0.1:8000/docs`

### 7. Start the Streamlit frontend

Open a second terminal, navigate to the project directory, and activate the virtual environment.

Run:

```cmd
python -m streamlit run frontend/streamlit_app.py
```

The Streamlit application will be available at:

`http://localhost:8501`

## API Documentation

The backend exposes REST API endpoints for authentication, customer support, ticket operations, conversations, and human approval workflows.

Interactive API documentation is available through FastAPI Swagger UI:

`http://127.0.0.1:8000/docs`

The main API areas include:

| API Area | Purpose |
|---|---|
| Authentication | User login and registration |
| Tickets | Ticket creation, retrieval and management |
| Conversations | Customer support conversations |
| AI Agent | AI-powered support and tool coordination |
| Knowledge Retrieval | Knowledge-base search |
| Approvals | Review and approve or reject proposed actions |
| Resolution Actions | Track proposed and executed resolution actions |

All application API routes use the `/api/v1` prefix.

## Testing

The project includes automated unit, integration, and agent-related tests.

Run the complete test suite:

```cmd
python -m pytest -q
```

**Latest verified test result: 361 tests passed.**

Stop the running backend and frontend before executing the complete test suite because the local Qdrant storage can be locked by an active application process.

## Human Approval and Safety

The platform follows a human-supervised approach to AI-driven support operations.

- AI-generated ticket updates are proposals, not automatically trusted operations.
- Authorized human review is required before proposed updates are executed.
- Rejected proposals are not applied.
- Resolution activity and approval decisions are recorded.
- Customer access is restricted according to role-based permissions.
- Customer records and business operations are simulated for development and demonstration purposes.

The platform does not perform real financial transactions or send real customer communications.

## Project Status

The core application has been implemented, including:

- FastAPI backend and Streamlit frontend.
- Custom LLM-based tool-calling agent.
- RAG-based knowledge retrieval using Qdrant.
- PostgreSQL-backed customer and ticket management.
- Human-in-the-loop approval and resolution workflows.
- Role-based access control.
- Automated test suite with 361 passing tests.

## Author

**Developed as a practical AI engineering and backend development