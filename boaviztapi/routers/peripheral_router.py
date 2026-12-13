from typing import List
from fastapi import APIRouter, Query, Body, Request

from boaviztapi.models.impact import Criteria
from boaviztapi.routers.openapi_doc.responses import IMPACT_RESPONSE, NOT_FOUND
from boaviztapi import config
from boaviztapi.routers.params import Duration
from boaviztapi.dto.device.user_terminal import (
    Monitor,
    UsbStick,
    ExternalSSD,
    ExternalHDD,
    VrController,
)
from boaviztapi.routers.openapi_doc.descriptions import (
    all_archetype_user_terminals,
    all_peripheral_categories,
    get_archetype_config_desc,
    peripheral_description,
)
from boaviztapi.routers.openapi_doc.examples import end_user_terminal
from boaviztapi.routers.terminal_router import (
    user_terminal_impact,
    get_all_archetype_name,
    get_archetype_config,
)

peripheral_router = APIRouter(prefix="/v1/peripheral", tags=["peripheral"])


@peripheral_router.get(
    "/all", description=all_peripheral_categories, response_model=dict[str, str]
)
async def peripheral_get_all_categories(request: Request):
    return {
        name: request.url_for(f"{name}_impact_from_model").path
        for name in (
            "monitor",
            "usb_stick",
            "external_ssd",
            "external_hdd",
            "vr_controller",
        )
    }


@peripheral_router.get(
    "/monitor/archetypes",
    description=all_archetype_user_terminals,
    response_model=list[str],
)
async def monitor_get_all_archetype_name():
    return get_all_archetype_name("monitor")


@peripheral_router.get(
    "/monitor/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def monitor_get_archetype_config(
    archetype: str = Query(examples=[config.default_monitor]),
):
    return get_archetype_config(archetype, "monitor")


@peripheral_router.post(
    "/monitor",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def monitor_impact_from_configuration(
    monitor: Monitor = Body(..., examples=[end_user_terminal]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_monitor,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=monitor,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="monitor",
    )


@peripheral_router.get(
    "/monitor",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def monitor_impact_from_model(
    archetype: str = config.default_monitor,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=Monitor(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="monitor",
    )


@peripheral_router.get(
    "/usb_stick/archetypes",
    description=all_archetype_user_terminals,
    response_model=list[str],
)
async def usb_stick_get_all_archetype_name():
    return get_all_archetype_name("usb_stick")


@peripheral_router.get(
    "/usb_stick/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def usb_stick_get_archetype_config(
    archetype: str = Query(examples=[config.default_usb_stick]),
):
    return get_archetype_config(archetype, "usb_stick")


@peripheral_router.post(
    "/usb_stick",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def usb_stick_impact_from_configuration(
    usb_stick: UsbStick = Body(..., examples=[end_user_terminal]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_usb_stick,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=usb_stick,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="usb_stick",
    )


@peripheral_router.get(
    "/usb_stick",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def usb_stick_impact_from_model(
    archetype: str = config.default_usb_stick,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=UsbStick(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="usb_stick",
    )


@peripheral_router.get(
    "/external_ssd/archetypes",
    description=all_archetype_user_terminals,
    response_model=list[str],
)
async def external_ssd_get_all_archetype_name():
    return get_all_archetype_name("external_ssd")


@peripheral_router.get(
    "/external_ssd/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def external_ssd_get_archetype_config(
    archetype: str = Query(examples=[config.default_external_ssd]),
):
    return get_archetype_config(archetype, "external_ssd")


@peripheral_router.post(
    "/external_ssd",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def external_ssd_impact_from_configuration(
    external_ssd: ExternalSSD = Body(..., examples=[end_user_terminal]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_external_ssd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=external_ssd,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="external_ssd",
    )


@peripheral_router.get(
    "/external_ssd",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def external_ssd_impact_from_model(
    archetype: str = config.default_external_ssd,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=ExternalSSD(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="external_ssd",
    )


@peripheral_router.get(
    "/external_hdd/archetypes",
    description=all_archetype_user_terminals,
    response_model=list[str],
)
async def external_hdd_get_all_archetype_name():
    return get_all_archetype_name("external_hdd")


@peripheral_router.get(
    "/external_hdd/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def external_hdd_get_archetype_config(
    archetype: str = Query(examples=[config.default_external_hdd]),
):
    return get_archetype_config(archetype, "external_hdd")


@peripheral_router.post(
    "/external_hdd",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def external_hdd_impact_from_configuration(
    external_hdd: ExternalHDD = Body(..., examples=[end_user_terminal]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_external_hdd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=external_hdd,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="external_hdd",
    )


@peripheral_router.get(
    "/external_hdd",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def external_hdd_impact_from_model(
    archetype: str = config.default_external_hdd,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=ExternalHDD(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="external_hdd",
    )


@peripheral_router.get(
    "/vr_controller/archetypes",
    description=all_archetype_user_terminals,
    response_model=list[str],
)
async def vr_controller_get_all_archetype_name():
    return get_all_archetype_name("vr_controller")


@peripheral_router.get(
    "/vr_controller/archetype_config",
    description=get_archetype_config_desc,
    responses=NOT_FOUND,
)
async def vr_controller_get_archetype_config(
    archetype: str = Query(examples=[config.default_vr_controller]),
):
    return get_archetype_config(archetype, "vr_controller")


@peripheral_router.post(
    "/vr_controller",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def vr_controller_impact_from_configuration(
    vr_controller: VrController = Body(..., examples=[end_user_terminal]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_vr_controller,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=vr_controller,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="vr_controller",
    )


@peripheral_router.get(
    "/vr_controller",
    description=peripheral_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def vr_controller_impact_from_model(
    archetype: str = config.default_vr_controller,
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    return await user_terminal_impact(
        user_terminal_dto=VrController(),
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        archetype=archetype,
        device_type="vr_controller",
    )
