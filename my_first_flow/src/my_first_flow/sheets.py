"""Google Sheets access through CrewAI AMP integrations."""

import json
from typing import Any

from crewai.tools.tool_failure import ToolFailure
from crewai_tools import CrewaiPlatformTools

from my_first_flow.config import (
    CATALOG_RANGE,
    READ_ACTION,
    TEST_WRITE_RANGE,
    TEST_WRITE_TAB,
    WRITE_ACTION,
    spreadsheet_id,
)
from my_first_flow.models import Perfume

CATALOG_COLUMNS = ["sku", "name", "brand", "family", "notes", "price", "stock"]


def _normalize(name: str) -> str:
    return name.replace("_", "").lower()


def resolve_action(selector: str) -> Any:
    """Load exactly one AMP action from the live listing."""
    action = selector.split("/", 1)[1]
    tools = CrewaiPlatformTools(apps=[selector])
    exact = [t for t in tools if _normalize(t._tool_info.action) == _normalize(action)]
    if len(exact) == 1:
        return exact[0]
    if len(tools) == 1:
        return tools[0]
    found = ", ".join(t.name for t in tools) or "none"
    raise RuntimeError(
        f"{selector} did not resolve to one AMP action (found: {found})."
    )


def action_args(tool: Any, **values: Any) -> dict[str, Any]:
    """Map arguments onto the parameter names the live action declares."""
    params = (tool._tool_info.parameters or {}).get("properties", {})
    by_name = {_normalize(p): p for p in params}
    args: dict[str, Any] = {}
    for key, value in values.items():
        target = by_name.get(_normalize(key))
        if target is None:
            if key in ("valueInputOption", "insertDataOption"):
                continue
            raise RuntimeError(
                f"{tool.name} has no '{key}' parameter (has: {', '.join(params)})."
            )
        args[target] = value
    return args


def parse_result(result: Any) -> dict[str, Any]:
    if isinstance(result, ToolFailure):
        raise RuntimeError(result.message)
    data = json.loads(result) if isinstance(result, str) else result
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected Google Sheets response: {data!r}")
    if data.get("successful") is False or data.get("error"):
        raise RuntimeError(f"Google Sheets error: {data.get('error') or data}")
    return data


def _find(data: Any, key: str) -> Any:
    if isinstance(data, dict):
        for k, v in data.items():
            if _normalize(k) == _normalize(key):
                return v
        for v in data.values():
            found = _find(v, key)
            if found is not None:
                return found
    return None


def call_action(selector: str, **values: Any) -> dict[str, Any]:
    tool = resolve_action(selector)
    return parse_result(tool.run(**action_args(tool, **values)))


def catalog_read_args(tool: Any) -> dict[str, Any]:
    return action_args(tool, spreadsheetId=spreadsheet_id(), range=CATALOG_RANGE)


def _number(value: Any) -> float:
    cleaned = "".join(c for c in str(value) if c.isdigit() or c in ".-")
    return float(cleaned)


def parse_catalog(data: dict[str, Any]) -> list[Perfume]:
    rows = _find(data, "values") or []
    if not rows:
        raise RuntimeError(f"The catalog range {CATALOG_RANGE} is empty.")
    header = [str(h).strip().lower() for h in rows[0]]
    missing = [c for c in CATALOG_COLUMNS if c not in header]
    if missing:
        raise RuntimeError(f"Catalog is missing columns: {', '.join(missing)}")
    catalog: list[Perfume] = []
    for row in rows[1:]:
        cells = dict(zip(header, row))
        sku = str(cells.get("sku", "")).strip()
        if not sku:
            continue
        catalog.append(
            Perfume(
                sku=sku,
                name=str(cells.get("name", "")).strip(),
                brand=str(cells.get("brand", "")).strip(),
                family=str(cells.get("family", "")).strip(),
                notes=str(cells.get("notes", "")).strip(),
                price=_number(cells.get("price", 0)),
                stock=int(_number(cells.get("stock", 0) or 0)),
            )
        )
    if not catalog:
        raise RuntimeError("The catalog has no perfumes.")
    return catalog


def _cell(value: Any) -> Any:
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def append_test_rows(rows: list[list[Any]]) -> list[str]:
    """Append rows to the test tab and return the IDs of what was written."""
    safe_rows = [[_cell(v) for v in row] for row in rows]
    data = call_action(
        WRITE_ACTION,
        spreadsheetId=spreadsheet_id(),
        range=TEST_WRITE_RANGE,
        values=safe_rows,
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
    )
    written = _find(data, "updatedRange")
    if not written:
        return []
    written = str(written)
    if written.split("!", 1)[0].strip("'") != TEST_WRITE_TAB:
        raise RuntimeError(f"Write landed outside {TEST_WRITE_TAB}: {written}")
    return [written]


def check_connection() -> None:
    """Prove the Google Sheets connection with one read-only call."""
    read_tool = resolve_action(READ_ACTION)
    write_tool = resolve_action(WRITE_ACTION)
    print(f"Live actions: {read_tool.name}, {write_tool.name}")
    catalog = parse_catalog(parse_result(read_tool.run(**catalog_read_args(read_tool))))
    print(
        f"Google Sheets connection works: read {len(catalog)} perfumes from {CATALOG_RANGE}."
    )
