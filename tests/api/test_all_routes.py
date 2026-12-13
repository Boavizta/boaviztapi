import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)

ALL_ROUTES = ["/v1/component/all", "/v1/terminal/all", "/v1/peripheral/all"]

# Pre-existing: GET /v1/component/motherboard with defaults crashes in
# Impact.allocate (hours_life_time is None). Drop it here once fixed.
KNOWN_BROKEN = {"/v1/component/motherboard": 500}


async def get_links(ac, url):
    res = await ac.get(url)
    assert res.status_code == 200
    assert res.json()
    return res.json().values()


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ALL_ROUTES)
async def test_all_links_are_absolute_get_routes(url):
    get_paths = {p for p, ops in app.openapi()["paths"].items() if "get" in ops}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for link in await get_links(ac, url):
            assert link.startswith("/v1/")
            assert link in get_paths


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ALL_ROUTES)
async def test_all_links_keep_the_stage_prefix(url, monkeypatch):
    monkeypatch.setattr(app, "root_path", "/dev")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        links = await get_links(ac, f"/dev{url}")

    assert all(link.startswith("/dev/v1/") for link in links)


@pytest.mark.e2e
@pytest.mark.asyncio
@pytest.mark.parametrize("url", ALL_ROUTES)
async def test_all_links_answer_200_on_real_data(url):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        statuses = {
            link: (await ac.get(f"{link}?verbose=false")).status_code
            for link in await get_links(ac, url)
        }

    failing = {link: code for link, code in statuses.items() if code != 200}
    assert failing == {k: v for k, v in KNOWN_BROKEN.items() if k in statuses}
