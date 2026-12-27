"""Runtime configuration read from the environment (`.env` locally)."""

import os

from crewai import LLM
from dotenv import load_dotenv

load_dotenv()

LLM_TIMEOUT_SECONDS = 120.0

CATALOG_RANGE = "Catalog!A1:G500"
# Every write goes to this dedicated test tab.
TEST_WRITE_TAB = "Test_Recommendations"
TEST_WRITE_RANGE = f"{TEST_WRITE_TAB}!A1:H"

READ_ACTION = "google_sheets/get_values"
WRITE_ACTION = "google_sheets/append_values"


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith("<"):
        raise RuntimeError(f"Set {name} in .env (see .env.example).")
    return value


def spreadsheet_id() -> str:
    return require_env("PERFUME_SPREADSHEET_ID")


def build_llm(agent_name: str) -> LLM:
    """Build an agent's LLM from `<AGENT>_MODEL` or `MODEL`, with a request timeout."""
    override = os.getenv(f"{agent_name.upper()}_MODEL", "").strip()
    model = override or require_env("MODEL")
    return LLM(model=model, timeout=LLM_TIMEOUT_SECONDS, max_retries=2)
