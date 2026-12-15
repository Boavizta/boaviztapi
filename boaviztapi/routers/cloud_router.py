from typing import List, Optional

from fastapi import APIRouter, Query, Body, HTTPException

from boaviztapi.models.impact import Criteria
from boaviztapi.routers.openapi_doc.responses import IMPACT_RESPONSE, NOT_FOUND
from boaviztapi import config
from boaviztapi.routers.params import Duration
from boaviztapi.dto.device import Cloud
from boaviztapi.dto.device.device import mapper_cloud_instance
from boaviztapi.models.services.cloud_instance import ServiceCloudInstance
from boaviztapi.routers.openapi_doc.descriptions import (
    cloud_provider_description,
    all_default_cloud_instances,
    all_default_cloud_providers,
    get_instance_config,
)
from boaviztapi.routers.openapi_doc.examples import cloud_example
from boaviztapi.data.archetype import (
    fuzzy_get_cloud_instance_archetype,
    get_cloud_provider_csv,
    get_device_archetype_lst,
    list_cloud_providers,
)
from boaviztapi.compute.impacts_computation import compute_impacts
from boaviztapi.compute.verbose import verbose_cloud

cloud_router = APIRouter(prefix="/v1/cloud", tags=["cloud"])


def resolve_instance_archetype(
    instance_type: str, provider: str
) -> tuple[dict, str | None]:
    """
    Returns (archetype, substitution_warning_or_None).
    Raises HTTPException 404 if no match is found even after fuzzy lookup.
    """
    arch, matched = fuzzy_get_cloud_instance_archetype(instance_type, provider)
    if not arch:
        raise HTTPException(
            status_code=404, detail=f"{instance_type} at {provider} not found"
        )
    warning = None
    if matched != instance_type:
        warning = (
            f"Instance '{instance_type}' not found; "
            f"using closest match '{matched}' (fuzzy match)"
        )
    return arch, warning


@cloud_router.get(
    "/instance/instance_config", description=get_instance_config, responses=NOT_FOUND
)
async def get_archetype_config(
    provider: str = Query(
        config.default_cloud_provider, examples=[config.default_cloud_provider]
    ),
    instance_type: str = Query(
        config.default_cloud_instance, examples=[config.default_cloud_instance]
    ),
):
    result, _ = resolve_instance_archetype(instance_type, provider)
    return result


@cloud_router.post(
    "/instance",
    description=cloud_provider_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def instance_cloud_impact_from_configuration(
    cloud_instance: Cloud = Body(..., examples=[cloud_example]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    instance_archetype, warning = resolve_instance_archetype(
        cloud_instance.instance_type, cloud_instance.provider
    )
    instance_model = mapper_cloud_instance(cloud_instance, archetype=instance_archetype)

    return await cloud_instance_impact(
        cloud_instance=instance_model,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        warning=warning,
    )


@cloud_router.get(
    "/instance",
    description=cloud_provider_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def instance_cloud_impact_from_model(
    provider: str = Query(
        config.default_cloud_provider, examples=[config.default_cloud_provider]
    ),
    instance_type: str = Query(
        config.default_cloud_instance, examples=[config.default_cloud_instance]
    ),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    cloud_instance = Cloud(provider=provider, instance_type=instance_type)
    cloud_instance.usage = {}
    instance_archetype, warning = resolve_instance_archetype(instance_type, provider)
    instance_model = mapper_cloud_instance(cloud_instance, archetype=instance_archetype)

    return await cloud_instance_impact(
        cloud_instance=instance_model,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
        warning=warning,
    )


@cloud_router.get(
    "/instance/all_instances",
    description=all_default_cloud_instances,
    responses=NOT_FOUND,
    response_model=list[str],
)
async def server_get_all_archetype_name(provider: str = Query(examples=["aws"])):
    csv_path = get_cloud_provider_csv(provider)
    if not csv_path:
        raise HTTPException(
            status_code=404,
            detail=f"No available data for this cloud provider ({provider})",
        )
    return get_device_archetype_lst(csv_path)


@cloud_router.get(
    "/instance/all_providers",
    description=all_default_cloud_providers,
    response_model=list[str],
)
async def server_get_all_provider_name():
    return list_cloud_providers()


async def cloud_instance_impact(
    cloud_instance: ServiceCloudInstance,
    verbose: bool,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
    warning: Optional[str] = None,
) -> dict:
    if duration is None:
        duration = cloud_instance.platform.usage.hours_life_time.value

    impacts = compute_impacts(
        model=cloud_instance, selected_criteria=criteria, duration=duration
    )

    result: dict = {"impacts": impacts}
    if verbose:
        result["verbose"] = verbose_cloud(
            cloud_instance, selected_criteria=criteria, duration=duration
        )
    result["warnings"] = [warning] if warning else []
    return result
