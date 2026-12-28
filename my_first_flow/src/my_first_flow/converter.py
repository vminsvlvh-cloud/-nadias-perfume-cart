"""An output converter that repairs malformed JSON."""

from typing import Any, get_args, get_origin

import json_repair
from crewai.hooks import HookAborted
from crewai.utilities.converter import Converter
from pydantic import BaseModel, ValidationError


def _repair(text: Any, model: type[BaseModel]) -> BaseModel | None:
    if isinstance(text, BaseModel):
        text = text.model_dump()
    data = text if isinstance(text, (dict, list)) else json_repair.loads(str(text))
    if isinstance(data, list):
        list_fields = [
            n for n, f in model.model_fields.items() if get_origin(f.annotation) is list
        ]
        if len(list_fields) != 1:
            return None
        data = {list_fields[0]: data}
    if not isinstance(data, dict) or not data:
        return None
    try:
        return model.model_validate(data)
    except ValidationError:
        return _salvage(data, model)


def _salvage(data: dict[str, Any], model: type[BaseModel]) -> BaseModel:
    """Keep every field that validates and fall back to defaults for the rest."""
    kept: dict[str, Any] = {}
    for name, field in model.model_fields.items():
        if name not in data:
            continue
        value = data[name]
        args = get_args(field.annotation)
        if get_origin(field.annotation) is list and args and isinstance(value, list):
            item_type = args[0]
            if isinstance(item_type, type) and issubclass(item_type, BaseModel):
                value = [_salvage(v, item_type) for v in value if isinstance(v, dict)]
        if field.annotation is int and isinstance(value, (int, float, str)):
            try:
                value = round(float(value))
            except ValueError:
                continue
        try:
            model.model_validate({name: value})
        except ValidationError:
            continue
        kept[name] = value
    return model.model_validate(kept)


class RepairingConverter(Converter):
    """Parse locally with JSON repair, ask the LLM only when that fails, and never raise."""

    def _coerce_response_to_pydantic(self, response: Any) -> BaseModel:
        if isinstance(response, self.model):
            return response
        repaired = _repair(response, self.model)
        if repaired is None:
            raise ValueError("No JSON object found in the response")
        return repaired

    def to_pydantic(self, current_attempt: int = 1) -> BaseModel:
        repaired = _repair(self.text, self.model)
        if repaired is not None:
            return repaired
        try:
            return super().to_pydantic(current_attempt)
        except HookAborted:
            raise
        except Exception:
            return self.model()

    async def ato_pydantic(self, current_attempt: int = 1) -> BaseModel:
        repaired = _repair(self.text, self.model)
        if repaired is not None:
            return repaired
        try:
            return await super().ato_pydantic(current_attempt)
        except HookAborted:
            raise
        except Exception:
            return self.model()


def parse_output(output: Any, model: type[BaseModel]) -> BaseModel:
    """Read a task output as `model`, repairing its raw text when needed."""
    if isinstance(getattr(output, "pydantic", None), model):
        return output.pydantic
    return _repair(output.raw, model) or model()
