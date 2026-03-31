import os
from pathlib import Path

from strands import Agent
from strands_tools import calculator, current_time
import tools as tools_module
from strands.models.anthropic import AnthropicModel
# remember to: pip install 'strands-agents[ollama]' if using ollama
# from strands.models.ollama import OllamaModel
from dotenv import load_dotenv
from prompt import SYSTEM_PROMPT

load_dotenv(Path(__file__).with_name(".env"))

api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    raise RuntimeError("ANTHROPIC_API_KEY is not set in backend/client_agent/.env")

model = AnthropicModel(
    client_args={
        "api_key": api_key,
    },
    max_tokens=1028,
    model_id="claude-sonnet-4-20250514",
    params={
        "temperature": 0.7,
    }
)

# ollama_model = OllamaModel(
#     host="http://localhost:11434",
#     model_id="qwen3.5:4b",
#     temperature=0.7,
#     keep_alive="10m",
#     stop_sequences=["###", "END"],
#     options={"top_k": 40}
# )

def load_custom_tools():
    return list(tools_module.TOOL_REGISTRY)


def run_agent(message):
    return agent(message)

agent = Agent(
    model=model,
    # model=ollama_model,
    system_prompt=SYSTEM_PROMPT,
    tools=[calculator, current_time, *load_custom_tools()],
)
