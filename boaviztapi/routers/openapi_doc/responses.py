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
    # explicit class skips FastAPI's pydantic dump_json path, which would
    # reformat floats (5.165e-05 -> 0.00005165) in the impact bodies.
    "response_class": JSONResponse,
}
NOT_FOUND = {404: {"model": ErrorDetail, "description": "Not found"}}
