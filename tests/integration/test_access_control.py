"""Integration test: the access rules of every endpoint in the application (FR-03, NFR-04)."""

import re

import pytest

PUBLIC = {("POST", "/api/register"), ("POST", "/api/login"), ("POST", "/api/logout")}


@pytest.fixture
def endpoints(client):
    """All endpoints of the running application, so a new one cannot be forgotten."""
    paths = client.get("/openapi.json").json()["paths"]
    return [(method.upper(), re.sub(r"{\w+}", "1", path)) for path, methods in paths.items() for method in methods]


def test_every_endpoint_except_the_public_ones_needs_a_login(client, endpoints):
    assert PUBLIC < set(endpoints)
    answers = {endpoint: client.request(*endpoint).status_code for endpoint in set(endpoints) - PUBLIC}
    assert set(answers.values()) == {401}, answers
