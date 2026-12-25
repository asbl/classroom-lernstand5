"""Beitrag zu „Diagnose & Förderung“: Einstieg je Lerngruppe und Übernahme digitaler Testergebnisse."""

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse

from classroom_core.lernstand5 import BEREICHE, schultag
from classroom_frontend.classroom_konten import _cr_require
from classroom_frontend.diagnose_seiten import stand

from .lernstand import build_verzeichnis


def uebernehmbar(db, gid):
    """[(mitglied, Datum, Punkte)] für vollständige Tests mit den Bereichen und Punktzahlen des Lernstands."""
    spalten, werte = stand(db, gid)
    tests = {}
    for (test, kid), (titel, _) in spalten.items():
        tests.setdefault(test, {})[titel] = kid
    out = []
    for test, ids in tests.items():
        if set(ids) != {name for name, _ in BEREICHE}:
            continue
        for mid, in db.execute("SELECT id FROM classroom_mitglieder WHERE gruppe=? ORDER BY id", (gid,)).fetchall():
            eintraege = [werte.get((mid, test, ids[name])) for name, _ in BEREICHE]
            if any(e is None or e[1] != maximum for e, (_, maximum) in zip(eintraege, BEREICHE)):
                continue
            tage = [schultag(e[2]).isoformat() for e in eintraege]
            datum = max(tage)
            # Nur ein vollständig neuer Durchgang ist eine neue Erhebung: keine alten Werte mitnehmen.
            if not db.execute("SELECT 1 FROM classroom_lernstand5 WHERE mitglied=? AND datum>=?",
                              (mid, min(tage))).fetchone():
                out.append((mid, datum, [e[0] for e in eintraege]))
    return out


def basis_url(gid):
    return f"/classroom/gruppen/{gid}/erhebungen"


def beitrag(db, gid):
    links, abschnitt = [], ""
    if gid is not None:
        basis = basis_url(gid)
        links = [f'<a href="{basis}?ansicht=eingabe">Punkte eintragen</a>', f'<a href="{basis}">Auswertung</a>']
        if anzahl := len(uebernehmbar(db, gid)):
            abschnitt = (f'<form method="post" action="{basis}/uebernehmen"><p>Digitaler Test: {anzahl} neue Ergebnisse. '
                         '<button>Als Erhebung speichern</button></p></form>')
    if build_verzeichnis():
        gruppe = f"?gruppe={gid}" if gid is not None else ""
        links.append(f'<a href="/classroom/lernstand/{gruppe}">Förderhefte drucken</a>')
    karte = ('<section><h3>Lernstand 5 Mathematik</h3><p class="kmeta">5 Bereiche</p>'
             '<p>Geeignet zu Beginn von Klasse 5, um Förderbedarf bei Rechenarten, Operations- und Zahlverständnis '
             'zu erkennen.</p>'
             f'<div class="werkzeuge">{"".join(links)}</div></section>') if links else ""
    return karte, abschnitt


def registrieren(app):
    @app.post("/classroom/gruppen/{gid}/erhebungen/uebernehmen")
    async def uebernehmen(request: Request, gid: int):
        if app.state.settings.product != "classroom" or not 0 < gid < 2**63:
            return HTMLResponse("Nicht gefunden.", 404)
        if denied := _cr_require(request, app):
            return denied
        db = app.state.db
        with db:
            if not db.execute("""SELECT 1 FROM classroom_gruppen WHERE id=? AND lehrer_id=?
                    AND id NOT IN (SELECT gruppe FROM classroom_archiv)""",
                    (gid, request.state.lehrer_id)).fetchone():
                return HTMLResponse("Nicht gefunden.", 404)
            for mid, datum, punkte in uebernehmbar(db, gid):
                db.execute("""INSERT INTO classroom_lernstand5(mitglied,datum,subtraktion,multiplikation,division,
                    operationen,zahlen) VALUES(?,?,?,?,?,?,?) ON CONFLICT(mitglied,datum) DO NOTHING""",
                    (mid, datum, *punkte))
        return RedirectResponse(basis_url(gid), 303)
