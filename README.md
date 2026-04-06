# A2A + Agent0 Demo

A live demonstration of decentralised agent-to-agent collaboration built on the [A2A protocol](https://google.github.io/A2A/) and [Agent0](https://agent0.ai/) on-chain registry.

A **Marketing Content Writer** agent discovers available **Content Planner** agents from the Agent0 on-chain registry, delegates outline creation to them over A2A, evaluates the quality of each response, submits on-chain reputation feedback via ERC-8004, then uses the best outline to write finished marketing content — all visible in a browser-based chat UI.

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.10+ | 3.11+ required for the GUI |
| [uv](https://docs.astral.sh/uv/) | Install via `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| [IPFS Kubo](https://docs.ipfs.tech/install/command-line/) | Only needed for agent registration, not the demo itself |
| Google Gemini API key | [Get one here](https://aistudio.google.com/app/apikey) |
| Ethereum Sepolia wallet | Needs a small amount of Sepolia ETH for on-chain transactions |
| Alchemy (or any Sepolia RPC) | [alchemy.com](https://www.alchemy.com/) — free tier is enough |

## Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd d21-proj-ah
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

```dotenv
# Google Gemini API key — https://aistudio.google.com/app/apikey
GOOGLE_API_KEY=your_google_api_key_here

# Sepolia RPC endpoint — e.g. Alchemy
RPC_URL=https://eth-sepolia.g.alchemy.com/v2/your_alchemy_key

# Wallet that OWNS the content writer agent on-chain
CLIENT_PRIVATE_KEY=0x...

# Wallet that OWNS the content planner agents on-chain
PRIVATE_KEY=0x...

# Ethereum Sepolia chain ID — do not change
CHAIN_ID=11155111

# Local IPFS Kubo node — do not change unless you moved the daemon
IPFS_NODE_URL=/ip4/127.0.0.1/tcp/5001
```


> **Two wallets**: `CLIENT_PRIVATE_KEY` is used by the content writer agent when submitting feedback on-chain. `PRIVATE_KEY` is used by the content planner agents so you can submit feedback.


### 3. Install dependencies

Each component has its own virtual environment managed by `uv`. Run the following from the project root to sync all of them:

```bash
# Content Writer agent
cd agents/content_writer && uv sync && cd ../..

# Good Content Planner (used for agents B and D)
cd agents/good_content_planner && uv sync && cd ../..

# Bad Content Planner
cd agents/bad_content_planner && uv sync && cd ../..

# GUI server
cd hosts/gui && uv sync && cd ../..
```

### 4. Install the registration script dependencies

```bash
cd scripts
pip install -r requirements.txt
cd ..
```

---

## Registering agents on-chain (You don't need to do that, you can skip this step and use the deployed agents)

> **You only need to do this once.** If `agent_ids.json` already exists in the project root with valid agent IDs, skip this section and go straight to [Running the demo](#running-the-demo).

The agents must be registered on the Agent0 registry (Ethereum Sepolia) before they can discover each other. Registration uploads a metadata file to your local IPFS node and records the IPFS URI on-chain.

### 4a. Start the IPFS daemon

```bash
ipfs daemon &
```

Wait until you see `Daemon is ready` in the output.

### 4b. Start the agent A2A servers

The registration script fetches each agent's card from its live A2A server, so all agents must be running before you register them. Start each one in a separate terminal tab:

```bash
# Good Content Planner B (port 10002)
cd agents/good_content_planner
uv run . --port 10002 --name "Content Planner Agent B"

# Bad Content Planner C (port 10003)
cd agents/bad_content_planner
uv run . --port 10003

# Offline Content Planner D (port 10004) — started now, stopped before the demo
cd agents/good_content_planner
uv run . --port 10004 --name "Content Planner Agent D"

# Content Writer (port 10000)
cd agents/content_writer
uv run . --port 10000
```

### 4c. Register all agents

```bash
cd scripts
python3 register_agents.py
```

This will:
1. Create each agent in the Agent0 registry
2. Upload its registration JSON to IPFS
3. Record the IPFS URI on-chain (one Sepolia transaction per agent)
4. Save the resulting agent IDs to `agent_ids.json`

The process takes ~2 minutes (waiting for Sepolia confirmations). You should see output like:

```
============================================================
Registering: Marketing Content Writer Agent
  A2A URL: http://localhost:10000
============================================================
  Uploading registration to IPFS and registering on-chain...
  Agent ID: 11155111:2650
  Agent URI: ipfs://Qm...
```

### 4d. Updating existing agents

If you change an agent's description or A2A URL after first registration, update on-chain without creating a new agent ID:

```bash
python3 register_agents.py --update
```

---

## Running the demo

### Quick start (macOS — all agents in one command)

```bash
chmod +x scripts/run_all.sh
./scripts/run_all.sh
```

This opens a new Terminal tab for each component. The `--no-d` flag also starts the offline planner D if you need it:

```bash
./scripts/run_all.sh --no-d
```

### Manual start (any OS)

Open a terminal for each component and run the commands below.

**Good Content Planner B** (port 10002):
```bash
cd agents/good_content_planner
uv run . --port 10002 --name "Content Planner Agent B"
```

**Bad Content Planner C** (port 10003):
```bash
cd agents/bad_content_planner
uv run . --port 10003
```

**Content Writer** (port 10000):
```bash
cd agents/content_writer
uv run . --port 10000
```

**GUI server** (port 8000):
```bash
cd hosts/gui
uv run uvicorn server:app --host 0.0.0.0 --port 8000
```

> **Note**: Planner D (port 10004) is intentionally left offline to demonstrate that the content writer correctly identifies and penalises unreachable agents with a low reliability score.

### Open the UI

Navigate to **http://localhost:8000** in your browser.

1. The endpoint field is pre-filled with `http://localhost:10000` (the content writer).
2. Click **Connect** to load the agent card.
3. Type a content request and press **Send** — for example:
   - *"Create a marketing campaign for a new eco-friendly water bottle"*
   - *"Write a product launch blog post for a fitness app"*
4. Watch the agent discover planners, delegate, evaluate, give on-chain feedback, and return finished content.

---

## How it works

### Deployed contracts (Ethereum Sepolia)

The demo uses the live Agent0 ERC-8004 contracts deployed on Sepolia:

| Contract | Address |
|---|---|
| IdentityRegistry | [`0x8004A818BFB912233c491871b3d84c89A494BD9e`](https://sepolia.etherscan.io/address/0x8004A818BFB912233c491871b3d84c89A494BD9e) |
| ReputationRegistry | [`0x8004B663056A597Dffe9eCcC1965A193B7388713`](https://sepolia.etherscan.io/address/0x8004B663056A597Dffe9eCcC1965A193B7388713) |

Agent registrations are stored in the **IdentityRegistry** and reputation scores are read from and written to the **ReputationRegistry** via `readAllFeedback()` and `giveFeedback()`.

### Discovery

The content writer calls `discover_content_planners()`, which queries the [8004scan REST API](https://testnet.8004scan.io) for agents with "Content Planner" in their name that are registered on Sepolia and have an A2A endpoint (We wanted to use the agent0 sdk for that too but it was broken for finding agents). It then reads each agent's reputation directly from the on-chain ERC-8004 contract via `readAllFeedback()` and computes an average score.

### Delegation

The writer calls `send_task_to_agent(agent_id, prompt)`, which:
1. Loads the agent from the Agent0 registry to resolve its A2A URL
2. Sends a JSON-RPC 2.0 `SendMessage` request to that URL
3. Parses the task artifact from the response and returns the text

### Evaluation & on-chain feedback

After reviewing each planner's response, the writer calls `give_agent_feedback(agent_id, score, tag, comment)`:
- Good responses → score 90–100, tag `"quality"`
- Bad/nonsense responses → score 10–20, tag `"quality"`
- Offline/unreachable agents → score 0–10, tag `"reliability"`

Each feedback call submits a transaction to the ERC-8004 contract on Sepolia and waits for confirmation. The scores accumulate on-chain and affect the agent's reputation in future discovery calls.

### Two orchestration modes

The content writer agent has two instruction modes defined in `content_writer_agent.py`:

| Mode | Behaviour |
|---|---|
| `instruction_use_all` | Sends the task to **all** discovered planners, evaluates every response, gives feedback to each, picks the best outline |
| `instruction_use_best` | Selects only the **highest-reputation** planner, delegates to it, evaluates and gives feedback |

Switch between modes by changing the `instruction=` argument in `root_agent` at the bottom of `content_writer_agent.py`.

---

## Ports reference

| Port | Component |
|---|---|
| `8000` | GUI web server |
| `10000` | Content Writer Agent (orchestrator) |
| `10002` | Good Content Planner B |
| `10003` | Bad Content Planner C |
| `10004` | Offline Content Planner D (not started in demo) |

---

## AI Use
AI was used throughout this project, there's no clear distinction between what's AI code and what's not as most files have a mix of both.