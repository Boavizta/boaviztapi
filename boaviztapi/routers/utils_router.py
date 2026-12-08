import os

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from boaviztapi import config, data_dir
from boaviztapi.dto.component.cpu import CPU
from boaviztapi.dto.component.gpu import GPU
from boaviztapi.models import impact
from boaviztapi.models.component import ComponentCase
from boaviztapi.models.component.cpu import attributes_from_cpu_name
from boaviztapi.models.component.gpu import attributes_from_gpu_name
from boaviztapi.routers.openapi_doc.descriptions import (
    country_code,
    cpu_family,
    cpu_model_range,
    ssd_manufacturer,
    ram_manufacturer,
    case_type,
    name_to_cpu,
    cpu_names,
    name_to_gpu,
    gpu_names,
    impacts_criteria,
    cloud_regions,
)
from boaviztapi.data.factor_provider import get_available_countries
from boaviztapi.data.archetype import list_cloud_regions
from boaviztapi.utils.fuzzymatch import fuzzymatch_name_candidates
from boaviztapi.utils.get_version import get_version_from_pyproject

utils_router = APIRouter(prefix="/v1/utils", tags=["utils"])

_cpu_specs = pd.read_csv(os.path.join(data_dir, "crowdsourcing/cpu_specs.csv"))
_gpu_specs = pd.read_csv(os.path.join(data_dir, "crowdsourcing/gpu_specs.csv"))
_ssd_manuf = pd.read_csv(os.path.join(data_dir, "crowdsourcing/ssd_manufacture.csv"))
_ram_manuf = pd.read_csv(os.path.join(data_dir, "crowdsourcing/ram_manufacture.csv"))


@utils_router.get("/version", description="Get the version of the API")
async def version():
    return get_version_from_pyproject()


@utils_router.get("/country_code", description=country_code)
async def utils_get_all_countries():
    return get_available_countries()


@utils_router.get("/cloud_regions", description=cloud_regions)
async def utils_get_cloud_regions(
    provider: str = Query(
        None, description="Cloud provider name (aws, azure, gcp, etc.)"
    ),
):
    return list_cloud_regions(provider)


@utils_router.get("/cpu_family", description=cpu_family)
async def utils_get_all_cpu_family():
    df = _cpu_specs[_cpu_specs["code_name"].notna()]
    return [*df["code_name"].unique()]


@utils_router.get("/cpu_model_range", description=cpu_model_range)
async def utils_get_all_cpu_model_range():
    df = _cpu_specs[_cpu_specs["model_range"].notna()]
    return [*df["model_range"].unique()]


@utils_router.get("/ssd_manufacturer", description=ssd_manufacturer)
async def utils_get_all_ssd_manufacturer():
    df = _ssd_manuf[_ssd_manuf["manufacturer"].notna()]

    return [*df["manufacturer"].unique()]


@utils_router.get("/ram_manufacturer", description=ram_manufacturer)
async def utils_get_all_ram_manufacturer():
    df = _ram_manuf[_ram_manuf["manufacturer"].notna()]

    return [*df["manufacturer"].unique()]


@utils_router.get("/case_type", description=case_type)
async def utils_get_all_case_type():
    return ComponentCase.AVAILABLE_CASE_TYPE


@utils_router.get("/name_to_cpu", description=name_to_cpu)
async def name_to_cpu(cpu_name: str = Query(examples=["Intel Core i7-9700K"])):
    candidates = fuzzymatch_name_candidates(
        cpu_name, _cpu_specs, config.cpu_name_fuzzymatch_threshold
    )
    if not candidates:
        raise HTTPException(
            status_code=404,
            detail=f"CPU name {cpu_name} is not found in our database",
        )
    if len(candidates) > 1:
        raise HTTPException(
            status_code=400,
            detail=(
                f"CPU name {cpu_name} is ambiguous, it matches several CPUs: "
                f"{', '.join(candidates)}. Please use a more specific name."
            ),
        )
    cpu_attributes = attributes_from_cpu_name(cpu_name)
    if cpu_attributes is not None:
        (
            name,
            manufacturer,
            code_name,
            model_range,
            tdp,
            cores,
            threads,
            die_size,
            die_size_source,
            source,
        ) = cpu_attributes
        return CPU(
            family=code_name,
            name=name,
            tdp=tdp,
            core_units=cores,
            die_size=die_size,
            model_range=model_range,
            manufacturer=manufacturer,
        )
    else:
        raise HTTPException(
            status_code=404,
            detail=f"CPU name {cpu_name} is not found in our database",
        )


@utils_router.get("/cpu_name", description=cpu_names)
async def utils_get_all_cpu_name():
    df = _cpu_specs[_cpu_specs["name"].notna()]
    return [*df["name"].unique()]


@utils_router.get("/name_to_gpu", description=name_to_gpu)
async def utils_name_to_gpu(gpu_name: str = Query(examples=["NVIDIA A100 80GB SXM"])):
    candidates = fuzzymatch_name_candidates(
        gpu_name, _gpu_specs, config.gpu_name_fuzzymatch_threshold
    )
    if not candidates:
        raise HTTPException(
            status_code=404,
            detail=f"GPU name {gpu_name} is not found in our database",
        )
    if len(candidates) > 1:
        raise HTTPException(
            status_code=400,
            detail=(
                f"GPU name {gpu_name} is ambiguous, it matches several GPUs: "
                f"{', '.join(candidates)}. Please use a more specific name."
            ),
        )
    gpu_attributes = attributes_from_gpu_name(gpu_name)
    if gpu_attributes is not None:
        (
            name,
            manufacturer,
            vram_dies,
            vram,
            die_surface,
            pwb_surface,
            distance_boat,
            distance_truck,
            distance_plane,
            mass_casing,
            mass_heatsink,
            mass,
            tdp,
            gpus_per_card,
            source,
        ) = gpu_attributes
        return GPU(
            name=name,
            manufacturer=manufacturer,
            vram=int(vram) if vram is not None else None,
            vram_dies=int(vram_dies) if vram_dies is not None else None,
            gpu_surface=die_surface,
            pwb_surface=pwb_surface,
            weight=mass,
            heatsink_weight=mass_heatsink,
            casing_weight=mass_casing,
            tdp=tdp,
            gpus_per_card=int(gpus_per_card) if gpus_per_card is not None else None,
            transport_boat=distance_boat,
            transport_truck=distance_truck,
            transport_plane=distance_plane,
        )
    else:
        raise HTTPException(
            status_code=404,
            detail=f"GPU name {gpu_name} is not found in our database",
        )


@utils_router.get("/gpu_name", description=gpu_names)
async def utils_get_all_gpu_name():
    df = _gpu_specs[_gpu_specs["name"].notna()]
    return [*df["name"].unique()]


@utils_router.get("/impact_criteria", description=impacts_criteria)
async def utils_get_all_impacts_criteria():
    return impact.IMPACT_CRITERIAS
