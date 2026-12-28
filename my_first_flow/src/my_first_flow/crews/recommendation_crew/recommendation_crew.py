from typing import Any

from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task

from my_first_flow.config import build_llm
from my_first_flow.converter import RepairingConverter
from my_first_flow.models import Perfume, PerfumeRatings
from my_first_flow.rules import ratings_guardrail


@CrewBase
class RecommendationCrew:
    """Rates candidate perfumes and reviews the ratings."""

    agents: list[BaseAgent]
    tasks: list[Task]

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self, candidates: list[Perfume], llm: Any = None) -> None:
        self.candidates = candidates
        self.llm = llm

    @agent
    def perfume_advisor(self) -> Agent:
        return Agent(
            config=self.agents_config["perfume_advisor"],  # type: ignore[index]
            llm=self.llm or build_llm("perfume_advisor"),
        )

    @agent
    def recommendation_reviewer(self) -> Agent:
        return Agent(
            config=self.agents_config["recommendation_reviewer"],  # type: ignore[index]
            llm=self.llm or build_llm("recommendation_reviewer"),
        )

    def _ratings_task(self, name: str) -> Task:
        return Task(
            config=self.tasks_config[name],  # type: ignore[index]
            output_pydantic=PerfumeRatings,
            converter_cls=RepairingConverter,
            guardrail=ratings_guardrail(self.candidates),
        )

    @task
    def rate_perfumes(self) -> Task:
        return self._ratings_task("rate_perfumes")

    @task
    def review_ratings(self) -> Task:
        return self._ratings_task("review_ratings")

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            cache=False,
            verbose=True,
        )
