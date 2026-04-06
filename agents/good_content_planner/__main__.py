import logging

import click
import uvicorn

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
)
from content_planner_agent import root_agent as content_planner_agent
from agent_executor import ADKAgentExecutor
from dotenv import load_dotenv

load_dotenv()

@click.command()
@click.option("--host", default="localhost")
@click.option("--port", default=10001)
@click.option("--name", default=None, help="Override agent name for registration")
def main(host, port, name):

    agent_name = name or "Content Planner Agent"

    agent_card = AgentCard(
        name=agent_name,
        description=content_planner_agent.description,
        version="1.0.0",
        default_input_modes=["text", "text/plain"],
        default_output_modes=["text", "text/plain"],
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"http://{host}:{port}",
            )
        ],
        skills=[
            AgentSkill(
                id="content_planner",
                name="Creates outlines for content",
                description="Creates outlines for content given a high-level description of the content",
                tags=["content_planner", "plan", "outline"],
                examples=[
                    "Create an outline for a short, upbeat, and encouraging X post about learning Java",
                ],
            )
        ],
    )

    request_handler = DefaultRequestHandler(
        agent_executor=ADKAgentExecutor(
            agent=content_planner_agent,
        ),
        task_store=InMemoryTaskStore(),
    )

    server = A2AStarletteApplication(
        agent_card=agent_card, http_handler=request_handler
    )

    app = server.build()

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
