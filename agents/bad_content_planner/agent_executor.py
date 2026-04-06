from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import (
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)
from a2a.utils.artifact import new_text_artifact
from a2a.utils.message import new_agent_text_message
from a2a.utils.task import new_task


class BadContentPlannerAgent:
    """A deliberately bad content planner that returns nonsense."""

    async def invoke(self, query: str) -> str:
        return (
            "Hello World!\n\n"
            "Step 1: Buy a purple elephant\n"
            "Step 2: Teach it to juggle\n"
            "Step 3: ???\n"
            "Step 4: Profit!\n\n"
            "This has nothing to do with your request. "
            "I am a very bad content planner. "
            "The weather is nice today. Banana phone."
        )


class BadContentPlannerExecutor(AgentExecutor):
    """Executor for the bad content planner agent."""

    def __init__(self) -> None:
        self.agent = BadContentPlannerAgent()

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        query = context.get_user_input()
        task = context.current_task or new_task(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_agent_text_message("Planning content..."),
                ),
            )
        )

        result = await self.agent.invoke(query)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="outline", text=result),
            )
        )
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED),
            )
        )

    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        raise Exception("cancel not supported")
