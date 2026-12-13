from typing import Optional

from pydantic import Field

from boaviztapi.dto.base_dto import BaseDTO
from boaviztapi.dto.usage import Usage


class ComponentDTO(BaseDTO):
    units: Optional[int] = Field(default=None, ge=0)
    usage: Optional[Usage] = Usage()
