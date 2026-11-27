#!/usr/bin/env python3
"""Aplica data/rodovias.json (nome do posto -> rodovia) ao banco e ao seed.json e refaz as rotas.

Uso: python apply_rodovias.py        (usa DB_PATH, como o server.py)
Edite data/rodovias.json para corrigir/incluir rodovias; rode de novo. Postos que não estão
no arquivo mantêm a rodovia atual. rebuild_from_pluscodes.py também respeita este arquivo.
"""
import json

import import_kml
import server

MAP = server.ROOT / "data" / "rodovias.json"


def load():
    return json.loads(MAP.read_text(encoding="utf-8")) if MAP.exists() else {}


def main():
    m = load()
    server.init_db()
    server.load_seed()
    with server.db() as con:
        n = 0
        for name, hw in m.items():
            n += con.execute("UPDATE stations SET highway=? WHERE name=? AND active=1", (hw, name)).rowcount
        routes = import_kml.build_routes(con)
        print(f"{n} posto(s) atualizado(s) no banco; {routes} rota(s) por rodovia refeitas.")
    seed = server.ROOT / "data" / "seed.json"
    d = json.loads(seed.read_text(encoding="utf-8"))
    for s in d["stations"]:
        s["highway"] = m.get(s["name"], s["highway"])
    with server.db() as con:  # rotas do banco -> seed (índices pela ordem dos postos do seed)
        idx = {s["name"]: i for i, s in enumerate(d["stations"])}
        d["routes"] = []
        for r in con.execute("SELECT * FROM routes ORDER BY id"):
            st = [idx[x["name"]] for x in con.execute(
                "SELECT s.name FROM route_stations rs JOIN stations s ON s.id=rs.station_id "
                "WHERE rs.route_id=? ORDER BY rs.position", (r["id"],)) if x["name"] in idx]
            if len(st) >= 2:
                d["routes"].append({"name": r["name"], "highway": r["highway"], "stations": st})
    seed.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("seed.json atualizado.")


if __name__ == "__main__":
    main()
