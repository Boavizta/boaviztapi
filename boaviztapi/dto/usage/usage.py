from typing import Annotated, Optional, List, Union

from pydantic import Field

from boaviztapi import config
from boaviztapi.dto import BaseDTO
from boaviztapi.models.boattribute import Status
from boaviztapi.models.usage import ModelUsage, ModelUsageServer, ModelUsageCloud
from boaviztapi.data.archetype import (
    get_cloud_instance_archetype,
    get_server_archetype,
    get_cloud_region_mapping,
)
from boaviztapi.data.factor_provider import get_available_countries


class WorkloadTime(BaseDTO):
    time_percentage: float = Field(default=None, ge=0)
    load_percentage: float = Field(default=None, ge=0)


class ElecFactors(BaseDTO):
    gwp: Optional[float] = None
    adp: Optional[float] = None
    pe: Optional[float] = None
    gwppb: Optional[float] = None
    gwppf: Optional[float] = None
    gwpplu: Optional[float] = None
    ir: Optional[float] = None
    lu: Optional[float] = None
    odp: Optional[float] = None
    pm: Optional[float] = None
    pocp: Optional[float] = None
    wu: Optional[float] = None
    mips: Optional[float] = None
    adpe: Optional[float] = None
    adpf: Optional[float] = None
    ap: Optional[float] = None
    ctue: Optional[float] = None
    ctuh_c: Optional[float] = None
    ctuh_nc: Optional[float] = None
    epf: Optional[float] = None
    epm: Optional[float] = None
    ept: Optional[float] = None


class Usage(BaseDTO):
    use_time_ratio: Optional[float] = Field(default=None, ge=0, le=1)

    hours_life_time: Optional[float] = Field(default=None, gt=0)

    avg_power: Optional[float] = Field(default=None, ge=0)
    time_workload: Optional[
        Union[Annotated[float, Field(ge=0)], List[WorkloadTime]]
    ] = None

    usage_location: Optional[str] = None
    elec_factors: Optional[ElecFactors] = ElecFactors()


class UsageStorage(Usage):
    storage: Annotated[float, Field(ge=0, description="Stored data in GB")]
    hours_electrical_consumption: Annotated[
        Optional[float],
        Field(
            ge=0,
            le=24,
            description="Hours per day the disk is powered on (use_time_ratio = hours / 24)",
        ),
    ] = None
    avg_power: Annotated[
        Optional[float],
        Field(
            ge=0,
            description="Power in W of the whole reference disk, scaled by the allocation",
        ),
    ] = None


class UsageServer(Usage):
    other_consumption_ratio: Optional[float] = Field(default=None, ge=0)
    # Load of the GPUs in %, 65% by default (see gpu_usage_archetype)
    gpu_time_workload: Optional[float] = Field(default=None, ge=0, le=100)


class UsageCloud(UsageServer):
    instance_per_server: Optional[int] = Field(default=None, ge=0)
    region: Optional[str] = None


def _reset_usage_dto_if_matches_config_defaults(usage_dto: Usage):
    """Reset usage_dto fields to None if they match the config default values."""
    if (
        usage_dto.usage_location
        and usage_dto.usage_location.strip().upper() == config.default_location.upper()
    ):
        usage_dto.usage_location = None


def mapper_usage(usage_dto: Usage, archetype=None) -> ModelUsage:
    usage_model = ModelUsage(archetype=archetype)
    _reset_usage_dto_if_matches_config_defaults(usage_dto)

    for elec_factor in usage_dto.elec_factors.__dict__.keys():
        if usage_dto.elec_factors.__dict__[elec_factor] is not None:
            usage_model.elec_factors.get(elec_factor).set_input(
                usage_dto.elec_factors.__dict__[elec_factor]
            )

    if usage_dto.time_workload is not None:
        usage_model.time_workload.value = usage_dto.time_workload
        usage_model.time_workload.min = usage_dto.time_workload
        usage_model.time_workload.max = usage_dto.time_workload

        if type(usage_dto.time_workload) is float:
            usage_model.time_workload.unit = "%"
        else:
            usage_model.time_workload.unit = "(time_percentage:%, load_percentage: %)"
        usage_model.time_workload.status = Status.INPUT

    if usage_dto.avg_power is not None:
        usage_model.avg_power.set_input(usage_dto.avg_power)

    if usage_dto.hours_life_time is not None:
        usage_model.hours_life_time.set_input(usage_dto.hours_life_time)

    if usage_dto.use_time_ratio is not None:
        usage_model.use_time_ratio.set_input(usage_dto.use_time_ratio)

    if usage_dto.usage_location is not None:
        if usage_dto.usage_location in get_available_countries(reverse=True):
            usage_model.usage_location.set_input(usage_dto.usage_location)
        else:
            usage_model.usage_location.set_changed(usage_model.usage_location.default)
            usage_model.usage_location.add_warning(
                "Location not found. Default value used."
            )

    return usage_model


