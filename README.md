
[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/UJQa-DKG)

# Project Structure

This repo is organized by major system boundary:

```text
.
├─ frontend/                 # React chat UI
├─ backend/
│  ├─ client_agent/          # FastAPI app and client-side agent 
│  └─ server_agents/         # target agent services and supporting servers
└─ erc-8004/                 # Foundry dir for contracts and chain-specific code
 
```

## Components

### `frontend/`
- Vite + React app.
- Main chat UI lives in `src/AgentChat.tsx`.
- Calls the backend at `http://localhost:8000/chat`.

### `backend/client_agent/`
- Python FastAPI server for the chat endpoint.
- `server.py` exposes `POST /chat`.
- `agent.py` configures the Strands agent and model.
- `tools.py` contains custom tools; tools registered with `@tool` are loaded automatically.
- `.env.example` documents required environment variables.

### `backend/server_agents/`
- Separate agent services and supporting backend processes.
- Keep non-client-facing agent servers here.

### `erc-8004/`
- Smart contracts, scripts, tests, and other chain-related code.

### `a2a-samples/`
- Sample/reference code.
- Treat this as reference material unless a teammate is explicitly working on it.

## Quick Start

### Backend

```bash
cd backend/client_agent
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
python3 -m uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

Set `ANTHROPIC_API_KEY` in `backend/client_agent/.env` before starting the server.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL, usually `http://localhost:5173`.

## Conventions

- Top-level folders should represent real deployable systems or major domains.
- Backend services should stay under `backend/`.
- Contract code should stay under `erc-8004/`.
- Commit `.env.example`, never commit real `.env` files.
- Put shared code in a dedicated shared module only when multiple services actually use it.
>>>>>>> c9da093 (init commit)
