"""
Consolida os sinistros do BI do DER/SP (dados/powerbi/eventos.csv, extraído por
raspar_powerbi_der.py) em dados_completos.csv — base única de todos os gráficos
estáticos (gerar_graficos_*.py) e relatórios. Cobre todos os anos disponíveis
(2023 → ano corrente) e descarta protocolos repetidos.

Mantém o esquema histórico de colunas (Evento, Rodovia, Km, Sentido, Ocorrencia,
Tipo Acidente, Leve, Grave, Fatal, Data Abertura, Regional, Nova data,
Total de Vítimas, Ano, UBA, UBA sigla) para que os scripts de gráficos
continuem funcionando.
"""
import re
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings('ignore')
RAIZ = Path(__file__).resolve().parent


def rodovia_legada(r):
    """'SP 055' -> '55'; 'SPA 103/079' e '05 SPA 631/320' -> ' 103/079' (formato histórico)."""
    r = str(r).strip()
    m = re.match(r'^SP\s+0*(\d+)$', r)
    if m:
        return m.group(1)
    m = re.search(r'SPA\s+(\d+/\d+)', r)
    return ' ' + m.group(1) if m else r


def main():
    print('=' * 60)
    print('CONSOLIDAÇÃO DE DADOS — BI DER/SP (SIGOR)')
    print('=' * 60)
    b = pd.read_csv(RAIZ / 'dados' / 'powerbi' / 'eventos.csv', low_memory=False)
    n0 = len(b)
    b = b.drop_duplicates('PROTOCOLO').copy()
    print(f'{n0:,} linhas -> {len(b):,} sinistros únicos ({n0 - len(b)} protocolo(s) repetido(s))')

    abertura = pd.to_datetime(b['DATA_ABERTURA'], unit='ms')  # hora local gravada como UTC
    cls = b['CLASSIFICAÇÃO DO SINISTRO'].str.replace('Sinistro', 'Acidente', regex=False)
    reg = b['REGIONAL_AJUS'].fillna(b['REGIONAL'])
    df = pd.DataFrame({
        'Evento': b['PROTOCOLO'],
        'Rodovia': b['RODOVIA'].map(rodovia_legada),
        'Km': b['KM'],
        'Sentido': b['SENTIDO'],
        'Ocorrencia': cls,
        'Tipo Acidente': b['TIPO SINISTRO'],
        'Leve': b['LEVE'], 'Grave': b['GRAVE'], 'Fatal': b['FATAL'],
        'Data Abertura': abertura,
        'Regional': reg.str.replace('CGR.', 'CR.', regex=False),
        'Nova data': abertura.dt.normalize(),
        'Total de Vítimas': b['TOTAL_VITIMAS'],
        'Ano': b['ANO'],
        'UBA': b['UBA'], 'UBA sigla': None,
    })
    df = df.sort_values('Data Abertura').reset_index(drop=True)
    df.to_csv(RAIZ / 'dados_completos.csv', index=False)
    print('\nSinistros e vítimas por ano:')
    print(df.groupby('Ano').agg(sinistros=('Evento', 'size'), leves=('Leve', 'sum'),
                                graves=('Grave', 'sum'), fatais=('Fatal', 'sum')))
    print(f'\nTotal: {len(df):,} sinistros · arquivo salvo: dados_completos.csv')


if __name__ == '__main__':
    main()
