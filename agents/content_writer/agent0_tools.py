"""Agent0 SDK tools for discovering agents, delegating tasks via A2A, and giving feedback."""

import json
import logging
import os
import traceback
import requests

from agent0_sdk import SDK

logger = logging.getLogger(__name__)

# ANSI colors for terminal output
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _log(icon, color, title, detail=""):
    """Print a formatted log line to the terminal."""
    print(f"\n{color}{BOLD}  {icon}  {title}{RESET}")
    if detail:
        for line in detail.strip().split("\n"):
            print(f"      {color}{line}{RESET}")


def _get_onchain_reputation(sdk, token_id: int) -> dict:
    """Get reputation directly from the on-chain reputation registry contract.

    Uses readAllFeedback() — only agentId is mandatory, one call, no subgraph required.
    """
    try:
        rep_reg = sdk.reputation_registry
        _, _, values, decimals_list, tags1, _, _ = rep_reg.functions.readAllFeedback(
            token_id, [], "", "", False
        ).call()
        if not values:
            return {"average_value": 0, "feedback_count": 0, "tags": tags1}
        scores = [float(v) / (10 ** d) if d else float(v) for v, d in zip(values, decimals_list)]
        avg = sum(scores) / len(scores)
        return {"average_value": round(avg, 2), "feedback_count": len(scores), "tags": tags1}
    except Exception as e:
        logger.warning(f"On-chain reputation fetch failed for token {token_id}: {e}")
        return {"average_value": 0, "feedback_count": 0, "tags": []}


def _extract_text_from_result(result: dict) -> str:
    """Extract plain text from a JSON-RPC A2A result dict."""
    # result may be a Task or Message object serialized as dict
    # Try common paths: artifacts[].parts[].text, parts[].text, status.message.parts[].text
    for artifact in result.get("artifacts", []):
        for part in artifact.get("parts", []):
            if isinstance(part, dict) and part.get("text"):
                return part["text"]
            if isinstance(part, str):
                return part
    for part in result.get("parts", []):
        if isinstance(part, dict) and part.get("text"):
            return part["text"]
    msg = result.get("status", {}).get("message", {})
    for part in msg.get("parts", []):
        if isinstance(part, dict) and part.get("text"):
            return part["text"]
    return str(result)


def _get_sdk() -> SDK:
    """Initialize Agent0 SDK (read-only). Subgraph disabled — use on-chain calls directly."""
    return SDK(
        chainId=int(os.getenv("CHAIN_ID", "11155111")),
        rpcUrl=os.getenv("RPC_URL"),
        signer=os.getenv("PRIVATE_KEY"),
        subgraphOverrides={int(os.getenv("CHAIN_ID", "11155111")): None},
    )


def _get_sdk_with_signer() -> SDK:
    """Initialize Agent0 SDK with signer (needed for feedback transactions)."""
    return SDK(
        chainId=int(os.getenv("CHAIN_ID", "11155111")),
        rpcUrl=os.getenv("RPC_URL"),
        signer=os.getenv("CLIENT_PRIVATE_KEY"),
    )


def discover_content_planners() -> str:
    """Discover content planner agents registered on Agent0.

    Searches the Agent0 registry for active agents that have A2A skills
    related to content planning. Returns a list of agents with their IDs,
    names, descriptions, and reputation scores.

    Returns:
        JSON string with list of discovered agents.
    """
    _log("🔍", CYAN, "AGENT0 DISCOVERY — Searching for content planner agents...",
         'Querying 8004Scan REST API for active agents with A2A skills.')

    url = (
        "https://testnet.8004scan.io/api/v1/agents"
        "?chain_id=11155111&search=Content+Planner"
        "&is_testnet=true&has_a2a=true&is_registered=true"
    )

    try:
        sdk = _get_sdk()

        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        items = data.get("items", [])
        _log("📋", CYAN, f"AGENT0 DISCOVERY — Found {len(items)} agent(s) total")

        filtered_agents = []
        for agent in items:
            if str(agent.get("token_id")) == os.getenv("CLIENT_AGENT_TOKEN_ID", "2650"):
                continue  # skip self

            agent_info = {
                "agent_id": str(agent.get("chain_id", "")) + ":" + str(agent.get("token_id", "")),
                "name": agent.get("name", ""),
                "description": agent.get("description", ""),
            }

            _log("🤖", CYAN, f"  Agent: {agent_info['name']}",
                 f"ID: {agent_info['agent_id']}")

            # Fetch reputation directly from on-chain contract (no subgraph needed)
            token_id = int(agent.get("token_id", 0))
            rep = _get_onchain_reputation(sdk, token_id)
            agent_info["reputation"] = rep
            if rep["feedback_count"] > 0:
                _log("⭐", YELLOW, f"  Reputation: avg={rep['average_value']}/100, feedback_count={rep['feedback_count']}, tags={rep['tags']}")
            else:
                _log("⭐", YELLOW, f"  Reputation: No feedback yet")

            filtered_agents.append(agent_info)

        if not filtered_agents:
            _log("❌", RED, "AGENT0 DISCOVERY — No content planner agents found!")
            return json.dumps({"status": "no_agents_found", "agents": []})

        _log("✅", GREEN, f"AGENT0 DISCOVERY — Returning {len(filtered_agents)} agent(s) to content writer")
        return json.dumps({"status": "success", "agents": filtered_agents}, indent=2)

    except Exception as e:
        _log("❌", RED, f"AGENT0 DISCOVERY — Error: {e}")
        logger.error(f"Error discovering agents: {e}\n{traceback.format_exc()}")
        return json.dumps({"status": "error", "message": str(e)})


