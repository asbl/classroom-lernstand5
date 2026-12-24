"""Zugriff und Dateigrenzen der Förderhefte-App in einer frischen Instanz."""

from fastapi.testclient import TestClient

from classroom_frontend.main import create_app
from test_support import ADMIN_PASSWORT, classroom


def test_lernstand_nur_fuer_angemeldete_lehrkraefte(classroom, monkeypatch):
    root = classroom / "lernstand"
    root.mkdir()
    (root / "index.html").write_text('<body><div id="app"></div></body>')
    files = ("assets/index-Test.js", "assets/index-Test.css",
             "assets/worker-Test.js", "assets/DejaVuSans-test.ttf",
             "beispielbrief.pdf", "favicon.svg")
    for name in files + ("temp/klasse.xlsx", "assets/index.js.map", "secret.pdf"):
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(name)
    (root / "assets/leak.js").symlink_to(root / "temp/klasse.xlsx")
    url = "/classroom/lernstand/"
    with TestClient(create_app(), base_url="https://testserver", follow_redirects=False) as client:
        assert client.get(url).status_code == 404
        monkeypatch.setenv("OM_LERNSTAND_APP", str(root))
        assert url not in client.get("/classroom/diagnose").text
        for name in ("", *files):
            response = client.get(url + name)
            assert response.status_code == 303
            assert response.headers["location"] == "/classroom/login?ziel=lernstand"
        client.post("/classroom/login", data={"username": "admin", "password": ADMIN_PASSWORT})
        assert url in client.get("/classroom/diagnose").text
        page = client.get(url)
        assert page.status_code == 200
        assert 'href="/classroom"' in page.text and 'id="app"' in page.text
        assert 'href="/classroom/gruppen" target="_blank" rel="noopener"' in page.text
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        for name in files:
            response = client.get(url + name)
            assert response.text == name
            assert "no-store" in response.headers["cache-control"]
        for name in ("assets/leak.js", "assets/index.js.map", "temp/klasse.xlsx",
                     "secret.pdf", "assets/missing.js", "%2e%2e/secret.pdf"):
            assert client.get(url + name).status_code == 404
        client.app.state.db.execute("UPDATE classroom_lehrer SET aktiv=0")
        assert client.get(url + "catalog.json").status_code == 303
        (root / "index.html").unlink()
        assert client.get(url).status_code == 404
