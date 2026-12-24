"""Lernstand 5 mit Erhebungen, Förderung, Berichten, Assets und Förderhefte-App."""

from pathlib import Path

from fastapi.responses import FileResponse

from classroom_frontend import bereichskonten

from . import erhebungen
from .lernstand import build_verzeichnis, register_lernstand

STATIC = Path(__file__).parent / "static"
ASSETS = {
    "classroom-lernstand.css": "text/css",
    "classroom-lernstand.js": "text/javascript",
    "classroom-erhebungen.js": "text/javascript",
    "classroom-foerderbericht.css": "text/css",
    "classroom-foerderbericht.js": "text/javascript",
}


def _asset(name, media_type):
    async def liefern():
        return FileResponse(STATIC / name, media_type=media_type)
    return liefern


def register(app, host) -> None:
    bereichskonten.BEREICHE["lernstand"] = ("Lernstandserhebung", "/classroom/lernstand/")
    if hasattr(host, "diagnose"):   # Frontend mit der Seite „Diagnose & Förderung“
        from . import diagnose
        host.diagnose.append(diagnose.beitrag)
        diagnose.registrieren(app)
    else:
        host.menue["lernstand"] = lambda: "/classroom/lernstand/" if build_verzeichnis() else ""
    host.gruppenlinks.append(("erhebungen", "Lernstand 5 Mathematik"))
    register_lernstand(app)
    erhebungen.registrieren(app)
    for name, media_type in ASSETS.items():
        app.get("/" + name, include_in_schema=False)(_asset(name, media_type))
