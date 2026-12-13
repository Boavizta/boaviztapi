from typing import Optional

from pydantic import Field


from boaviztapi import config
from boaviztapi.dto.component import ComponentDTO
from boaviztapi.dto.usage.usage import mapper_usage, Usage
from boaviztapi.models.component import ComponentCPU
from boaviztapi.data.archetype import get_component_archetype


class CPU(ComponentDTO):
    core_units: Optional[int] = Field(default=None, ge=0)
    die_size: Optional[float] = Field(default=None, ge=0)
    die_size_per_core: Optional[float] = Field(default=None, ge=0)
    manufacturer: Optional[str] = None
    model_range: Optional[str] = None
    family: Optional[str] = None
    name: Optional[str] = None
    tdp: Optional[int] = Field(default=None, ge=0)


def mapper_cpu(
    cpu_dto: CPU, archetype=get_component_archetype(config.default_cpu, "cpu")
) -> ComponentCPU:
    cpu_component = ComponentCPU(archetype=archetype)
    cpu_component.usage = mapper_usage(
        cpu_dto.usage or Usage(), archetype=archetype.get("USAGE")
    )

    if cpu_dto.units is not None:
        cpu_component.units.set_input(cpu_dto.units)

    if cpu_dto.family is not None:
        cpu_component.family.set_input(cpu_dto.family)

    if cpu_dto.name is not None:
        cpu_component.name.set_input(cpu_dto.name)

    if cpu_dto.core_units is not None:
        cpu_component.core_units.set_input(cpu_dto.core_units)

    if cpu_dto.tdp is not None:
        cpu_component.tdp.set_input(cpu_dto.tdp)

    if cpu_dto.model_range is not None:
        cpu_component.model_range.set_input(cpu_dto.model_range)

    if cpu_dto.die_size_per_core is not None:
        cpu_component.die_size_per_core.set_input(cpu_dto.die_size_per_core)

    if cpu_dto.die_size is not None:
        cpu_component.die_size.set_input(cpu_dto.die_size)

        if cpu_dto.core_units is not None and cpu_dto.die_size_per_core is None:
            die_size_per_core = cpu_dto.die_size / cpu_dto.core_units
            cpu_component.die_size_per_core.set_completed(
                die_size_per_core,
                source="INPUT : die_size / core_units",
                min=die_size_per_core,
                max=die_size_per_core,
            )

    return cpu_component
