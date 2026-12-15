"""
Converte o Sistema Rodoviário Estadual (shapefile oficial do DER/SP) na camada de
trechos usada pelo Painel Integrado.

Entrada : MALHA_RODOVIARIA.shp (SIRGAS 2000 / Policônica do Brasil)
          caminho padrão: ../malha_rodovias_municipais_sp/docs/Sistema Rodoviário Estadual/
          ou informe outro:  python gerar_malha_rodoviaria.py <caminho.shp>
Saída   : dados/painel/malha_rodoviaria.geojson (WGS84, geometria simplificada ~15 m)

Depois execute gerar_dados_painel.py, que associa cada sinistro ao subtrecho pela
rodovia e pelo km.
Requer: pip install pyshp pyproj
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapefile
from pyproj import CRS, Transformer

RAIZ = Path(__file__).resolve().parent
SHP_PADRAO = RAIZ.parent / "malha_rodovias_municipais_sp" / \
    "docs" / "Sistema Rodoviário Estadual" / "MALHA_RODOVIARIA.shp"
SAIDA = RAIZ / "dados" / "painel" / "malha_rodoviaria.geojson"
TOLERANCIA = 0.00014  # graus (~15 m)

PISTA = {
    "DUP": "Duplicada",
    "PAV": "Pavimentada (simples)",
    "PLAN": "Em obras / planejada",
    "IMP": "Implantada (não pavimentada)"}


def simplificar(pts, tol):
    """Douglas-Peucker iterativo."""
    if len(pts) < 3:
        return pts
    manter = np.zeros(len(pts), bool)
    manter[[0, -1]] = True
    pilha = [(0, len(pts) - 1)]
    while pilha:
        a, b = pilha.pop()
        if b <= a + 1:
            continue
        seg = pts[b] - pts[a]
        norma = np.hypot(*seg) or 1e-12
        rel = pts[a + 1:b] - pts[a]
        d = np.abs(seg[0] * rel[:, 1] - seg[1] * rel[:, 0]) / norma
        k = int(np.argmax(d))
        if d[k] > tol:
            manter[a + 1 + k] = True
            pilha += [(a, a + 1 + k), (a + 1 + k, b)]
    return pts[manter]


def main():
    shp = Path(sys.argv[1]) if len(sys.argv) > 1 else SHP_PADRAO
    leitor = shapefile.Reader(str(shp), encoding="utf-8")
    crs = CRS.from_wkt(shp.with_suffix(".prj").read_text(encoding="utf-8"))
    tr = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    feicoes = []
    for forma, reg in zip(leitor.shapes(), leitor.records()):
        r = reg.as_dict()
        pts = np.asarray(forma.points, float)
        if len(pts) == 0:
            continue
        lon, lat = tr.transform(pts[:, 0], pts[:, 1])
        ll = np.column_stack([lon, lat])
        partes = list(forma.parts) + [len(pts)]
        linhas = []
        for a, b in zip(partes[:-1], partes[1:]):
            s = simplificar(ll[a:b], TOLERANCIA)
            if len(s) >= 2:
                linhas.append(np.round(s, 5).tolist())
        if not linhas:
            continue
        kmi, kmf = sorted([float(r["KmInicial"] or 0), float(r["KmFinal"] or 0)])
        feicoes.append({
            "type": "Feature",
            "geometry": {"type": "MultiLineString", "coordinates": linhas} if len(linhas) > 1
            else {"type": "LineString", "coordinates": linhas[0]},
            "properties": {
                "i": len(feicoes), "id": r["Subtrecho"], "rod": r["Rodovia"],
                "kmi": kmi, "kmf": kmf,
                "ext": round(float(r["Extensao"] or (kmf - kmi)), 2), "tipo": r["TipoRodovi"],
                "adm": r["Administra"], "cons": r["Conservado"],
                "pista": PISTA.get(r["TipoPista"], r["TipoPista"]),
                "jur": r["Jurisdicao"], "denom": r["Denominaca"], "mun": r["Municipio"],
                "dr": f'{r["CodRegiona"]} {r["SedeRegion"]}'.strip(),
                "urb": r["PerimetroU"] == "Sim",
                "ini": r["DescricaoI"], "fim": r["DescricaoF"],
            },
        })
    datas = [str(rec["DataAtuali"]) for rec in leitor.records() if rec["DataAtuali"]]
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({
        "type": "FeatureCollection",
        "metadata": {"fonte": "DER/SP — Sistema Rodoviário Estadual (MALHA_RODOVIARIA.shp)",
                     "atualizado_ate": max(datas) if datas else None, "subtrechos": len(feicoes)},
        "features": feicoes}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(feicoes)} subtrechos -> {SAIDA} ({SAIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
