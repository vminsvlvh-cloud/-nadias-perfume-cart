import json

import crewai_tools
import pytest
from crewai_tools.tools.crewai_platform_tools.crewai_platform_action_tool import (
    CrewAIPlatformActionTool,
)
from crewai_tools.tools.crewai_platform_tools.integrations_client import (
    ToolExecutionSuccess,
    ToolInfo,
)
from stub_llm import StubLLM, tool_call

from my_first_flow import config, main, sheets
from my_first_flow.converter import RepairingConverter
from my_first_flow.crews.catalog_crew import catalog_crew
from my_first_flow.crews.recommendation_crew import recommendation_crew
from my_first_flow.models import PerfumeRatings

CATALOG = [
    ["sku", "name", "brand", "family", "notes", "price", "stock"],
    ["P1", "Oud Night", "Nadia", "woody", "oud, amber", "350", "4"],
    ["P2", "Rose Dawn", "Nadia", "floral", "rose, musk", "200", "2"],
    ["P3", "Royal Oud", "Nadia", "woody", "oud", "900", "5"],
    ["P4", "Sold Out", "Nadia", "woody", "oud", "100", "0"],
]


class FakeSheets:
    def __init__(self, written="Test_Recommendations!A2:H3"):
        self.calls = []
        self.written = written

    def execute_action(self, info, args):
        self.calls.append((info.action, args))
        if info.action == "get_values":
            return ToolExecutionSuccess(output={"values": CATALOG})
        updates = {"updatedRange": self.written} if self.written else {}
        return ToolExecutionSuccess(output={"updates": updates})

    def tools(self, apps):
        result = []
        for selector in apps:
            app, action = selector.split("/")
            props = {"spreadsheetId": {"type": "string"}, "range": {"type": "string"}}
            if action == "append_values":
                props["values"] = {
                    "type": "array",
                    "items": {"type": "array", "items": {}},
                }
            info = ToolInfo(
                app=app,
                action=action,
                connection_id=None,
                description=action,
                parameters={
                    "type": "object",
                    "properties": props,
                    "required": ["spreadsheetId", "range"],
                },
            )
            result.append(CrewAIPlatformActionTool(info, client=self))
        return result


def wire(monkeypatch, fake):
    ratings = {
        "ratings": [
            {
                "sku": "P1",
                "scent_match": 14,
                "occasion_match": 8,
                "reason": "oud and amber",
            },
            {
                "sku": "P3",
                "scent_match": 10,
                "occasion_match": 10,
                "reason": "too expensive",
            },
            {"sku": "P2", "scent_match": 3, "occasion_match": 4, "reason": "rose"},
        ]
    }
    llm = StubLLM(
        responses=[
            tool_call(
                "google_sheets_get_values", {"spreadsheetId": "other", "range": "X!A1"}
            ),
            json.dumps(
                {
                    "preferred_families": ["woody"],
                    "preferred_notes": ["oud"],
                    "summary": "likes oud",
                }
            ),
            ratings,
            ratings,
        ]
    )
    monkeypatch.setattr(sheets, "CrewaiPlatformTools", fake.tools)
    monkeypatch.setattr(crewai_tools, "CrewaiPlatformTools", fake.tools)
    monkeypatch.setattr(catalog_crew, "build_llm", lambda name: llm)
    monkeypatch.setattr(recommendation_crew, "build_llm", lambda name: llm)
    return llm


def test_flow_end_to_end(monkeypatch):
    fake = FakeSheets()
    wire(monkeypatch, fake)
    result = main.PerfumeFlow(tracing=False).kickoff(inputs=main.TEST_INPUTS)

    assert [r["sku"] for r in result["recommendations"]] == ["P1", "P2"]
    assert result["recommendations"][0]["score"] == 9.4
    assert result["recommendations"][0]["remaining_budget"] == 50
    assert result["written_ids"] == ["Test_Recommendations!A2:H3"]
    read, write = fake.calls
    assert read[1]["spreadsheetId"] == "sheet-123"
    assert read[1]["range"] == config.CATALOG_RANGE
    assert write[1]["range"] == config.TEST_WRITE_RANGE


def test_missing_write_id_raises(monkeypatch):
    wire(monkeypatch, FakeSheets(written=None))
    with pytest.raises(RuntimeError, match="no write ID"):
        main.PerfumeFlow(tracing=False).kickoff(inputs=main.TEST_INPUTS)


def test_required_inputs():
    fields = main.PerfumeState.model_fields
    assert fields["preferences"].is_required() and fields["budget"].is_required()
    assert fields["catalog"].description is None
    with pytest.raises(ValueError):
        main.PerfumeFlow(tracing=False).kickoff(inputs={"budget": 100})


def test_converter_repairs_bad_json():
    text = "Here: {'ratings': [{'sku': 'P1', 'scent_match': '7.0', 'reason': 'x',}]"
    out = RepairingConverter(
        text=text, llm=StubLLM(), model=PerfumeRatings, instructions=""
    ).to_pydantic()
    assert out.ratings[0].sku == "P1"
    assert out.ratings[0].scent_match == 7
    empty = RepairingConverter(
        text="no data",
        llm=StubLLM(default_response="nope"),
        model=PerfumeRatings,
        instructions="",
    ).to_pydantic()
    assert empty.ratings == []


def test_llm_has_timeout(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    assert config.build_llm("perfume_advisor").timeout == config.LLM_TIMEOUT_SECONDS
