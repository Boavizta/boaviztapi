from typing import Annotated, Optional

from fastapi import Query

# None means "the device lifetime" (hours_life_time); a negative duration is rejected with 422.
Duration = Annotated[Optional[float], Query(ge=0)]
