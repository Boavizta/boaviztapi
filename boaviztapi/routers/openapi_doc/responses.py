from typing import Optional

from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ImpactResponse(BaseModel):
    impacts: dict
    verbose: Optional[dict] = None
    warnings: list[str] = []


class ErrorDetail(BaseModel):
    detail: str


# exclude_unset keeps `verbose` out of the body when it was not computed,
# without stripping the nulls inside `impacts` the way exclude_none would.
IMPACT_RESPONSE = {
    "response_model": ImpactResponse,
    "response_model_exclude_unset": True,
    "response_class": JSONResponse,
}
NOT_FOUND = {404: {"model": ErrorDetail, "description": "Not found"}}


class AmbiguousName(BaseModel):
    """A CPU or GPU name matches several entries equally well: give the full name."""

    detail: str
    candidates: list[str]


# For routes whose CPU or GPU name goes through the fuzzy matcher with unique=True.
# The schema is written out: a "model" here would replace FastAPI's own 422 schema.
AMBIGUOUS_NAME = {
    422: {
        "description": "Validation Error, or a CPU/GPU name matching several entries",
        "content": {
            "application/json": {
                "schema": {
                    "anyOf": [
                        {"$ref": "#/components/schemas/HTTPValidationError"},
                        AmbiguousName.model_json_schema(),
                    ]
                }
            }
        },
    }
}
