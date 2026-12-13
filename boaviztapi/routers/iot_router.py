import os
from typing import List

import pandas as pd
from fastapi import APIRouter, Body, Query, HTTPException

from boaviztapi.models.impact import Criteria
from boaviztapi.routers.openapi_doc.responses import IMPACT_RESPONSE, NOT_FOUND
from boaviztapi import config, data_dir
from boaviztapi.routers.params import Duration
from boaviztapi.dto.device.iot import IoT, mapper_iot_device
from boaviztapi.data.archetype import get_iot_device_archetype
from boaviztapi.compute.impacts_computation import compute_impacts
from boaviztapi.compute.verbose import verbose_device
from boaviztapi.routers.openapi_doc.descriptions import (
    all_archetype_iot_devices,
    get_archetype_config_desc,
    iot_device_impact_by_config_description,
    iot_device_impact_by_model_description,
)
from boaviztapi.routers.openapi_doc.examples import iot_device

iot = APIRouter(prefix="/v1/iot", tags=["iot"])


@iot.get(
    "/iot_device/archetypes",
    description=all_archetype_iot_devices,
    response_model=list[str],
)
async def iot_device_get_all_archetype_name():
    df = pd.read_csv(os.path.join(data_dir, "archetypes/iot_device.csv"))
    return df["id"].tolist()


@iot.get(
    "/iot_device/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def get_archetype_config(
    archetype: str = Query(examples=[config.default_iot_device]),
):
    archetype_config = get_iot_device_archetype(archetype)
    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")
    return archetype_config


@iot.post(
    "/iot_device",
    description=iot_device_impact_by_config_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def iot_device_impact_from_configuration(
    iot: IoT = Body(..., examples=[iot_device]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_iot_device,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await device_iot_impact(
        iot_dto=iot,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
    )


@iot.get(
    "/iot_device",
    description=iot_device_impact_by_model_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def iot_device_impact_from_model(
    archetype: str = config.default_iot_device,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await device_iot_impact(
        iot_dto=IoT(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
    )


async def device_iot_impact(
    iot_dto: IoT,
    archetype: str,
    verbose: bool,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
) -> dict:
    archetype_config = get_iot_device_archetype(archetype)

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    device = mapper_iot_device(iot_dto, archetype=archetype_config)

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
