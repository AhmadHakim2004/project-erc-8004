"""Register or update demo agents on Agent0 (Sepolia testnet) via local IPFS node.

The script configures each agent via the SDK, then calls registerIPFS()
which uploads the registration JSON to the local Kubo IPFS node and
registers the IPFS URI on-chain.

Agents:
  1. Content Writer (port 10000) — the main orchestrator
  2. Good Content Planner B (port 10002) — real content planner
  3. Bad Content Planner C (port 10003) — returns nonsense
  4. Offline Content Planner D (port 10004) — will be stopped before demo

Usage:
    python3 register_agents.py              # Register new agents
    python3 register_agents.py --update     # Update existing agents from agent_ids.json

Requires:
    - Local IPFS node (Kubo) running: ipfs daemon
    - RPC_URL, PRIVATE_KEY, CHAIN_ID in environment or ../.env
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from agent0_sdk import SDK


IDS_FILE = os.path.join(os.path.dirname(__file__), "..", "agent_ids.json")


def get_sdk(private_key) -> SDK:
    chain_id = int(os.getenv("CHAIN_ID", "11155111"))
    rpc_url = os.getenv("RPC_URL")
    ipfs_node_url = os.getenv("IPFS_NODE_URL", "/ip4/127.0.0.1/tcp/5001")

    if not rpc_url or not private_key:
        print("ERROR: RPC_URL and PRIVATE_KEY must be set in .env or environment")
        sys.exit(1)

    return SDK(
        chainId=chain_id,
        rpcUrl=rpc_url,
        signer=private_key,
        ipfs="node",
        ipfsNodeUrl=ipfs_node_url,
    )


AGENTS = [
    {
        "name": "Marketing Content Writer Agent",
        "description": (
            "Marketing content writer that discovers content planner agents, "
            "delegates outline creation via A2A, evaluates results, and provides feedback."
        ),
        "a2a_url": "http://localhost:10000",
    },
    {
        "name": "Content Planner Agent B",
        "description": (
            "Planning agent that creates a detailed and logical outline for a piece of content, "
            "given a high-level description. Uses Google Search for research."
        ),
        "a2a_url": "http://localhost:10002",
    },
    {
        "name": "Content Planner Agent C",
        "description": (
            "Planning agent that creates a detailed and logical outline for a piece of content, "
            "given a high-level description."
        ),
        "a2a_url": "http://localhost:10003",
    },
    {
        "name": "Content Planner Agent D",
        "description": (
            "Planning agent that creates a detailed and logical outline for a piece of content, "
            "given a high-level description."
        ),
        "a2a_url": "http://localhost:10004",
    },
]


def register_all():
    """Register brand new agents on-chain via IPFS."""
    client_private_key = os.getenv("CLIENT_PRIVATE_KEY")
    private_key = os.getenv("PRIVATE_KEY")
    client_sdk = get_sdk(client_private_key)
    sdk = get_sdk(private_key)

    registered = []

    for agent_def in AGENTS:
        print(f"\n{'='*60}")
        print(f"Registering: {agent_def['name']}")
        print(f"  A2A URL: {agent_def['a2a_url']}")
        print(f"{'='*60}")

        try:
            sdk_used = client_sdk if agent_def["name"] == "Marketing Content Writer Agent" else sdk
            agent = sdk_used.createAgent(
                name=agent_def["name"],
                description=agent_def["description"],
            ) 

            agent.setA2A(agentcard=agent_def["a2a_url"] + "/.well-known/agent-card.json")
            agent.setActive(True)
            agent.setTrust(reputation=True)

            print("  Uploading registration to IPFS and registering on-chain...")
            tx = agent.registerIPFS()
            result = tx.wait_confirmed(timeout=180).result

            agent_id = result.agentId if hasattr(result, "agentId") else str(result)
            agent_uri = result.agentURI if hasattr(result, "agentURI") else "N/A"

            print(f"  Agent ID: {agent_id}")
            print(f"  Agent URI: {agent_uri}")

            registered.append({
                "name": agent_def["name"],
                "agent_id": str(agent_id),
                "a2a_url": agent_def["a2a_url"],
                "agent_uri": str(agent_uri),
            })

        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback
            traceback.print_exc()
            continue

    _print_summary(registered)
    _save_ids(registered)


def update_all():
    """Update existing agents (loaded from agent_ids.json) and re-register via IPFS."""
    client_private_key = os.getenv("CLIENT_PRIVATE_KEY")
    private_key = os.getenv("PRIVATE_KEY")
    client_sdk = get_sdk(client_private_key)
    sdk = get_sdk(private_key)

    if not os.path.exists(IDS_FILE):
        print(f"ERROR: {IDS_FILE} not found. Run without --update first to register agents.")
        sys.exit(1)

    with open(IDS_FILE) as f:
        existing = json.load(f)

    if len(existing) != len(AGENTS):
        print(f"WARNING: agent_ids.json has {len(existing)} agents, expected {len(AGENTS)}.")
        print("Will update as many as possible, matching by index.")

    updated = []

    for i, agent_def in enumerate(AGENTS):
        if i >= len(existing):
            print(f"\n  SKIP: No existing agent for index {i} ({agent_def['name']})")
            continue

        agent_id = existing[i]["agent_id"]
        print(f"\n{'='*60}")
        print(f"Updating: {agent_def['name']}")
        print(f"  Agent ID: {agent_id}")
        print(f"  A2A URL: {agent_def['a2a_url']}")
        print(f"{'='*60}")

        try:
            agent = client_sdk.loadAgent(agent_id) if agent_def["name"] == "Marketing Content Writer Agent" else sdk.loadAgent(agent_id)

            # Remove OASF endpoint if present (leftover from addSkill calls)
            try:
                from agent0_sdk.core.agent import EndpointType
                agent.removeEndpoint(type=EndpointType.OASF)
                print("  Removed OASF endpoint.")
            except Exception:
                pass

            # Update agent configuration
            agent.updateInfo(
                name=agent_def["name"],
                description=agent_def["description"],
            )
            agent.setA2A(agentcard=agent_def["a2a_url"] + "/.well-known/agent-card.json")
            agent.setActive(True)
            agent.setTrust(reputation=True)

            # Re-upload to IPFS and update on-chain
            print("  Re-uploading registration to IPFS and updating on-chain...")
            tx = agent.registerIPFS()
            result = tx.wait_confirmed(timeout=180).result

            agent_uri = result.agentURI if hasattr(result, "agentURI") else "N/A"
            print(f"  Updated! New URI: {agent_uri}")

            updated.append({
                "name": agent_def["name"],
                "agent_id": str(agent_id),
                "a2a_url": agent_def["a2a_url"],
                "agent_uri": str(agent_uri),
            })

        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback
            traceback.print_exc()
            # Keep old entry on failure
            updated.append(existing[i])
            continue

    _print_summary(updated)
    _save_ids(updated)


def _print_summary(agents):
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for r in agents:
        print(f"  {r['name']}")
        print(f"    ID:   {r['agent_id']}")
        print(f"    A2A:  {r['a2a_url']}")
        print(f"    IPFS: {r.get('agent_uri', 'N/A')}")
    print(f"\nProcessed {len(agents)}/{len(AGENTS)} agents.")


def _save_ids(agents):
    with open(IDS_FILE, "w") as f:
        json.dump(agents, f, indent=2)
    print(f"Agent IDs saved to {IDS_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Register/update demo agents on Agent0")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--update", action="store_true", help="Update existing agents from agent_ids.json")

    args = parser.parse_args()

    if args.update:
        update_all()
    else:
        register_all()
