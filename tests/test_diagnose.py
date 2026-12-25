"""Digitaler Test wird zur Erhebung."""

import json

from fastapi.testclient import TestClient

from classroom_core.lernstand5 import BEREICHE
from classroom_frontend.main import create_app

from test_support import classroom, _login  # noqa: F401


def test_digitaler_test_als_erhebung(classroom):  # noqa: F811
    with TestClient(create_app(), base_url="https://classroom.example.org") as client:
        _login(client)
        db = client.app.state.db
        client.post("/classroom/gruppen", data={"name": "5a"})
        client.post("/classroom/gruppen/1", data={"aktion": "hinzufuegen", "kuerzel": "Fuchs\nIgel"})
        positionen = [{"titel": name, "url": "/classroom/test/klasse-05/s", "klasse": "klasse-05",
                       "diagnose": {"test": "klasse-05/s", "id": str(i)}} for i, (name, _) in enumerate(BEREICHE)]
        with db:
            db.execute("INSERT INTO classroom_auftraege(lehrer_id,code_hash,titel,modus,positionen,expires,created) "
                       "VALUES(1,'x','Diagnose','code',?,'2099-01-01','2026-12-01')", (json.dumps(positionen),))
            db.execute("INSERT INTO classroom_gruppenauftraege(auftrag,gruppe) VALUES(1,1)")
            db.execute("INSERT INTO classroom_pseudonyme(auftrag_id,pseudonym,quelle,created) "
                       "VALUES(1,'Fuchs','gruppe','2026-12-01')")
            for pos, (_, maximum) in enumerate(BEREICHE):
                db.execute("INSERT INTO classroom_runden(pseudonym_id,pos,runde,erstellt,daten) VALUES(1,?,?,?,?)",
                           (pos, "diagnose", "2026-12-02T09:00:00+00:00",
                            json.dumps({"bearbeitet": maximum, "geloest": maximum - 1})))
        seite = client.get("/classroom/diagnose").text
        assert "Lernstand 5 Mathematik" in seite and "Geeignet zu Beginn von Klasse 5" in seite and "1 neue Ergebnisse" in seite
        client.post("/classroom/gruppen/1/erhebungen/uebernehmen")
        assert [tuple(r) for r in db.execute("SELECT datum,subtraktion,zahlen FROM classroom_lernstand5")] == [
            ("2026-12-02", 3, 13)]
        assert "neue Ergebnisse" not in client.get("/classroom/diagnose").text
