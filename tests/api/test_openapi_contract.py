import re

import pytest
from httpx import AsyncClient, ASGITransport

from boaviztapi.main import app

pytest_plugins = ("pytest_asyncio",)

# JSON routes whose body has no regular shape (archetype configs, consumption
# profile fit, impact criteria objects): documented without a 200 schema.
UNTYPED = {
    ("get", "/v1/cloud/instance/instance_config"),
    ("get", "/v1/utils/impact_criteria"),
    ("post", "/v1/consumption_profile/cpu"),
}
UNTYPED_PATTERN = re.compile(r".*/archetype_config$")

IMPACT_PATH = re.compile(
    r"^/v1/(server/$|cloud/instance$|iot/iot_device$"
    r"|component/[a-z_]+$|terminal/[a-z_]+$|peripheral/[a-z_]+$)"
)
NOT_IMPACT = {"/v1/component/all", "/v1/terminal/all", "/v1/peripheral/all"}

UNKNOWN_PARAMS = ("archetype", "provider", "instance_type", "cpu_name", "gpu_name")


def operations():
    for path, ops in app.openapi()["paths"].items():
        if path.startswith("/v1/"):
            for method, op in ops.items():
                yield method, path, op


def impact_paths():
    return sorted(
        {p for _, p, _ in operations() if IMPACT_PATH.match(p) and p not in NOT_IMPACT}
    )


def test_every_json_route_declares_a_200_schema():
    missing = [
        (method, path)
        for method, path, op in operations()
        if (method, path) not in UNTYPED
        and not UNTYPED_PATTERN.match(path)
        and not op["responses"]["200"]["content"]["application/json"]["schema"]
    ]
    assert missing == []


def test_impact_routes_use_impact_response():
    paths = impact_paths()
    assert len(paths) == 23
    for method, path, op in operations():
        if path in paths:
            schema = op["responses"]["200"]["content"]["application/json"]["schema"]
            assert schema == {"$ref": "#/components/schemas/ImpactResponse"}, path


@pytest.mark.asyncio
async def test_every_route_answering_404_documents_it():
    transport = ASGITransport(app=app)
    answered_404 = []
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for method, path, op in operations():
            names = {p["name"] for p in op.get("parameters", [])}
            params = {n: "unknown-xyz" for n in UNKNOWN_PARAMS if n in names}
            if method == "get":
                if not params:
                    continue
                res = await ac.get(path, params=params)
            else:
                body = {"provider": "aws", "instance_type": "unknown-xyz"}
                res = await ac.post(path, params=params, json=body)
            if res.status_code == 404:
                answered_404.append((method, path, op))

    assert len(answered_404) >= 50
    undocumented = [(m, p) for m, p, op in answered_404 if "404" not in op["responses"]]
    assert undocumented == []
    for _, _, op in answered_404:
        schema = op["responses"]["404"]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorDetail"}


@pytest.mark.asyncio
async def test_impact_responses_have_warnings_and_verbose_only_on_demand():
    transport = ASGITransport(app=app)
    checked = 0
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for path in impact_paths():
            for verbose in (True, False):
                res = await ac.get(path, params={"verbose": verbose})
                if res.status_code != 200:
                    continue  # e.g. motherboard has no archetype file in test data
                body = res.json()
                assert isinstance(body["warnings"], list), path
                assert ("verbose" in body) is verbose, path
                checked += 1
    assert checked >= 40
