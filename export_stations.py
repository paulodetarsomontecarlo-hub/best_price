#!/usr/bin/env python3
"""Exporta os postos com coordenadas para KML (Google My Maps / Google Earth) e CSV.

Uso: python3 export_stations.py [pasta-de-saida]     (padrão: exports/)
No Google My Maps: Criar novo mapa -> Importar -> escolha postos.kml (ou postos.csv).
"""
import csv
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import server

COLS = ["name", "brand", "category", "city", "uf", "highway", "lat", "lon", "geo_quality", "address"]


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "exports")
    out.mkdir(parents=True, exist_ok=True)
    server.init_db()
    server.load_seed()
    with server.db() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM stations WHERE active=1 AND lat IS NOT NULL ORDER BY uf, city, name")]
    with open(out / "postos.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    pms = []
    for r in rows:
        desc = " | ".join(x for x in (r["brand"], r["category"], r["highway"],
                                       "posição aproximada" if r["geo_quality"] == "approx" else "") if x)
        pms.append(f"<Placemark><name>{escape(r['name'])}</name>"
                   f"<description>{escape(desc + chr(10) + (r['city'] or '') + '-' + (r['uf'] or ''))}</description>"
                   f"<Point><coordinates>{r['lon']},{r['lat']},0</coordinates></Point></Placemark>")
    (out / "postos.kml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
        "<name>Postos</name>" + "".join(pms) + "</Document></kml>", encoding="utf-8")
    print(f"{len(rows)} posto(s) -> {out}/postos.kml e {out}/postos.csv")


if __name__ == "__main__":
    main()
