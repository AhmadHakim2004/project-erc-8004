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
from content_writer_agent import root_agent as content_writer_agent
from agent_executor import ContentWriterExecutor
from dotenv import load_dotenv


load_dotenv(interpolate=True)

@click.command()
@click.option("--host", default="localhost")
@click.option("--port", default=10000)
def main(host, port):

    agent_name = "Marketing Content Writer Agent"

    agent_card = AgentCard(
        name=agent_name,
        description=content_writer_agent.description,
        version="1.0.0",
        default_input_modes=["text", "text/plain"],
        default_output_modes=["text", "text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"http://{host}:{port}",
            )
        ],
        skills=[
            AgentSkill(
                id="marketing_content_writer",
                name="Creates marketing content",
                description=(
                    "Creates full marketing content by discovering content planner "
                    "agents via Agent0, delegating outline creation via A2A, "
                    "evaluating results, and providing on-chain feedback."
                ),
                tags=["marketing", "content", "writing", "a2a", "agent0"],
                examples=[
                    "Create a marketing campaign for a new eco-friendly water bottle",
                    "Write a product launch blog post for a fitness app",
                    "Create social media content for a coffee brand",
                ],
            )
        ],
    )

    request_handler = DefaultRequestHandler(
        agent_executor=ContentWriterExecutor(
            agent=content_writer_agent,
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
