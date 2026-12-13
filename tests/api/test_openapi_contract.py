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

# vr_headset: the test data has no archetype for it on purpose
# (test_archetypes_list_is_empty_list_when_none), so its default lookup 404s.
SKIP_IMPACT = {"/v1/terminal/vr_headset"}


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
    answered_404, declared_404 = set(), set()
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for method, path, op in operations():
            if "404" in op["responses"]:
                declared_404.add((method, path))
                schema = op["responses"]["404"]["content"]["application/json"]["schema"]
                assert schema == {"$ref": "#/components/schemas/ErrorDetail"}, path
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
                answered_404.add((method, path))

    assert answered_404 == declared_404


@pytest.mark.asyncio
async def test_impact_responses_have_warnings_and_verbose_only_on_demand():
    transport = ASGITransport(app=app)
    checked = 0
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for path in impact_paths():
            if path in SKIP_IMPACT:
                continue
            for verbose in (True, False):
                res = await ac.get(path, params={"verbose": verbose})
                assert res.status_code == 200, (path, res.text)
                body = res.json()
                assert isinstance(body["warnings"], list), path
                assert ("verbose" in body) is verbose, path
                checked += 1
    assert checked == 2 * (len(impact_paths()) - len(SKIP_IMPACT))


AMBIGUOUS_NAME_ROUTES = [
    ("post", "/v1/component/cpu", {"name": "xeon e5-2670"}),
    ("post", "/v1/component/gpu", {"name": "a100"}),
    ("post", "/v1/server/", {"configuration": {"cpu": {"name": "xeon e5-2670"}}}),
    ("get", "/v1/utils/name_to_cpu?cpu_name=xeon e5-2670", None),
    ("get", "/v1/utils/name_to_gpu?gpu_name=a100", None),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("method, url, body", AMBIGUOUS_NAME_ROUTES)
async def test_ambiguous_name_422_is_documented(method, url, body):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        if method == "post":
            res = await ac.post(url, json=body)
        else:
            res = await ac.get(url)
    assert res.status_code == 422
    assert set(res.json()) == {"detail", "candidates"}

    path = url.split("?")[0]
    schema = app.openapi()["paths"][path][method]["responses"]["422"]["content"][
        "application/json"
    ]["schema"]
    validation, ambiguous = schema["anyOf"]
    assert validation == {"$ref": "#/components/schemas/HTTPValidationError"}
    assert ambiguous["title"] == "AmbiguousName"
    assert set(ambiguous["required"]) == {"detail", "candidates"}
    assert "HTTPValidationError" in app.openapi()["components"]["schemas"]
