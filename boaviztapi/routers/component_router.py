import os
from typing import List

from fastapi import APIRouter, Body, HTTPException, Query, Request

from boaviztapi.models.impact import Criteria
from boaviztapi.routers.openapi_doc.responses import (
    IMPACT_RESPONSE,
    NOT_FOUND,
    AMBIGUOUS_NAME,
)
from boaviztapi import config, data_dir
from boaviztapi.routers.params import Duration
from boaviztapi.dto.component import CPU, GPU, RAM, Disk, PowerSupply, Motherboard, Case
from boaviztapi.dto.component.cpu import mapper_cpu
from boaviztapi.dto.component.gpu import mapper_gpu
from boaviztapi.dto.component.other import (
    mapper_motherboard,
    mapper_power_supply,
    mapper_case,
)
from boaviztapi.dto.component.ram import mapper_ram
from boaviztapi.dto.component.disk import mapper_ssd, mapper_hdd
from boaviztapi.models.component import Component
from boaviztapi.routers.openapi_doc.descriptions import (
    all_component_categories,
    cpu_description,
    gpu_description,
    ram_description,
    ssd_description,
    hdd_description,
    motherboard_description,
    power_supply_description,
    case_description,
)
from boaviztapi.routers.openapi_doc.examples import components_examples_openapi
from boaviztapi.data.archetype import (
    get_component_archetype,
    get_device_archetype_lst,
)
from boaviztapi.compute.impacts_computation import compute_impacts
from boaviztapi.compute.verbose import verbose_component

component_router = APIRouter(prefix="/v1/component", tags=["component"])


@component_router.get(
    "/all", description=all_component_categories, response_model=dict[str, str]
)
async def all_routes(request: Request):
    return {
        name: request.url_for(route).path
        for name, route in {
            "cpu": "cpu_impact_bottom_up_from_model",
            "gpu": "gpu_impact_bottom_up_from_model",
            "ram": "ram_impact_bottom_up_from_model",
            "ssd": "ssd_disk_impact_bottom_up_from_model",
            "hdd": "hdd_disk_impact_bottom_up_from_model",
            "motherboard": "motherboard_impact_bottom_up_from_model",
            "power_supply": "power_supply_impact_bottom_up_from_model",
            "case": "case_impact_bottom_up_from_model",
        }.items()
    }


@component_router.get(
    "/cpu/archetype", description=cpu_description, response_model=list[str]
)
async def cpu_all_archetype_name():
    archetype_lst = get_all_archetype_name("cpu")
    return archetype_lst


@component_router.get(
    "/cpu/archetype_config", description=cpu_description, responses=NOT_FOUND
)
async def cpu_archetype_config(
    archetype: str = Query(examples=[config.default_cpu]),
):
    archetype_config = get_archetype_config(archetype, "cpu")
    return archetype_config


