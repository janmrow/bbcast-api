from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from bbcast_api.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


def test_health_returns_ok_directly_without_storing_response(
    client: TestClient,
) -> None:
    response = client.get("/health", follow_redirects=False)

    assert response.status_code == 200
    assert response.headers.get("location") is None
    assert response.headers.get("content-type") == "application/json"
    assert response.headers.get("cache-control") == "no-store"
    payload: dict[str, Any] = response.json()
    assert payload == {"status": "ok"}


def test_health_rejects_post_and_allows_get(
    client: TestClient,
) -> None:
    response = client.post("/health", follow_redirects=False)

    assert response.status_code == 405
    allow_header = response.headers.get("allow", "")
    allowed_methods = {
        method.strip().upper() for method in allow_header.split(",") if method.strip()
    }
    assert "GET" in allowed_methods


def test_openapi_documents_only_health_liveness_response(
    client: TestClient,
) -> None:
    response = client.get("/openapi.json", follow_redirects=False)

    assert response.status_code == 200
    assert response.headers.get("content-type") == "application/json"
    document: dict[str, Any] = response.json()

    info = document.get("info")
    assert isinstance(info, dict)
    assert info.get("title") == "BBcast API"
    version_value = info.get("version")
    assert isinstance(version_value, str)
    assert version_value != ""

    paths = document.get("paths")
    assert isinstance(paths, dict)
    assert set(paths) == {"/health"}

    health_path = paths.get("/health")
    assert isinstance(health_path, dict)
    get_operation = health_path.get("get")
    assert isinstance(get_operation, dict)
    responses = get_operation.get("responses")
    assert isinstance(responses, dict)
    ok_response = responses.get("200")
    assert isinstance(ok_response, dict)
    content = ok_response.get("content")
    assert isinstance(content, dict)
    json_content = content.get("application/json")
    assert isinstance(json_content, dict)
    schema = json_content.get("schema")
    assert isinstance(schema, dict)

    resolved_schema = schema
    ref = schema.get("$ref")
    if ref is not None:
        assert isinstance(ref, str)
        prefix = "#/components/schemas/"
        assert ref.startswith(prefix)
        schema_name = ref.removeprefix(prefix)
        components = document.get("components")
        assert isinstance(components, dict)
        component_schemas = components.get("schemas")
        assert isinstance(component_schemas, dict)
        component_schema = component_schemas.get(schema_name)
        assert isinstance(component_schema, dict)
        resolved_schema = component_schema

    schema_properties = resolved_schema.get("properties")
    assert isinstance(schema_properties, dict)
    assert set(schema_properties) == {"status"}
    status_schema = schema_properties.get("status")
    assert isinstance(status_schema, dict)
    assert status_schema.get("type") == "string"
    assert status_schema.get("const") == "ok" or status_schema.get("enum") == ["ok"]


@pytest.mark.parametrize("path", ["/docs", "/redoc"])
def test_fastapi_docs_pages_are_retained(
    client: TestClient,
    path: str,
) -> None:
    response = client.get(path, follow_redirects=False)

    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/html")


@pytest.mark.parametrize(
    "path",
    ["/", "/readiness", "/debug", "/metrics", "/version"],
)
def test_no_extra_probe_or_admin_endpoints(
    client: TestClient,
    path: str,
) -> None:
    response = client.get(path, follow_redirects=False)

    assert response.status_code == 404
