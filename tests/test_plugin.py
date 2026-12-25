"""Entry Point, Paketdaten und Abschalter des installierten Lernstand-Plugins."""
import ast
from importlib.metadata import entry_points
from pathlib import Path

from fastapi.testclient import TestClient

from classroom_core.config import Settings
from classroom_frontend.main import create_app
from classroom_lernstand5 import plugin
from test_support import (classroom, _catalog, _create, _login, _publish, _publish_view)


def test_entry_point():
    treffer = [ep for ep in entry_points(group="classroom.plugins") if ep.name == "lernstand"]
    assert len(treffer) == 1
    assert treffer[0].load() is plugin.register


def test_package_data():
    static = Path(plugin.__file__).parent / "static"
    for name in plugin.ASSETS:
        assert (static / name).is_file()


def _seiten(client, gid):
    return {pfad: client.get(pfad, follow_redirects=False) for pfad in (
        "/classroom", "/classroom/diagnose", f"/classroom/gruppen/{gid}", "/classroom/plugins", "/classroom/ansichten")}


def test_plugin_laesst_sich_abschalten(classroom, monkeypatch):
    build = classroom / "lernstand-build"
    build.mkdir()
    (build / "index.html").write_text("<body></body>")
    (build / "catalog.json").write_text("{}")
    monkeypatch.setenv("OM_LERNSTAND_APP", str(build))
    _publish(classroom, Settings.from_env(), _catalog("kurs-test", "Kapitel", kind="course"))
    gid, vid = 1, None
    for schalter in ("", "-lernstand"):
        monkeypatch.setenv("OM_PLUGINS", schalter)
        with TestClient(create_app(), base_url="https://classroom.example.org") as client:
            _login(client)
            db = client.app.state.db
            if vid is None:
                assert client.post("/classroom/gruppen", data={"name": "5a"}).is_success
                vid = _create(client, "course", "kurs-test", "Testkurs")
                _publish_view(client, "course", vid)
                assert client.post(f"/classroom/gruppen/{gid}", data={"aktion": "verbinden", "id": vid}).is_success
            seiten = _seiten(client, gid)
            assert all(r.status_code == 200 for r in seiten.values()), {k: r.status_code for k, r in seiten.items()}
            html = "".join(r.text for r in seiten.values())
            ziel = client.get(f"/classroom/gruppen/{gid}/erhebungen")
            aktiv = not schalter
            assert ziel.status_code == (200 if aktiv else 404)
            for spur in ("/erhebungen", "/classroom/lernstand/"):
                assert (spur in html) == aktiv, spur
            assert ("abgeschaltet" in seiten["/classroom/plugins"].text) != aktiv
            assert db.execute("SELECT 1 FROM classroom_views WHERE id=?", (vid,)).fetchone()
            assert client.post("/classroom/logout", follow_redirects=False).status_code == 303


def test_frontend_imports_bleiben_hinter_der_plugin_api():
    verstöße = []
    for pfad in Path(plugin.__file__).parent.rglob("*.py"):
        for knoten in ast.walk(ast.parse(pfad.read_text(encoding="utf-8"))):
            if isinstance(knoten, ast.ImportFrom) and (knoten.module or "").startswith("classroom_frontend"):
                if knoten.module != "classroom_frontend.plugin_api" or any(
                        alias.name.startswith("_") for alias in knoten.names):
                    verstöße.append(f"{pfad.name}:{knoten.lineno}")
            elif isinstance(knoten, ast.Import):
                for alias in knoten.names:
                    if alias.name.startswith("classroom_frontend") and alias.name != "classroom_frontend.plugin_api":
                        verstöße.append(f"{pfad.name}:{knoten.lineno}")
    assert not verstöße
