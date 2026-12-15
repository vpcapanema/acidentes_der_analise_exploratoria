"""
Raspa o Painel de Sinistros e Vítimas do DER/SP (Power BI publicado na web).

O relatório público expõe o modelo semântico pela API "querydata" do Power BI.
Este script lê o identificador do modelo, consulta as tabelas em nível de evento
com paginação e grava os CSVs brutos em dados/powerbi/.

Colunas pessoais existentes no modelo (nome, data de nascimento, solicitante,
telefones, placas) NÃO são extraídas.

Uso:
    python raspar_powerbi_der.py            # todas as tabelas
    python raspar_powerbi_der.py eventos    # apenas uma

Em seguida execute gerar_dados_painel.py.
"""
import csv
import gzip
import json
import sys
import time
import uuid
import urllib.request
from pathlib import Path

URL_RELATORIO = ("https://app.powerbi.com/view?r=eyJrIjoiYmIxZjkyM2EtNjczZC00NGI0LTk2OWItNTlmNTMx"
                 "OTQwOTM3IiwidCI6ImE0OTJiODBhLTQ0MDktNDY4Yy1hZjgwLWVlMzlkMGNhZjkwMCJ9")
RESOURCE_KEY = "bb1f923a-673d-44b4-969b-59f531940937"
API = "https://wabi-brazil-south-api.analysis.windows.net/public/reports"
SAIDA = Path(__file__).resolve().parent / "dados" / "powerbi"

# tabela de saída -> (entidade do modelo, colunas)
TABELAS = {
    "eventos": ("TABELA_UNICA_EVENTOS", [
        "PROTOCOLO", "DATA_ABERTURA", "UBA", "RODOVIA", "KM", "SENTIDO", "SINISTRO",
        "TIPO SINISTRO", "LEVE", "GRAVE", "FATAL", "REGIONAL", "REGIONAL_AJUS", "SEMANA",
        "N MES", "ANO", "TOTAL_VITIMAS", "CLASSIFICAÇÃO DO SINISTRO", "DATA SEMANA",
        "SIRGEO_LAT", "SIRGEO_Long"]),
    "veiculos": ("TABELA_UNICA_EVENTOS_VEI2", [
        "PROTOCOLO", "AUTOMÓVEL/UTILITÁRIO", "MOTOCICLETA", "BICICLETA", "ÔNIBUS/MICROÔNIBUS",
        "EVADIDO", "TRATOR", "CAMINHÃO", "UTILITÁRIOS", "CLASSIFICAÇÃO DO SINISTRO2"]),
    "vitimas": ("Eve EventoVitimasEnvolvida", [
        "Id", "Protocolo", "Gravidade", "Tipo_Veiculo", "TIPO VEICULO", "TIPO DE VÍTIMA",
        "UsavaCinto", "UsavaCapacete", "AuxSexoId", "ANO", "N_MES", "TIPO SINISTRO",
        "RODOVIAS", "KM"]),
    "sirgeo_km": ("SIRGEO KilometroGeo", ["Rodovia", "Km", "Latitude", "Longitude"]),
}


def _headers():
    return {
        "Content-Type": "application/json;charset=UTF-8",
        "Accept": "application/json",
        "X-PowerBI-ResourceKey": RESOURCE_KEY,
        "ActivityId": str(uuid.uuid4()),
        "RequestId": str(uuid.uuid4()),
        "Origin": "https://app.powerbi.com",
        "Referer": "https://app.powerbi.com/",
    }


def _http(url, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    for tentativa in range(5):
        try:
            cab = _headers()
            if dados is None:
                cab.pop("Content-Type")
            req = urllib.request.Request(url, data=dados, headers=cab)
            with urllib.request.urlopen(req, timeout=240) as r:
                bruto = r.read()
                if bruto[:2] == b"\x1f\x8b":
                    bruto = gzip.decompress(bruto)
                return json.loads(bruto.decode("utf-8"))
        except Exception as erro:  # noqa: BLE001
            print(f"  tentativa {tentativa + 1} falhou: {erro}")
            time.sleep(4 * (tentativa + 1))
    raise RuntimeError(f"Falha ao acessar {url}")


def identificar_modelo():
    m = _http(f"{API}/{RESOURCE_KEY}/modelsAndExploration?preferReadOnlySession=true")
    modelo = m["models"][0]
    return {"modelId": modelo["id"], "datasetId": modelo["dbName"],
            "reportId": m["exploration"]["report"]["objectId"]}


def _decodificar(resposta):
    """Decodifica o formato compacto DSR (bitmasks R = repete, Ø = nulo, ValueDicts)."""
    dados = resposta["results"][0]["result"]["data"]
    ds = dados["dsr"]["DS"][0]
    if "odata.error" in ds:
        raise RuntimeError(json.dumps(ds["odata.error"])[:800])
    dicionarios = ds.get("ValueDicts", {})
    linhas, esquema, anterior = [], None, []
    for r in ds["PH"][0].get("DM0", []):
        if "S" in r:
            esquema = r["S"]
            anterior = [None] * len(esquema)
        valores = r["C"] if "C" in r else [r[s["N"]] for s in esquema if s["N"] in r]
        repete, nulo = r.get("R", 0), r.get("Ø", 0)
        it = iter(valores)
        linha = []
        for i, s in enumerate(esquema):
            if (repete >> i) & 1:
                v = anterior[i]
            elif (nulo >> i) & 1:
                v = None
            else:
                v = next(it)
                if s.get("DN") and isinstance(v, int):
                    v = dicionarios[s["DN"]][v]
            linha.append(v)
        anterior = linha
        linhas.append(linha)
    return linhas, ds.get("RT")


def consultar(ids, entidade, colunas, janela=30000):
    def col(p):
        return {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": p}}
    consulta = {"Version": 2, "From": [{"Name": "t", "Entity": entidade, "Type": 0}],
                "Select": [{**col(p), "Name": f"{entidade}.{p}"} for p in colunas]}
    saida, token = [], None
    while True:
        win = {"Count": janela}
        if token:
            win["RestartTokens"] = token
        comando = {"SemanticQueryDataShapeCommand": {
            "Query": consulta,
            "Binding": {"Primary": {"Groupings": [{"Projections": list(range(len(colunas)))}]},
                        "DataReduction": {"DataVolume": 4, "Primary": {"Window": win}},
                        "Version": 1},
            "ExecutionMetricsKind": 1}}
        corpo = {"version": "1.0.0", "cancelQueries": [], "modelId": ids["modelId"],
                 "queries": [{"Query": {"Commands": [comando]}, "QueryId": "",
                              "ApplicationContext": {"DatasetId": ids["datasetId"],
                                                     "Sources": [{"ReportId": ids["reportId"]}]}}]}
        linhas, token = _decodificar(_http(f"{API}/querydata?synchronous=true", corpo))
        saida += linhas
        print(f"  {entidade}: {len(saida):,} linhas")
        if not token or not linhas:
            return saida


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    ids = identificar_modelo()
    print("Modelo:", ids)
    for nome in (sys.argv[1:] or TABELAS):
        entidade, colunas = TABELAS[nome]
        linhas = consultar(ids, entidade, colunas)
        with open(SAIDA / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(colunas)
            w.writerows(linhas)
        print(f"{nome}.csv: {len(linhas):,} registros")
    (SAIDA / "extracao.json").write_text(json.dumps({
        "fonte": URL_RELATORIO, "extraido_em": time.strftime("%Y-%m-%dT%H:%M:%S"), **ids},
        indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