def send_task_to_agent(agent_id: str, prompt: str) -> str:
    """Send a content planning task to a specific agent via A2A.

    Loads the agent from Agent0 registry and sends a message via the
    A2A protocol. Returns the agent's response or an error if the agent
    is unreachable.

    Args:
        agent_id: The Agent0 ID of the target agent (e.g., "11155111:123").
        prompt: The content planning task to send to the agent.

    Returns:
        JSON string with the agent's response or error details.
    """
    _log("📤", MAGENTA, f"A2A TASK — Sending task to agent {agent_id}",
         f"Prompt: {prompt[:100]}{'...' if len(prompt) > 100 else ''}")

    try:
        sdk = _get_sdk()

        _log("📡", MAGENTA, f"A2A TASK — Loading agent {agent_id} from registry...")
        agent = sdk.loadAgent(agent_id)
        agent_name = agent.name if hasattr(agent, "name") else agent_id

        # Resolve the A2A base URL from the agent's registered endpoint
        a2a_endpoint = agent.a2aEndpoint
        if not a2a_endpoint:
            raise ValueError(f"Agent {agent_id} has no A2A endpoint registered")

        # Strip agent-card path to get the base URL
        import re
        base_url = re.sub(r"/(\.well-known/)?(agent-card|agent)\.json$", "", a2a_endpoint.rstrip("/"))

        _log("📡", MAGENTA, f"A2A TASK — Sending JSON-RPC to '{agent_name}' at {base_url}")

        # Build JSON-RPC request matching a2a-sdk 1.0.0a0 server format
        import uuid
        rpc_body = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "SendMessage",
            "params": {
                "message": {
                    "role": "ROLE_USER",
                    "parts": [{"text": prompt}],
                    "message_id": str(uuid.uuid4()),
                }
            }
        }

        resp = requests.post(
            base_url,
            json=rpc_body,
            headers={"Content-Type": "application/json"},
            timeout=120,
        )
        resp.raise_for_status()
        rpc_response = resp.json()

        if "error" in rpc_response:
            raise RuntimeError(f"JSON-RPC error: {rpc_response['error']}")

        # Extract text from JSON-RPC result
        result_data = rpc_response.get("result", {})
        response_text = _extract_text_from_result(result_data)

        _log("✅", GREEN, f"A2A TASK — Got response from '{agent_name}'",
             response_text)

        return json.dumps({
            "status": "success",
            "agent_id": agent_id,
            "response": response_text,
        }, indent=2)

    except Exception as e:
        _log("❌", RED, f"A2A TASK — Failed to reach agent {agent_id}",
             f"Error: {e}")
        logger.error(f"Error sending task to agent {agent_id}: {e}\n{traceback.format_exc()}")
        return json.dumps({
            "status": "error",
            "agent_id": agent_id,
            "message": str(e),
        })


def give_agent_feedback(agent_id: str, score: int, tag: str, comment: str) -> str:
    """Give feedback to an agent after using its services.

    Submits on-chain feedback via Agent0 to rate the agent's performance.
    Score should be 0-100. Use appropriate tags like 'quality' for bad output
    or 'reliability' for offline/unreachable agents.

    Args:
        agent_id: The Agent0 ID of the agent to rate (e.g., "11155111:123").
        score: Rating from 0 (worst) to 100 (best).
        tag: Category tag for the feedback (e.g., "quality", "reliability").
        comment: Text description of why this score was given.

    Returns:
        JSON string confirming feedback submission or error.
    """
    score_color = GREEN if score >= 70 else YELLOW if score >= 40 else RED
    _log("📝", score_color, f"FEEDBACK — Submitting on-chain feedback for agent {agent_id}",
         f"Score: {score}/100 | Tag: {tag} | Comment: {comment}")

    try:
        sdk = _get_sdk_with_signer()

        _log("⛓️", score_color, f"FEEDBACK — Broadcasting transaction to Sepolia...")
        tx = sdk.giveFeedback(
            agentId=agent_id,
            value=score,
            tag1=tag,
        )

        _log("⏳", YELLOW, f"FEEDBACK — Waiting for transaction confirmation...")
        result = tx.wait_confirmed(timeout=180).result
        feedback_id = result.id if hasattr(result, "id") else str(result)

        _log("✅", GREEN, f"FEEDBACK — Confirmed! Agent {agent_id} scored {score}/100",
             f"Tag: {tag} | Feedback ID: {feedback_id}")

        return json.dumps({
            "status": "success",
            "agent_id": agent_id,
            "score": score,
            "tag": tag,
            "comment": comment,
            "feedback_id": str(feedback_id),
        }, indent=2)

    except Exception as e:
        _log("❌", RED, f"FEEDBACK — Failed for agent {agent_id}",
             f"Error: {e}")
        logger.error(f"Error giving feedback to agent {agent_id}: {e}\n{traceback.format_exc()}")
        return json.dumps({
            "status": "error",
            "agent_id": agent_id,
            "message": str(e),
        })