def mapper_usage_server(
    usage_dto: UsageServer,
    archetype=get_server_archetype(config.default_server).get("USAGE"),
) -> ModelUsageServer:
    usage_model_server = ModelUsageServer(archetype=archetype)
    _reset_usage_dto_if_matches_config_defaults(usage_dto)

    for elec_factor in usage_dto.elec_factors.__dict__.keys():
        if usage_dto.elec_factors.__dict__[elec_factor] is not None:
            usage_model_server.elec_factors.get(elec_factor).set_input(
                usage_dto.elec_factors.__dict__[elec_factor]
            )

    if usage_dto.avg_power is not None:
        usage_model_server.avg_power.set_input(usage_dto.avg_power)

    if usage_dto.hours_life_time is not None:
        usage_model_server.hours_life_time.set_input(usage_dto.hours_life_time)

    if usage_dto.use_time_ratio is not None:
        usage_model_server.use_time_ratio.set_input(usage_dto.use_time_ratio)

    if usage_dto.time_workload is not None:
        usage_model_server.time_workload.set_input(usage_dto.time_workload)

    if usage_dto.usage_location is not None:
        if usage_dto.usage_location in get_available_countries(reverse=True):
            usage_model_server.usage_location.set_input(usage_dto.usage_location)
        else:
            usage_model_server.usage_location.set_changed(
                usage_model_server.usage_location.default
            )
            usage_model_server.usage_location.add_warning(
                "Location not found. Default value used."
            )
    if usage_dto.other_consumption_ratio is not None:
        usage_model_server.other_consumption_ratio.set_input(
            usage_dto.other_consumption_ratio
        )

    return usage_model_server


def mapper_usage_cloud(
    usage_dto: UsageCloud,
    provider: str = None,
    archetype=get_cloud_instance_archetype(
        config.default_cloud_instance, config.default_cloud_provider
    ).get("USAGE"),
) -> ModelUsageCloud:
    usage_model_cloud = ModelUsageCloud(archetype=archetype)
    _reset_usage_dto_if_matches_config_defaults(usage_dto)

    # Handle region to usage_location completion (region takes precedence)
    resolved_usage_location = None
    if usage_dto.region is not None and provider is not None:
        mapped_location = get_cloud_region_mapping(provider, usage_dto.region)
        if mapped_location:
            resolved_usage_location = mapped_location
        else:
            usage_model_cloud.usage_location.add_warning(
                f"Region '{usage_dto.region}' not found for provider '{provider}'. Falling back to usage_location if provided."
            )
            if usage_dto.usage_location is None:
                usage_model_cloud.usage_location.set_changed(
                    usage_model_cloud.usage_location.default
                )

    # Fallback to usage_location if region didn't resolve
    if resolved_usage_location is None and usage_dto.usage_location is not None:
        resolved_usage_location = usage_dto.usage_location

    for elec_factor in usage_dto.elec_factors.__dict__.keys():
        if usage_dto.elec_factors.__dict__[elec_factor] is not None:
            usage_model_cloud.elec_factors.get(elec_factor).set_input(
                usage_dto.elec_factors.__dict__[elec_factor]
            )

    if usage_dto.avg_power is not None:
        usage_model_cloud.avg_power.set_input(usage_dto.avg_power)

    if usage_dto.hours_life_time is not None:
        usage_model_cloud.hours_life_time.set_input(usage_dto.hours_life_time)

    if usage_dto.use_time_ratio is not None:
        usage_model_cloud.use_time_ratio.set_input(usage_dto.use_time_ratio)

    if usage_dto.time_workload is not None:
        usage_model_cloud.time_workload.set_input(usage_dto.time_workload)

    if resolved_usage_location is not None:
        if resolved_usage_location in get_available_countries(reverse=True):
            if usage_dto.region is not None and provider is not None:
                # Mark as completed from region
                usage_model_cloud.usage_location.set_completed(resolved_usage_location)
            else:
                # Mark as input from direct usage_location
                usage_model_cloud.usage_location.set_input(resolved_usage_location)
        else:
            usage_model_cloud.usage_location.set_changed(
                usage_model_cloud.usage_location.default
            )
            usage_model_cloud.usage_location.add_warning(
                "Location not found. Default value used."
            )

    if usage_dto.other_consumption_ratio is not None:
        usage_model_cloud.other_consumption_ratio.set_input(
            usage_dto.other_consumption_ratio
        )

    if usage_dto.instance_per_server is not None:
        usage_model_cloud.instance_per_server.set_input(usage_dto.instance_per_server)

    return usage_model_cloud
