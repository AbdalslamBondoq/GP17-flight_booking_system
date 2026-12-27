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


def test_each_protected_endpoint_belongs_to_one_role(endpoints, new_customer, admin, manager):
    """A refused role receives 403. The allowed role receives another answer, such as 200, 404, or 422."""
    shared = PUBLIC | {("GET", "/api/me")}
    clients = {"customer": new_customer("Lina"), "admin": admin, "manager": manager}
    # The administrator can start a real import here, so this endpoint is checked with the flights tests.
    checked = set(endpoints) - shared - {("POST", "/api/flights/import")}
    for method, path in sorted(checked):
        allowed = [role for role, user in clients.items() if user.request(method, path).status_code != 403]
        assert len(allowed) == 1, (method, path, allowed)
        if re.match(r"/api/(airports|aircraft|flights)(/1)?$", path):
            assert allowed == ["admin"], (method, path)
        if path.startswith("/api/admins"):
            assert allowed == ["manager"], (method, path)
