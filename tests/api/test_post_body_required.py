import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)

# app.routes nests included routers, the OpenAPI schema lists every path flat
POST_ROUTES = sorted(
    path
    for path, ops in app.openapi()["paths"].items()
    if "post" in ops and path.startswith("/v1")
)
assert POST_ROUTES  # an empty list would make parametrize skip, not fail


@pytest.mark.parametrize("path", POST_ROUTES)
@pytest.mark.asyncio
async def test_post_without_body_returns_422(path):
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(path)
    assert res.status_code == 422
    assert res.headers["content-type"] == "application/json"
    assert isinstance(res.json()["detail"], list)
