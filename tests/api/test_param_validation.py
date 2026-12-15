import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)


async def _get(url):
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        return await ac.get(url)


async def _post(url, body):
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        return await ac.post(url, json=body)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url",
    [
        "/v1/component/cpu?duration=-5",
        "/v1/server/?duration=-5",
        "/v1/cloud/instance?provider=aws&instance_type=a1.4xlarge&duration=-5",
        "/v1/terminal/laptop?duration=-5",
        "/v1/peripheral/monitor?duration=-5",
        "/v1/iot/iot_device?duration=-5",
    ],
)
async def test_negative_duration_is_422(url):
    res = await _get(url)
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_zero_duration_is_valid():
    res = await _get("/v1/component/cpu?duration=0")
    assert res.status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url",
    [
        "/v1/cloud/instance/all_instances?provider=../server",
        "/v1/cloud/instance/instance_config?provider=../server&instance_type=dellR740",
        "/v1/cloud/instance?provider=../server&instance_type=dellR740",
    ],
)
async def test_provider_path_traversal_is_404(url):
    res = await _get(url)
    assert res.status_code == 404
    assert list(res.json()) == ["detail"]  # no archetype list or config leaked


@pytest.mark.asyncio
async def test_all_instances_without_provider_is_422():
    res = await _get("/v1/cloud/instance/all_instances")
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_cloud_regions_unknown_provider_is_404():
    res = await _get("/v1/utils/cloud_regions?provider=nope")
    assert res.status_code == 404
    assert "detail" in res.json()


@pytest.mark.asyncio
async def test_cloud_regions_known_provider_still_200():
    res = await _get("/v1/utils/cloud_regions?provider=aws")
    assert res.status_code == 200
    assert res.json()


@pytest.mark.asyncio
async def test_negative_core_units_is_422():
    res = await _post("/v1/component/cpu", {"core_units": -3})
    assert res.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body, missing",
    [
        ({}, {"provider", "instance_type"}),
        ({"provider": "aws"}, {"instance_type"}),
        ({"instance_type": "a1.4xlarge"}, {"provider"}),
    ],
)
async def test_cloud_post_without_provider_or_instance_type_is_422(body, missing):
    res = await _post("/v1/cloud/instance", body)
    assert res.status_code == 422
    assert {e["loc"][-1] for e in res.json()["detail"]} == missing


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url, body",
    [
        ("/v1/cloud/instance", {"provider": "aws", "instance_type": "a1.4xlarge"}),
        ("/v1/server/", {}),
        ("/v1/component/cpu", {}),
    ],
)
async def test_zero_hours_life_time_is_422(url, body):
    res = await _post(url, {**body, "usage": {"hours_life_time": 0}})
    assert res.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url, body",
    [
        ("/v1/cloud/instance", {"provider": "aws", "instance_type": "a1.4xlarge"}),
        ("/v1/server/", {}),
        ("/v1/terminal/laptop", {}),
    ],
)
@pytest.mark.parametrize("ratio, status", [(1.5, 422), (1, 200)])
async def test_use_time_ratio_is_at_most_1(url, body, ratio, status):
    res = await _post(url, {**body, "usage": {"use_time_ratio": ratio}})
    assert res.status_code == status