@component_router.post(
    "/cpu",
    description=cpu_description,
    responses={**NOT_FOUND, **AMBIGUOUS_NAME},
    **IMPACT_RESPONSE,
)
async def cpu_impact_bottom_up_from_configuration(
    cpu: CPU = Body(..., openapi_examples=components_examples_openapi["cpu"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_cpu,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "cpu")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_cpu(cpu, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/cpu", description=cpu_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def cpu_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_cpu,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "cpu")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_cpu(CPU(), archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/gpu/archetype", description=gpu_description, response_model=list[str]
)
async def gpu_all_archetype_name():
    return get_all_archetype_name("gpu")


@component_router.get(
    "/gpu/archetype_config", description=gpu_description, responses=NOT_FOUND
)
async def gpu_archetype_config(
    archetype: str = Query(examples=[config.default_gpu]),
):
    return get_archetype_config(archetype, "gpu")


@component_router.post(
    "/gpu",
    description=gpu_description,
    responses={**NOT_FOUND, **AMBIGUOUS_NAME},
    **IMPACT_RESPONSE,
)
async def gpu_impact_bottom_up_from_configuration(
    gpu: GPU = Body(..., openapi_examples=components_examples_openapi["gpu"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_gpu,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "gpu")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_gpu(gpu, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/gpu", description=gpu_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def gpu_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_gpu,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "gpu")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_gpu(GPU(), archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/ram/archetype", description=ram_description, response_model=list[str]
)
async def ram_all_archetype_name():
    archetype_lst = get_all_archetype_name("ram")
    return archetype_lst


@component_router.get(
    "/ram/archetype_config", description=ram_description, responses=NOT_FOUND
)
async def ram_archetype_config(
    archetype: str = Query(examples=[config.default_ram]),
):
    archetype_config = get_archetype_config(archetype, "ram")
    return archetype_config


@component_router.post(
    "/ram", description=ram_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def ram_impact_bottom_up_from_configuration(
    ram: RAM = Body(..., openapi_examples=components_examples_openapi["ram"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_ram,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "ram")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_ram(ram, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/ram", description=ram_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def ram_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_ram,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "ram")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_ram(RAM(), archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/ssd/archetype", description=ssd_description, response_model=list[str]
)
async def ssd_all_archetype_name():
    archetype_lst = get_all_archetype_name("ssd")
    return archetype_lst


@component_router.get(
    "/ssd/archetype_config", description=ssd_description, responses=NOT_FOUND
)
async def ssd_archetype_config(
    archetype: str = Query(examples=[config.default_ssd]),
):
    archetype_config = get_archetype_config(archetype, "ssd")
    return archetype_config


@component_router.post(
    "/ssd", description=ssd_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def ssd_disk_impact_bottom_up_from_configuration(
    disk: Disk = Body(..., openapi_examples=components_examples_openapi["ssd"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_ssd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    disk.type = "ssd"
    archetype_config = get_component_archetype(archetype, "ssd")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_ssd(disk, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/ssd", description=ssd_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def ssd_disk_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_ssd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    disk = Disk()
    disk.type = "ssd"
    archetype_config = get_component_archetype(archetype, "ssd")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_ssd(disk, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/hdd/archetype", description=hdd_description, response_model=list[str]
)
async def hdd_all_archetype_name():
    archetype_lst = get_all_archetype_name("hdd")
    return archetype_lst


@component_router.get(
    "/hdd/archetype_config", description=hdd_description, responses=NOT_FOUND
)
async def hdd_archetype_config(
    archetype: str = Query(examples=[config.default_hdd]),
):
    archetype_config = get_archetype_config(archetype, "hdd")
    return archetype_config


@component_router.post(
    "/hdd", description=hdd_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def hdd_disk_impact_bottom_up_from_configuration(
    disk: Disk = Body(..., openapi_examples=components_examples_openapi["hdd"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_hdd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    disk.type = "hdd"
    archetype_config = get_component_archetype(archetype, "hdd")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_hdd(disk, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/hdd", description=hdd_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def hdd_disk_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_hdd,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    disk = Disk()
    disk.type = "hdd"
    archetype_config = get_component_archetype(archetype, "hdd")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    component = mapper_hdd(disk, archetype_config)

    return await component_impact_bottom_up(
        component=component, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/motherboard/archetype",
    description=motherboard_description,
    response_model=list[str],
)
async def motherboard_all_archetype_name():
    archetype_lst = get_all_archetype_name("motherboard")
    return archetype_lst


@component_router.get(
    "/motherboard/archetype_config",
    description=motherboard_description,
    responses=NOT_FOUND,
)
async def motherboard_archetype_config(
    archetype: str = Query(examples=[config.default_motherboard]),
):
    archetype_config = get_archetype_config(archetype, "motherboard")
    return archetype_config


@component_router.post(
    "/motherboard", description=motherboard_description, **IMPACT_RESPONSE
)
async def motherboard_impact_bottom_up_from_configuration(
    motherboard: Motherboard = Body(
        ..., openapi_examples=components_examples_openapi["motherboard"]
    ),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    completed_motherboard = mapper_motherboard(motherboard)

    return await component_impact_bottom_up(
        component=completed_motherboard,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
    )


@component_router.get(
    "/motherboard", description=motherboard_description, **IMPACT_RESPONSE
)
async def motherboard_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    completed_motherboard = mapper_motherboard(Motherboard())

    return await component_impact_bottom_up(
        component=completed_motherboard,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
    )


@component_router.get(
    "/power_supply/archetype",
    description=power_supply_description,
    response_model=list[str],
)
async def power_supply_all_archetype_name():
    archetype_lst = get_all_archetype_name("power_supply")
    return archetype_lst


@component_router.get(
    "/power_supply/archetype_config",
    description=power_supply_description,
    responses=NOT_FOUND,
)
async def power_supply_archetype_config(
    archetype: str = Query(examples=[config.default_power_supply]),
):
    archetype_config = get_archetype_config(archetype, "power_supply")
    return archetype_config


@component_router.post(
    "/power_supply",
    description=power_supply_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def power_supply_impact_bottom_up_from_configuration(
    power_supply: PowerSupply = Body(
        ..., openapi_examples=components_examples_openapi["power_supply"]
    ),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_power_supply,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "power_supply")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    completed_power_supply = mapper_power_supply(power_supply, archetype_config)

    return await component_impact_bottom_up(
        component=completed_power_supply,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
    )


@component_router.get(
    "/power_supply",
    description=power_supply_description,
    responses=NOT_FOUND,
    **IMPACT_RESPONSE,
)
async def power_supply_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_power_supply,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "power_supply")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    completed_power_supply = mapper_power_supply(PowerSupply(), archetype_config)

    return await component_impact_bottom_up(
        component=completed_power_supply,
        verbose=verbose,
        duration=duration,
        criteria=criteria,
    )


@component_router.get(
    "/case/archetype", description=case_description, response_model=list[str]
)
async def case_all_archetype_name():
    archetype_lst = get_all_archetype_name("case")
    return archetype_lst


@component_router.get(
    "/case/archetype_config", description=case_description, responses=NOT_FOUND
)
async def case_archetype_config(
    archetype: str = Query(examples=[config.default_case]),
):
    archetype_config = get_archetype_config(archetype, "case")
    return archetype_config


@component_router.post(
    "/case", description=case_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def case_impact_bottom_up_from_configuration(
    case: Case = Body(..., openapi_examples=components_examples_openapi["case"]),
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_case,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "case")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    completed_case = mapper_case(case, archetype_config)

    return await component_impact_bottom_up(
        component=completed_case, verbose=verbose, duration=duration, criteria=criteria
    )


@component_router.get(
    "/case", description=case_description, responses=NOT_FOUND, **IMPACT_RESPONSE
)
async def case_impact_bottom_up_from_model(
    verbose: bool = True,
    duration: Duration = config.default_duration,
    archetype: str = config.default_case,
    criteria: List[Criteria] = Query(config.default_criteria),
):
    archetype_config = get_component_archetype(archetype, "case")

    if not archetype_config:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")

    completed_case = mapper_case(Case(), archetype_config)

    return await component_impact_bottom_up(
        component=completed_case, verbose=verbose, duration=duration, criteria=criteria
    )


async def component_impact_bottom_up(
    component: Component,
    verbose: bool,
    duration: Duration = config.default_duration,
    criteria=config.default_criteria,
) -> dict:
    if duration is None:
        duration = component.usage.hours_life_time.value

    impacts = compute_impacts(
        model=component, duration=duration, selected_criteria=criteria
    )

    if verbose:
        return {
            "impacts": impacts,
            "verbose": verbose_component(
                component=component, selected_criteria=criteria, duration=duration
            ),
            "warnings": [],
        }
    return {"impacts": impacts, "warnings": []}


def get_all_archetype_name(name: str):
    return get_device_archetype_lst(
        os.path.join(data_dir, f"archetypes/components/{name.lower()}.csv")
    )


def get_archetype_config(archetype: str, component_type: str):
    result = get_component_archetype(archetype, component_type)
    if not result:
        raise HTTPException(status_code=404, detail=f"{archetype} not found")
    return result
