import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)


@pytest.mark.asyncio
async def test_complete_config_server():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false",
            json={
                "model": {},
                "configuration": {
                    "cpu": {"units": 2, "core_units": 24, "die_size_per_core": 24.5},
                    "ram": [
                        {"units": 4, "capacity": 32, "density": 1.79},
                        {"units": 4, "capacity": 16, "density": 1.79},
                    ],
                    "disk": [
                        {"units": 2, "type": "ssd", "capacity": 400, "density": 50.6},
                        {"units": 2, "type": "hdd"},
                    ],
                    "gpu": {"units": 2, "vram": 40},
                    "power_supply": {"units": 2, "unit_weight": 10},
                },
            },
        )
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.2727,
                    "min": 0.2652,
                    "value": 0.2652,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.03135, "min": 5.741e-05, "value": 0.003},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 1791.0,
                    "min": 1727.0,
                    "value": 1791.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 106200.0, "min": 100.0, "value": 20000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 24620.0,
                    "min": 23640.0,
                    "value": 24620.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {"max": 55250000.0, "min": 56.54, "value": 700000.0},
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_empty_config_server():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/v1/server/?verbose=false", json={})
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 2.207,
                    "min": 0.05431,
                    "value": 0.2,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.08897, "min": 1.892e-05, "value": 0.001},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 53560.0,
                    "min": 198.8,
                    "value": 2000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 301500.0, "min": 32.96, "value": 8000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 668900.0,
                    "min": 2734.0,
                    "value": 20000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {
                    "max": 156800000.0,
                    "min": 18.63,
                    "value": 300000.0,
                    "warnings": [
                        "Uncertainty from technical "
                        "characteristics is very important. "
                        "Results should be interpreted with "
                        "caution (see min and max values)"
                    ],
                },
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_dell_r740_server():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false",
            json={
                "model": {"name": "R740", "type": "rack", "year": 2020},
                "configuration": {
                    "cpu": {"units": 2, "core_units": 24, "die_size_per_core": 24.5},
                    "ram": [{"units": 12, "capacity": 32, "density": 1.79}],
                    "disk": [
                        {"units": 1, "type": "ssd", "capacity": 400, "density": 50.6}
                    ],
                    "power_supply": {"units": 2, "unit_weight": 2.99},
                },
                "usage": {},
            },
        )

    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.1492,
                    "min": 0.1492,
                    "value": 0.1492,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.01093, "min": 5.232e-05, "value": 0.001},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 967.9,
                    "min": 967.9,
                    "value": 967.9,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 37040.0, "min": 91.16, "value": 7000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 12870.0,
                    "min": 12870.0,
                    "value": 12870.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {
                    "max": 19270000.0,
                    "min": 51.52,
                    "value": 300000.0,
                    "warnings": [
                        "Uncertainty from technical characteristics is very important. "
                        "Results should be interpreted with caution (see "
                        "min and max values)"
                    ],
                },
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_partial_server_1():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false",
            json={
                "model": {},
                "configuration": {
                    "cpu": {"units": 2},
                    "ram": [{"units": 4, "capacity": 32}, {"units": 4, "capacity": 16}],
                    "disk": [{"units": 2, "type": "ssd"}, {"units": 2, "type": "hdd"}],
                },
            },
        )
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.2857,
                    "min": 0.09347,
                    "value": 0.14,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.01087, "min": 5.093e-05, "value": 0.001},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 2117.0,
                    "min": 505.0,
                    "value": 900.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 36840.0, "min": 88.75, "value": 7000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 27690.0,
                    "min": 6412.0,
                    "value": 12000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {
                    "max": 19160000.0,
                    "min": 50.16,
                    "value": 200000.0,
                    "warnings": [
                        "Uncertainty from technical characteristics is very important. "
                        "Results should be interpreted with caution (see "
                        "min and max values)"
                    ],
                },
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_partial_server_2():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false",
            json={
                "model": {},
                "configuration": {
                    "cpu": {"units": 2, "die_size": 24.5},
                    "ram": [
                        {"units": 4},
                        {"units": 4, "capacity": 16, "density": 1.79},
                    ],
                    "disk": [
                        {"units": 2, "capacity": 400, "density": 50.6, "type": "ssd"},
                        {"units": 2, "type": "hdd"},
                    ],
                    "power_supply": {"units": 2, "unit_weight": 10},
                },
            },
        )
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.2969,
                    "min": 0.2492,
                    "value": 0.256,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.01087, "min": 5.093e-05, "value": 0.001},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 2366.0,
                    "min": 897.7,
                    "value": 1200.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 36840.0, "min": 88.75, "value": 7000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 30640.0,
                    "min": 12240.0,
                    "value": 16000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {
                    "max": 19160000.0,
                    "min": 50.16,
                    "value": 200000.0,
                    "warnings": [
                        "Uncertainty from technical characteristics is very important. "
                        "Results should be interpreted with caution (see "
                        "min and max values)"
                    ],
                },
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_partial_server_3():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false",
            json={
                "model": {},
                "configuration": {
                    "ram": [{"units": 4, "capacity": 16, "density": 1.79}],
                    "power_supply": {"units": 2, "unit_weight": 10},
                },
            },
        )
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.7096,
                    "min": 0.2193,
                    "value": 0.24,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 0.07792, "min": 2.24e-05, "value": 0.001},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 7930.0,
                    "min": 753.9,
                    "value": 900.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgCO2eq",
                "use": {"max": 264000.0, "min": 39.03, "value": 7000.0},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 101600.0,
                    "min": 10610.0,
                    "value": 12000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {
                    "max": 137300000.0,
                    "min": 22.06,
                    "value": 200000.0,
                    "warnings": [
                        "Uncertainty from technical "
                        "characteristics is very important. "
                        "Results should be interpreted with "
                        "caution (see min and max values)"
                    ],
                },
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_custom_usage_1():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?verbose=false&duration=8785",
            json={"usage": {"avg_power": 1, "usage_location": "FRA"}},
        )
    assert res.json() == {
        "impacts": {
            "adp": {
                "description": "Use of minerals and fossil ressources",
                "embedded": {
                    "max": 0.5534,
                    "min": 0.01362,
                    "value": 0.05,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "kgSbeq",
                "use": {"max": 4.268e-07, "min": 4.268e-07, "value": 4.268e-07},
            },
            "gwp": {
                "description": "Total climate change",
                "embedded": {
                    "max": 13430.0,
                    "min": 49.84,
                    "value": 500.0,
                    "warnings": [
                        "End of life is not included in the calculation",
                        "Uncertainty from technical "
                        "characteristics is very "
                        "important. Results should be "
                        "interpreted with caution (see "
                        "min and max values)",
                    ],
                },
                "unit": "kgCO2eq",
                "use": {"max": 0.8609, "min": 0.8609, "value": 0.8609},
            },
            "pe": {
                "description": "Consumption of primary energy",
                "embedded": {
                    "max": 167700.0,
                    "min": 685.4,
                    "value": 6000.0,
                    "warnings": ["End of life is not included in the calculation"],
                },
                "unit": "MJ",
                "use": {"max": 99.17, "min": 99.17, "value": 99.17},
            },
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_empty_config_server_generic_criteria():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/v1/server/?verbose=false&criteria=adpf", json={})
    assert res.json() == {
        "impacts": {
            "adpf": {
                "description": "Use of fossil resources (including nuclear)",
                "embedded": {
                    "max": 51500.0,
                    "min": 51500.0,
                    "value": 51500.0,
                    "warnings": ["Generic data used for impact calculation."],
                },
                "unit": "MJ",
                "use": {"max": 7805000.0, "min": 18.31, "value": 200000.0},
            }
        },
        "warnings": [],
    }


@pytest.mark.asyncio
async def test_apple_m1_server():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?archetype=mac2.metal&verbose=false&criteria=gwp", json={}
        )

        assert res.json() == {
            "impacts": {
                "gwp": {
                    "description": "Total climate change",
                    "embedded": {
                        "max": 608.2,
                        "min": 237.0,
                        "value": 420.0,
                        "warnings": ["End of life is not included in the calculation"],
                    },
                    "unit": "kgCO2eq",
                    "use": {"max": 13320.0, "min": 37.02, "value": 3000.0},
                }
            },
            "warnings": [],
        }


@pytest.mark.asyncio
async def test_dellR740_server():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/v1/server/?archetype=dellR740&verbose=false&criteria=gwp", json={}
        )

        assert res.json() == {
            "impacts": {
                "gwp": {
                    "description": "Total climate change",
                    "embedded": {
                        "max": 2066.0,
                        "min": 643.4,
                        "value": 1200.0,
                        "warnings": ["End of life is not included in the calculation"],
                    },
                    "unit": "kgCO2eq",
                    "use": {"max": 18630.0, "min": 90.53, "value": 6000.0},
                }
            },
            "warnings": [],
        }


@pytest.mark.asyncio
async def test_utils_version():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/v1/utils/version")
        assert res.status_code == 200
