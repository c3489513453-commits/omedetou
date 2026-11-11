import re
from dataclasses import replace
from html.parser import HTMLParser
from pathlib import Path

from fastapi.testclient import TestClient

from omedetou_admin.app import create_app
from omedetou_admin.config import Settings


STATIC_ROOT = Path(__file__).parents[2] / "src" / "omedetou_admin" / "static"


def test_admin_static_assets_use_one_cache_busting_version() -> None:
    index = (STATIC_ROOT / "index.html").read_text(encoding="utf-8")
    app = (STATIC_ROOT / "app.js").read_text(encoding="utf-8")
    versions = [
        re.search(r'/static/app\.js\?v=([\w.-]+)', index),
        re.search(r'/static/styles\.css\?v=([\w.-]+)', index),
        re.search(r'/static/textbook-workspace\.css\?v=([\w.-]+)', index),
        re.search(r'/static/processing-workspace\.css\?v=([\w.-]+)', index),
        re.search(r'/static/basic-content\.css\?v=([\w.-]+)', index),
        re.search(r'/static/management-pages\.css\?v=([\w.-]+)', index),
        re.search(r'/static/card-detail\.css\?v=([\w.-]+)', index),
        re.search(r"\./usage-card-tabs\.js\?v=([\w.-]+)", app),
        re.search(r"\./content-workspace\.js\?v=([\w.-]+)", app),
        re.search(r"\./components\.js\?v=([\w.-]+)", app),
        re.search(r"\./api\.js\?v=([\w.-]+)", app),
        re.search(r"\./audio-ui\.js\?v=([\w.-]+)", app),
        re.search(r"\./puzzle-ui\.js\?v=([\w.-]+)", app),
        re.search(r"\./users-ui\.js\?v=([\w.-]+)", app),
    ]
    versions.append(re.search(r"\./card-json-preview\.js\?v=([\w.-]+)", app))
    assert all(versions)
    assert {item.group(1) for item in versions} == {"20261111-card-three-columns"}
    users = (STATIC_ROOT / "users-ui.js").read_text(encoding="utf-8")
    puzzle = (STATIC_ROOT / "puzzle-ui.js").read_text(encoding="utf-8")
    assert re.search(r"\./api\.js\?v=20261111-card-three-columns", puzzle)
    assert re.search(r"\./api\.js\?v=20261111-card-three-columns", users)


def test_admin_html_is_not_cached(runtime_root: Path) -> None:
    with TestClient(create_app(Settings.from_env(project_root=runtime_root))) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


class ShellParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.configs = []
        self.links = []
        self.injected_tags = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "data-public-origin" in values:
            self.configs.append(values["data-public-origin"])
        if tag == "a":
            self.links.append(values.get("href"))
        if tag == "img" or "onerror" in values:
            self.injected_tags.append(tag)


def test_local_admin_shell_injects_only_escaped_inert_config(runtime_root: Path) -> None:
    origin = 'https://learning.example/"\'><img src=x onerror=evil>&'
    settings = replace(Settings.from_env(project_root=runtime_root), public_origin=origin)
    with TestClient(create_app(settings)) as client:
        response = client.get("/")
    parser = ShellParser()
    parser.feed(response.text)
    assert response.status_code == 200
    assert parser.configs == [origin]
    assert parser.injected_tags == []
    assert "#/users" in parser.links and "#/dev-mail" in parser.links
    assert response.headers["cache-control"] == "no-store"


def test_local_admin_shell_injects_configured_learning_origin(runtime_root: Path) -> None:
    origin = "https://learning.example:9443"
    with TestClient(create_app(replace(Settings.from_env(runtime_root), public_origin=origin))) as client:
        parser = ShellParser()
        parser.feed(client.get("/").text)
    assert parser.configs == [origin]
