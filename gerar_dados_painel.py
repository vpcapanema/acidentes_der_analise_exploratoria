"""
Gera os dados do Painel Integrado (painel.html) a partir da raspagem do Power BI.

Entradas : dados/powerbi/*.csv (raspar_powerbi_der.py) e dados/ibge/ (malha municipal IBGE)
Saídas   : dados/painel/painel_dados.json   (eventos, veículos e vítimas, formato colunar)
           dados/painel/municipios_sp.geojson (malha municipal simplificada para o mapa)

Enriquecimentos em relação ao BI de origem:
  * eventos sem coordenada recebem a posição do marco quilométrico SIRGEO mais próximo
    da mesma rodovia (até 2 km de diferença);
  * cada evento recebe o município (cruzamento espacial ponto-em-polígono com a malha IBGE);
  * vítimas e veículos são ligados ao evento pelo protocolo, para filtragem cruzada;
  * a planilha Sinistros_DER_2026.xlsx (DER/SP) traz a coordenada GPS de cada sinistro de
    jan-out/2026: ela substitui a coordenada do BI nesse período (geo = 3);
  * o subtrecho da malha é definido pela posição: para sinistros com coordenada GPS, vale o
    subtrecho mais próximo (mesma rodovia, até 150 m); nos demais, rodovia + km.
  As planilhas Acidentes_DER_2023/2024/2025.xlsx não têm coordenadas; servem de conferência
  (contagem por ano) contra a base do BI.
"""
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
ORIGEM = RAIZ / "dados" / "powerbi"
IBGE = RAIZ / "dados" / "ibge"
SAIDA = RAIZ / "dados" / "painel"
PLANILHA_GPS = RAIZ / "Sinistros_DER_2026.xlsx"
PLANILHAS_ANO = {2023: "Acidentes_DER_2023.xlsx", 2024: "Acidentes_DER_2024.xlsx",
                 2025: "Acidentes_DER_2025.xlsx", 2026: "Sinistros_DER_2026.xlsx"}
RAIO_GPS_M = 150  # distância máxima (m) entre a coordenada e o subtrecho para valer a posição

VEICULOS = [  # coluna no BI -> chave curta
    ("AUTOMÓVEL/UTILITÁRIO", "auto"), ("MOTOCICLETA", "moto"), ("CAMINHÃO", "cam"),
    ("UTILITÁRIOS", "util"), ("ÔNIBUS/MICROÔNIBUS", "onib"), ("BICICLETA", "bici"),
    ("TRATOR", "trat"), ("EVADIDO", "evad")]
CLASSES = ["Sinistro Sem Vítima", "Sinistro Com Vítima", "Sinistro Com Vítima Fatal"]
SENTIDOS = {"Leste/Oeste": "Leste / Oeste", "Norte/Sul": "Norte / Sul", "-": "Sem Informação",
            "SI": "Sem Informação", "Pista Direta": "Pista Direita"}


def codificar(serie, ordem=None):
    """Codifica uma série como índices de um dicionário (ordenado)."""
    valores = ordem or sorted(serie.dropna().unique().tolist(), key=str)
    mapa = {v: i for i, v in enumerate(valores)}
    return valores, serie.map(mapa).fillna(-1).astype(int).tolist()


def norm_rodovia(s):
    return re.sub(r"^\d+\s+", "", str(s)).replace(" ", "").upper()


def preencher_coordenadas(ev):
    km = pd.read_csv(ORIGEM / "sirgeo_km.csv")
    km["chave"] = km.Rodovia.map(norm_rodovia)
    km = km.dropna(subset=["Latitude", "Longitude"])
    grupos = {k: g.sort_values("Km") for k, g in km.groupby("chave")}
    ev["geo"] = np.where(ev.SIRGEO_LAT.notna(), 0, 2)
    for i in ev.index[ev.SIRGEO_LAT.isna()]:
        g = grupos.get(norm_rodovia(ev.at[i, "RODOVIA"]))
        if g is None or pd.isna(ev.at[i, "KM"]):
            continue
        j = (g.Km - ev.at[i, "KM"]).abs().idxmin()
        if abs(g.at[j, "Km"] - ev.at[i, "KM"]) <= 2:
            ev.at[i, "SIRGEO_LAT"] = g.at[j, "Latitude"]
            ev.at[i, "SIRGEO_Long"] = g.at[j, "Longitude"]
            ev.at[i, "geo"] = 1
    return ev


