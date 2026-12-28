from typing import Any

from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.hooks import (
    HookAborted,
    InterceptionPoint,
    ToolCallHookContext,
    register_hook,
    unregister_hook,
)
from crewai.project import CrewBase, agent, crew, task

from my_first_flow.config import build_llm
from my_first_flow.converter import RepairingConverter
from my_first_flow.models import CustomerProfile, Perfume
from my_first_flow.rules import profile_guardrail
from my_first_flow.sheets import catalog_read_args, parse_catalog, parse_result


@CrewBase
class CatalogCrew:
    """Reads the catalog and profiles the customer."""

    agents: list[BaseAgent]
    tasks: list[Task]

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self, preferences: str, llm: Any = None) -> None:
        self.preferences = preferences
        self.llm = llm
        self.catalog: list[Perfume] = []

    @agent
    def catalog_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["catalog_analyst"],  # type: ignore[index]
            llm=self.llm or build_llm("catalog_analyst"),
        )

    @task
    def profile_customer(self) -> Task:
        return Task(
            config=self.tasks_config["profile_customer"],  # type: ignore[index]
            output_pydantic=CustomerProfile,
            converter_cls=RepairingConverter,
            guardrail=profile_guardrail(self.preferences),
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            cache=False,
            tool_failure_policy="raise",
            verbose=True,
        )

    def run(self, inputs: dict[str, Any]) -> CustomerProfile:
        crew_instance = self.crew()
        errors: list[Exception] = []

        def ours(ctx: ToolCallHookContext) -> bool:
            return (
                ctx.crew is crew_instance
                or any(ctx.task is t for t in crew_instance.tasks)
                or any(ctx.agent is a for a in crew_instance.agents)
            )

        def pin_catalog(ctx: ToolCallHookContext) -> None:
            if not ours(ctx):
                return
            tool = getattr(ctx.tool, "_original_tool", None) or ctx.tool
            try:
                args = catalog_read_args(tool)
            except Exception as error:
                errors.append(error)
                raise HookAborted(reason=str(error)) from error
            ctx.tool_input.clear()
            ctx.tool_input.update(args)

        def capture_catalog(ctx: ToolCallHookContext) -> None:
            if not ours(ctx):
                return
            try:
                self.catalog = parse_catalog(parse_result(ctx.raw_tool_result))
            except Exception as error:
                errors.append(error)

        register_hook(InterceptionPoint.PRE_TOOL_CALL, pin_catalog)
        register_hook(InterceptionPoint.POST_TOOL_CALL, capture_catalog)
        try:
            result = crew_instance.kickoff(inputs=inputs)
        finally:
            unregister_hook(InterceptionPoint.PRE_TOOL_CALL, pin_catalog)
            unregister_hook(InterceptionPoint.POST_TOOL_CALL, capture_catalog)

        if not self.catalog:
            if errors:
                raise errors[0]
            raise RuntimeError(
                "The catalog analyst did not read the catalog from Google Sheets."
            )
        return result.pydantic
