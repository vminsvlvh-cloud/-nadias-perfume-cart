import json
import math
import sys
from typing import Any

from crewai.flow import Flow, listen, start
from crewai.flow.runtime import FlowState
from pydantic import BaseModel, Field

from my_first_flow.config import (
    CATALOG_RANGE,
    READ_ACTION,
    WRITE_ACTION,
    spreadsheet_id,
)
from my_first_flow.crews.catalog_crew.catalog_crew import CatalogCrew
from my_first_flow.crews.recommendation_crew.recommendation_crew import (
    RecommendationCrew,
)
from my_first_flow.models import (
    CustomerProfile,
    Perfume,
    PerfumeRatings,
    Recommendation,
)
from my_first_flow.rules import affordable, rank
from my_first_flow.sheets import append_test_rows, resolve_action

TEST_INPUTS = {
    "preferences": "أحب العود والعنبر، ولا أحب الروائح الحلوة جدًا",
    "budget": 400,
    "occasion": "evening",
    "max_results": 3,
    "language": "ar",
}


class PerfumeState(BaseModel):
    preferences: str = Field(
        description="The customer's scent preferences and dislikes"
    )
    budget: float = Field(
        description="Maximum price for one perfume, in the catalog's currency"
    )
    occasion: str = Field(default="daily", description="Occasion the perfume is for")
    max_results: int = Field(
        default=3, description="Number of perfumes to recommend (1-10)"
    )
    language: str = Field(
        default="ar", description="Language of the recommendation text"
    )

    catalog: list[Perfume] = []
    candidates: list[Perfume] = []
    profile: CustomerProfile | None = None
    ratings: PerfumeRatings | None = None
    recommendations: list[Recommendation] = []
    written_ids: list[str] = []


class _PerfumeStateWithId(FlowState, PerfumeState):
    pass


class PerfumeFlow(Flow[PerfumeState]):
    def _create_initial_state(self):
        # Required inputs have no default, so build an unvalidated placeholder
        # that kickoff(inputs=...) replaces with a validated state.
        return _PerfumeStateWithId.model_construct()

    @start()
    def validate_inputs(self):
        state = type(self.state).model_validate(self.state.model_dump())
        if not state.preferences.strip():
            raise ValueError("preferences must not be empty")
        if not math.isfinite(state.budget) or state.budget <= 0:
            raise ValueError("budget must be a positive number")
        if not 1 <= state.max_results <= 10:
            raise ValueError("max_results must be between 1 and 10")
        self._state = state
        spreadsheet_id()
        resolve_action(READ_ACTION)
        resolve_action(WRITE_ACTION)

    @listen(validate_inputs)
    def profile_customer(self):
        catalog_crew = CatalogCrew(preferences=self.state.preferences)
        self.state.profile = catalog_crew.run(
            {
                "spreadsheet_id": spreadsheet_id(),
                "catalog_range": CATALOG_RANGE,
                "preferences": self.state.preferences,
                "occasion": self.state.occasion,
                "language": self.state.language,
            }
        )
        self.state.catalog = catalog_crew.catalog

    @listen(profile_customer)
    def select_candidates(self):
        self.state.candidates = affordable(self.state.catalog, self.state.budget)
        if not self.state.candidates:
            raise ValueError(f"No perfume in stock costs {self.state.budget} or less.")

    @listen(select_candidates)
    def rate_candidates(self):
        candidates = [
            p.model_dump(include={"sku", "name", "brand", "family", "notes"})
            for p in self.state.candidates
        ]
        result = (
            RecommendationCrew(candidates=self.state.candidates)
            .crew()
            .kickoff(
                inputs={
                    "profile": self.state.profile.model_dump_json(),
                    "candidates": json.dumps(candidates, ensure_ascii=False),
                    "occasion": self.state.occasion,
                    "language": self.state.language,
                }
            )
        )
        self.state.ratings = result.pydantic

    @listen(rate_candidates)
    def rank_recommendations(self):
        self.state.recommendations = rank(
            self.state.ratings,
            self.state.candidates,
            self.state.budget,
            self.state.max_results,
        )

    @listen(rank_recommendations)
    def log_recommendations(self) -> list[str]:
        rows = [
            [
                self.state.id,
                self.state.preferences,
                self.state.budget,
                r.sku,
                r.name,
                r.price,
                r.score,
                r.reason,
            ]
            for r in self.state.recommendations
        ]
        self.state.written_ids = append_test_rows(rows)
        return self.state.written_ids

    @listen(log_recommendations)
    def build_result(self, written_ids: list[str]) -> dict[str, Any]:
        if not written_ids or not all(written_ids):
            raise RuntimeError("Logging the recommendations returned no write ID.")
        return {
            "budget": self.state.budget,
            "occasion": self.state.occasion,
            "language": self.state.language,
            "profile": self.state.profile.model_dump(),
            "recommendations": [r.model_dump() for r in self.state.recommendations],
            "written_ids": written_ids,
        }


def kickoff():
    inputs = json.loads(sys.argv[1]) if len(sys.argv) > 1 else TEST_INPUTS
    result = PerfumeFlow().kickoff(inputs=inputs)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def plot():
    print(PerfumeFlow().plot("perfume_flow.html", show=False))


def run_with_trigger():
    if len(sys.argv) < 2:
        raise ValueError("Provide a JSON payload with the flow inputs.")
    payload = json.loads(sys.argv[1])
    inputs = {k: payload[k] for k in TEST_INPUTS if k in payload}
    result = PerfumeFlow().kickoff(inputs=inputs)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    kickoff()
