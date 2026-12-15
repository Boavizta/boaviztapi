import os
from typing import List

from fastapi import APIRouter, Body, HTTPException, Query

from boaviztapi.models.impact import Criteria
from boaviztapi.routers.openapi_doc.responses import (
    IMPACT_RESPONSE,
    NOT_FOUND,
    AMBIGUOUS_NAME,
)
from boaviztapi import config, data_dir
from boaviztapi.routers.params import Duration
from boaviztapi.dto.device import Server
from boaviztapi.dto.device.device import mapper_server
from boaviztapi.models.device import Device
from boaviztapi.models.device.server import DeviceServer
from boaviztapi.routers.openapi_doc.descriptions import (
    server_impact_by_model_description,
    server_impact_by_config_description,
    all_archetype_servers,
    get_archetype_config_desc,
)
from boaviztapi.routers.openapi_doc.examples import (
    server_configuration_examples_openapi,
)
from boaviztapi.data.archetype import get_server_archetype, get_device_archetype_lst
from boaviztapi.compute.verbose import verbose_device
from boaviztapi.compute.impacts_computation import compute_impacts

server_router = APIRouter(prefix="/v1/server", tags=["server"])


@server_router.get(
    "/archetypes", description=all_archetype_servers, response_model=list[str]
)
async def server_get_all_archetype_name():
    return get_device_archetype_lst(os.path.join(data_dir, "archetypes/server.csv"))


@server_router.get(
    "/archetype_config", description=get_archetype_config_desc, responses=NOT_FOUND
)
async def get_archetype_config(
    archetype: str = Query(examples=[config.default_server]),
):
    result = get_server_archetype(archetype)
    if not result:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")
    return result


@server_router.get(
    "/",
    description=server_impact_by_model_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def server_impact_from_model(
    archetype: str = config.default_server,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_server_archetype(archetype)

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    model_server = DeviceServer(archetype=archetype_config)

    return await server_impact(
        device=model_server, verbose=verbose, duration=duration, criteria=criteria
    )


@server_router.post(
    "/",
    description=server_impact_by_config_description,
    responses={**NOT_FOUND, **AMBIGUOUS_NAME},
    **IMPACT_RESPONSE,
)
async def server_impact_from_configuration(
    server: Server = Body(..., openapi_examples=server_configuration_examples_openapi),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_server,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_server_archetype(archetype)

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    completed_server = mapper_server(server, archetype=archetype_config)

    return await server_impact(
        device=completed_server, verbose=verbose, duration=duration, criteria=criteria
    )


async def server_impact(
    device: Device,
    verbose: bool,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
) -> dict:
    if duration is None:
        duration = device.usage.hours_life_time.value

    impacts = compute_impacts(
        model=device, selected_criteria=criteria, duration=duration
    )

    if verbose:
        return {
            "impacts": impacts,
            "verbose": verbose_device(
                device, selected_criteria=criteria, duration=duration
            ),
            "warnings": [],
        }
    return {"impacts": impacts, "warnings": []}
