import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)


async def _get(url):
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        return await ac.get(url)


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