def aplicar_planilha_gps(ev):
    """Coordenadas GPS da planilha 2026 substituem as do BI (geo = 3)."""
    ev["gps"] = False
    if not PLANILHA_GPS.exists():
        return ev
    x = pd.read_excel(PLANILHA_GPS, usecols=["Evento", "Latitude", "Longitude"])
    x = x.dropna(subset=["Evento", "Latitude", "Longitude"])
    x["PROTOCOLO"] = x.Evento.astype("int64").astype(str)
    x = x.drop_duplicates("PROTOCOLO").set_index("PROTOCOLO")
    ok = ev.PROTOCOLO.isin(x.index)
    ev.loc[ok, "SIRGEO_LAT"] = ev.loc[ok, "PROTOCOLO"].map(x.Latitude).to_numpy()
    ev.loc[ok, "SIRGEO_Long"] = ev.loc[ok, "PROTOCOLO"].map(x.Longitude).to_numpy()
    ev.loc[ok, "geo"] = 3
    ev.loc[ok, "gps"] = True
    print(f"coordenada GPS da planilha 2026 aplicada a {int(ok.sum())} sinistros")
    return ev


def conferir_planilhas(ev):
    """Compara o total por ano das planilhas do DER com a base do BI (apenas informa)."""
    for ano, nome in PLANILHAS_ANO.items():
        arq = RAIZ / nome
        if not arq.exists():
            continue
        aba = {2023: "Base de Dados", 2024: "Base de Dados", 2025: 0, 2026: "Sinistros"}[ano]
        x = pd.read_excel(arq, sheet_name=aba, usecols=["Data Abertura"])
        fim = pd.to_datetime(x["Data Abertura"]).max().normalize()
        bi = ev[(ev.ANO == ano) & (ev.DATA_ABERTURA <= fim.value // 10 ** 6 + 86399999)]
        print(f"conferência {ano}: planilha {len(x)} x BI {len(bi)} (até {fim:%d/%m/%Y})")


def distancia_m(lon, lat, pts):
    """Menor distância (m) do ponto à polilinha pts (colunas lon, lat)."""
    k = 111320.0
    c = np.cos(np.radians(lat))
    ax, ay = (pts[:-1, 0] - lon) * c * k, (pts[:-1, 1] - lat) * k
    bx, by = (pts[1:, 0] - lon) * c * k, (pts[1:, 1] - lat) * k
    dx, dy = bx - ax, by - ay
    l2 = np.where(dx * dx + dy * dy == 0, 1e-9, dx * dx + dy * dy)
    t = np.clip(-(ax * dx + ay * dy) / l2, 0, 1)
    return float(np.hypot(ax + t * dx, ay + t * dy).min())


def _aneis(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [[np.asarray(anel) for anel in poly] for poly in polys]


def _dentro(px, py, anel):
    x, y = anel[:, 0], anel[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    res = np.zeros(px.shape, bool)
    for a, b, c, d in zip(x, y, x2, y2):
        cruza = ((b > py) != (d > py)) & (px < (c - a) * (py - b) / ((d - b) or 1e-12) + a)
        res ^= cruza
    return res


def atribuir_municipios(ev):
    malha = json.loads((IBGE / "municipios_sp_ibge.geojson").read_text(encoding="utf-8"))
    nomes = {str(m["id"]): m["nome"] for m in
             json.loads((IBGE / "municipios_sp_nomes.json").read_text(encoding="utf-8"))}
    lon, lat = ev.SIRGEO_Long.to_numpy(float), ev.SIRGEO_LAT.to_numpy(float)
    mun = np.full(len(ev), -1)
    codigos = []
    for k, f in enumerate(malha["features"]):
        cod = f["properties"]["codarea"]
        codigos.append(cod)
        for poly in _aneis(f["geometry"]):
            ext = poly[0]
            cand = np.where((mun < 0) & (lon >= ext[:, 0].min()) & (lon <= ext[:, 0].max())
                            & (lat >= ext[:, 1].min()) & (lat <= ext[:, 1].max()))[0]
            if not len(cand):
                continue
            ok = _dentro(lon[cand], lat[cand], ext)
            for buraco in poly[1:]:
                ok &= ~_dentro(lon[cand], lat[cand], buraco)
            mun[cand[ok]] = k
    # pontos na faixa de divisa (fora de todos os polígonos): município mais próximo pelo centróide
    cent = np.array([np.concatenate([p[0] for p in _aneis(f["geometry"])]).mean(axis=0)
                     for f in malha["features"]])
    sem = np.where((mun < 0) & ~np.isnan(lon))[0]
    for i in sem:
        mun[i] = int(np.argmin((cent[:, 0] - lon[i]) ** 2 + (cent[:, 1] - lat[i]) ** 2))
    ev["mun"] = mun
    # malha simplificada para o mapa (coordenadas com 4 casas ≈ 11 m)
    for k, f in enumerate(malha["features"]):
        f["properties"] = {"i": k, "cod": codigos[k], "nome": nomes.get(codigos[k], codigos[k])}
        f["geometry"]["coordinates"] = json.loads(
            json.dumps(f["geometry"]["coordinates"]), parse_float=lambda v: round(float(v), 4))
    (SAIDA / "municipios_sp.geojson").write_text(
        json.dumps(malha, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return ev, [nomes.get(c, c) for c in codigos], codigos


def atribuir_subtrechos(ev):
    """Liga cada sinistro ao subtrecho da malha do DER pela rodovia e km (desempate: distância)."""
    arq = SAIDA / "malha_rodoviaria.geojson"
    if not arq.exists():
        print("AVISO: malha_rodoviaria.geojson ausente — rode gerar_malha_rodoviaria.py")
        ev["seg"] = -1
        return ev
    feats = json.loads(arq.read_text(encoding="utf-8"))["features"]
    por_rod = {}
    for f in feats:
        p = f["properties"]
        c = f["geometry"]["coordinates"]
        partes = c if f["geometry"]["type"] == "LineString" else [q for seg_l in c for q in seg_l]
        pts = np.asarray(partes)
        por_rod.setdefault(norm_rodovia(p["rod"]), []).append(
            (p["i"], p["kmi"], p["kmf"], p["tipo"] == "Eixo", pts))
    seg = np.full(len(ev), -1)
    por_gps = np.zeros(len(ev), bool)
    for i, (rod, km, lat, lon, gps) in enumerate(
            zip(ev.RODOVIA, ev.KM, ev.SIRGEO_LAT, ev.SIRGEO_Long, ev.gps)):
        cands = por_rod.get(norm_rodovia(rod))
        if not cands:
            continue
        if gps and not pd.isna(lat):  # posição real: subtrecho mais próximo da coordenada
            dist = [(distancia_m(lon, lat, c[4]), not c[3], c) for c in cands]
            d, _, c = min(dist, key=lambda x: (round(x[0]), x[1]))
            if d <= RAIO_GPS_M:
                seg[i] = c[0]
                por_gps[i] = True
                continue
        if pd.isna(km):
            continue
        dentro = [c for c in cands if c[1] - 1e-6 <= km <= c[2] + 1e-6]
        if not dentro:
            perto = [(min(abs(km - c[1]), abs(km - c[2])), c) for c in cands]
            d, c = min(perto, key=lambda x: x[0])
            dentro = [c] if d <= 1 else []
        if not dentro:
            continue
        if len(dentro) > 1 and not pd.isna(lat):
            dentro.sort(key=lambda c: (
                np.min((c[4][:, 0] - lon) ** 2 + (c[4][:, 1] - lat) ** 2), not c[3]))
        seg[i] = dentro[0][0]
    ev["seg"] = seg
    ev["seg_gps"] = por_gps
    print(f"sinistros ligados a subtrechos da malha: {(seg >= 0).mean():.1%} "
          f"({int(por_gps.sum())} pela coordenada GPS)")
    return ev


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    ev = pd.read_csv(ORIGEM / "eventos.csv", dtype={"PROTOCOLO": str})
    vei = pd.read_csv(ORIGEM / "veiculos.csv", dtype={"PROTOCOLO": str})
    vit = pd.read_csv(ORIGEM / "vitimas.csv", dtype={"Protocolo": str})
    extracao = json.loads((ORIGEM / "extracao.json").read_text(encoding="utf-8"))

    ev = ev.drop_duplicates("PROTOCOLO").reset_index(drop=True)
    ev["SENTIDO"] = ev.SENTIDO.replace(SENTIDOS).fillna("Sem Informação")
    ev["REGIONAL"] = ev.REGIONAL_AJUS.where(ev.REGIONAL_AJUS.str.startswith("CGR", na=False),
                                            "Sem informação")
    ev["TIPO SINISTRO"] = ev["TIPO SINISTRO"].fillna("Sem informação")
    ev["UBA"] = ev.UBA.fillna("Sem informação")
    ev = preencher_coordenadas(ev)
    ev = aplicar_planilha_gps(ev)
    conferir_planilhas(ev)
    ev, mun_nomes, mun_cod = atribuir_municipios(ev)
    ev = atribuir_subtrechos(ev)

    vei = vei.drop_duplicates("PROTOCOLO").set_index("PROTOCOLO")
    ev = ev.join(vei[[c for c, _ in VEICULOS]], on="PROTOCOLO")
    for c, _ in VEICULOS:
        ev[c] = ev[c].fillna(0).astype(int)

    minutos = (ev.DATA_ABERTURA // 60000).astype(int)
    dic = {}
    dic["rod"], rod = codificar(ev.RODOVIA)
    dic["tipo"], tipo = codificar(ev["TIPO SINISTRO"])
    dic["sent"], sent = codificar(ev.SENTIDO)
    dic["reg"], reg = codificar(ev.REGIONAL)
    dic["uba"], uba = codificar(ev.UBA)
    dic["cls"], cls = codificar(ev["CLASSIFICAÇÃO DO SINISTRO"], CLASSES)
    dic["mun"] = mun_nomes
    dic["mun_cod"] = mun_cod
    dic["veic"] = [{"k": k, "rotulo": c.title().replace("/", " / ")} for c, k in VEICULOS]

    def esc(s, f):
        return [None if pd.isna(v) else int(round(v * f)) for v in s]

    dados_ev = {
        "prot": ev.PROTOCOLO.tolist(), "t": minutos.tolist(), "rod": rod,
        "km": esc(ev.KM, 10), "sent": sent, "tipo": tipo, "cls": cls,
        "L": ev.LEVE.astype(int).tolist(), "G": ev.GRAVE.astype(int).tolist(),
        "F": ev.FATAL.astype(int).tolist(), "reg": reg, "uba": uba,
        "mun": ev.mun.astype(int).tolist(), "lat": esc(ev.SIRGEO_LAT, 1e5),
        "lon": esc(ev.SIRGEO_Long, 1e5), "geo": ev.geo.astype(int).tolist(),
        "seg": ev.seg.astype(int).tolist(),
    }
    for c, k in VEICULOS:
        dados_ev["v_" + k] = ev[c].tolist()

    # vítimas (cadastro individual do SIGOR — cobertura a partir de jun/2025)
    idx = pd.Series(range(len(ev)), index=ev.PROTOCOLO)
    vit = vit[vit.Protocolo.isin(idx.index)].copy()
    vit["ev"] = vit.Protocolo.map(idx)
    dic["grav"], grav = codificar(vit.Gravidade, ["Vítima Leve", "Vítima Grave", "Vítima Fatal"])
    dic["tveic"], tveic = codificar(vit.Tipo_Veiculo.fillna("Não informado"))
    dic["tvit"], tvit = codificar(vit["TIPO DE VÍTIMA"].fillna("Não informado"))

    def tri(s): return s.map({1.0: 1, 0.0: 0}).fillna(
        2).astype(int).tolist()  # 1 sim, 0 não, 2 s/ info
    dados_vit = {"ev": vit.ev.astype(int).tolist(), "grav": grav, "tveic": tveic, "tvit": tvit,
                 "cinto": tri(vit.UsavaCinto), "capacete": tri(vit.UsavaCapacete),
                 "sexo": vit.AuxSexoId.map({1.0: 1, 2.0: 2}).fillna(0).astype(int).tolist()}
    dic["sexo"] = ["Não informado", "Feminino", "Masculino"]

    meta = {
        "gerado_em": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "fonte": "Painel de Sinistros e Vítimas — DER/SP (Power BI público, base SIGOR)",
        "fonte_url": extracao["fonte"], "extraido_em": extracao["extraido_em"],
        "ultimo_registro": int(minutos.max()), "n_eventos": len(ev), "n_vitimas_cad": len(vit),
        "geo": {"original": int((ev.geo == 0).sum()), "km_sirgeo": int((ev.geo == 1).sum()),
                "sem": int((ev.geo == 2).sum()),
                "gps": int((ev.geo == 3).sum()), "seg_gps": int(ev.seg_gps.sum())},
        "vitimas_cad_desde": int(minutos[vit.ev].min()) if len(vit) else None,
    }
    (SAIDA / "painel_dados.json").write_text(
        json.dumps({"meta": meta, "dic": dic, "ev": dados_ev, "vit": dados_vit},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    resumo = ev.groupby("ANO").agg(sinistros=("PROTOCOLO", "size"), leves=("LEVE", "sum"),
                                   graves=("GRAVE", "sum"), fatais=("FATAL", "sum"))
    resumo["vitimas"] = resumo.leves + resumo.graves + resumo.fatais
    print(resumo)
    print(meta)


if __name__ == "__main__":
    main()
