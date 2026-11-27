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


def write_md(rows, path):
    import collections
    from datetime import date
    com = [r for r in rows if r["highway"]]
    sem = [r for r in rows if not r["highway"]]
    hw = collections.Counter(r["highway"] for r in com)
    cnt = lambda k: ", ".join(f"{a} ({n})" for a, n in collections.Counter(r[k] for r in rows).most_common())
    L = ["# Rede Monte Carlo: localização dos postos", "",
         "> **Finalidade:** documento de referência para alimentar uma base de conhecimento. Lista a localização "
         "(latitude e longitude) dos postos da Rede Monte Carlo, com ênfase nos postos das principais rodovias.", "",
         "## Resumo", "",
         f"- A Rede Monte Carlo conta com **{len(rows)} postos**; **{len(com)}** estão em rodovias identificadas e "
         f"**{len(sem)}** em vias urbanas ou sem rodovia identificada.",
         f"- Estados: {cnt('uf')}.", f"- Bandeiras: {cnt('brand')}.", "",
         "### Postos por rodovia", "", "| Rodovia | Postos |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in hw.most_common()]
    L += ["", "## Como ler os dados", "",
          "- **Latitude / Longitude:** graus decimais (WGS84), decodificados do Plus Code de cada unidade. "
          "O link «abrir» leva ao ponto no Google Maps.",
          f"- **Fonte:** planilha oficial de unidades da rede (Plus Codes). Gerado em {date.today():%d/%m/%Y}.",
          "- Não contém preços, CNPJ, e-mails nem dados de funcionários.", "",
          "## Postos em rodovias", "", "| # | Posto | Bandeira | Cidade/UF | Rodovia | Latitude | Longitude | Mapa |",
          "|---|---|---|---|---|---|---|---|"]
    def line(i, r, hwcol=True):
        return (f"| {i} | {r['name']} | {(r['brand'] or '').title()} | {r['city']}/{r['uf']} | "
                + (f"{r['highway']} | " if hwcol else "")
                + f"{r['lat']:.6f} | {r['lon']:.6f} | [abrir](https://maps.google.com/?q={r['lat']:.6f},{r['lon']:.6f}) |")
    L += [line(i, r) for i, r in enumerate(sorted(com, key=lambda r: (r["highway"], r["uf"], r["city"], r["name"])), 1)]
    L += ["", "## Postos urbanos ou sem rodovia identificada", "",
          "| # | Posto | Bandeira | Cidade/UF | Latitude | Longitude | Mapa |", "|---|---|---|---|---|---|---|"]
    L += [line(i, r, False) for i, r in enumerate(sorted(sem, key=lambda r: (r["uf"], r["city"], r["name"])), 1)]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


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
    write_md(rows, out / "postos.md")
    print(f"{len(rows)} posto(s) -> {out}/postos.kml e {out}/postos.csv")


if __name__ == "__main__":
    main()
