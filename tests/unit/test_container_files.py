"""Unit tests: the files that run the application in two containers.

They read the files as text, so Docker is not needed.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def service_text(name):
    """The part of compose.yaml that belongs to one service."""
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    return re.search(rf"^  {name}:\n((?:    .*\n|\n)+)", compose, re.MULTILINE).group(1)


def test_only_the_frontend_can_be_opened_from_outside():
    assert "ports:" in service_text("frontend")
    assert "ports:" not in service_text("backend")


def test_nginx_passes_the_api_to_the_port_of_the_backend():
    nginx = (ROOT / "docker" / "nginx.conf").read_text(encoding="utf-8")
    backend = (ROOT / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")
    port = re.search(r"^EXPOSE (\d+)$", backend, re.MULTILINE).group(1)
    assert f"proxy_pass http://backend:{port};" in nginx
    assert f'"--port", "{port}"' in backend


def test_the_database_is_in_the_volume_and_the_backend_is_not_root():
    backend = (ROOT / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")
    folder = re.search(r"^VOLUME (\S+)$", backend, re.MULTILINE).group(1)
    assert f"FLIGHT_DB={folder}/" in backend
    assert f"database:{folder}" in service_text("backend")
    assert re.search(r"^USER (?!root)\w+$", backend, re.MULTILINE)


def test_the_containers_copy_only_existing_files():
    for name in ("backend", "frontend"):
        dockerfile = (ROOT / "docker" / f"{name}.Dockerfile").read_text(encoding="utf-8")
        for source in re.findall(r"^COPY (\S+) ", dockerfile, re.MULTILINE):
            assert (ROOT / source).exists(), source


def test_nginx_shows_the_page_for_an_unknown_address():
    nginx = (ROOT / "docker" / "nginx.conf").read_text(encoding="utf-8")
    page = re.search(r"error_page 404 /(\S+);", nginx).group(1)
    assert (ROOT / "src" / "web" / page).is_file()
