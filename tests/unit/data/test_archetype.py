import os

import pytest

from boaviztapi.data.archetype import get_archetype
from boaviztapi import data_dir

pytest_plugins = ("pytest_asyncio",)

EXPECTED_ARCHETYPE = {
    "CASE": {"case_type": {"default": "rack"}},
    "CPU": {
        "core_units": {"default": 24.0},
        "die_size_per_core": {"default": 24.5},
        "name": {},
        "units": {"default": 2.0},
        "threads": {},
    },
    "GPU": {"vram": {}, "name": {}, "units": {}},
    "HDD": {"capacity": {}, "units": {}},
    "POWER_SUPPLY": {
        "unit_weight": {"default": 2.99, "max": 5.0, "min": 1.0},
        "units": {"default": 2.0, "max": 2.0, "min": 1.0},
    },
    "RAM": {
        "capacity": {"default": 32.0},
        "units": {"default": 12.0},
    },
    "SSD": {
        "capacity": {"default": 400.0},
        "units": {"default": 1.0},
    },
    "USAGE": {
        "hours_life_time": {"default": 26280.0},
        "other_consumption_ratio": {"default": 0.33},
        "time_workload": {"default": 50.0, "max": 100.0, "min": 0.0},
        "use_time_ratio": {"default": 1.0},
    },
    "WARNINGS": {},
    "manufacturer": {"default": "Dell"},
}

# server_with_space.csv is a whitespace-trimming fixture that intentionally
# keeps the legacy columns (CPU.vcpu, RAM.density, SSD.density), so its
# dellR740 row still parses with those keys.
EXPECTED_ARCHETYPE_FAULTY_CSV = {
    "CASE": {"case_type": {"default": "rack"}},
    "CPU": {
        "core_units": {"default": 24.0},
        "die_size_per_core": {"default": 24.5},
        "name": {},
        "units": {"default": 2.0},
        "vcpu": {},
    },
    "GPU": {"vram": {}, "name": {}, "units": {}},
    "HDD": {"capacity": {}, "units": {}},
    "POWER_SUPPLY": {
        "unit_weight": {"default": 2.99, "max": 5.0, "min": 1.0},
        "units": {"default": 2.0, "max": 2.0, "min": 1.0},
    },
    "RAM": {
        "capacity": {"default": 32.0},
        "density": {"default": 1.79},
        "units": {"default": 12.0},
    },
    "SSD": {
        "capacity": {"default": 400.0},
        "density": {"default": 50.6},
        "units": {"default": 1.0},
    },
    "USAGE": {
        "hours_life_time": {"default": 26280.0},
        "other_consumption_ratio": {"default": 0.33},
        "time_workload": {"default": 50.0, "max": 100.0, "min": 0.0},
        "use_time_ratio": {"default": 1.0},
    },
    "WARNINGS": {},
    "manufacturer": {"default": "Dell"},
}


@pytest.mark.asyncio
async def test_get_server_archetype_none():
    assert not get_archetype(
        "nothing", csv_path=os.path.join(data_dir, "archetypes/server.csv")
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("archetype_id", ["dellR740", "dellR740 "])
async def test_get_server_archetype_dellr740(archetype_id):
    assert (
        get_archetype(
            archetype_id, csv_path=os.path.join(data_dir, "archetypes/server.csv")
        )
        == EXPECTED_ARCHETYPE
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("archetype_id", ["dellR740", "dellR740 "])
async def test_get_server_archetype_dellr740_faulty_csv(archetype_id):
    assert (
        get_archetype(
            archetype_id,
            csv_path=os.path.join(data_dir, "archetypes/server_with_space.csv"),
        )
        == EXPECTED_ARCHETYPE_FAULTY_CSV
    )
