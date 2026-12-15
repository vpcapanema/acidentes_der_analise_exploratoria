"""
Base comum dos scripts gerar_graficos_*.py: dados, anos e cores.

- ANOS é calculado a partir de dados_completos.csv (consolidar_dados.py):
  quando o BI ganhar um novo ano, todos os gráficos passam a incluí-lo
  sem alterar os scripts.
- Mesma cor para o mesmo dado em todos os gráficos, cartões e no mapa do
  painel (registro único: static/painel.css, variáveis --pn-*).
"""
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings('ignore')
RAIZ = Path(__file__).resolve().parent

# --- cores (espelham static/painel.css) ------------------------------------
# sem vítima/leve · com vítima/grave · fatal
COR_SEV = ['#2f7fba', '#e39a12', '#c62f2f']
COR_LEVE, COR_GRAVE, COR_FATAL = COR_SEV
COR_CLASSE = {
    'Acidente sem Vítima': COR_SEV[0],
    'Acidente com Vítima': COR_SEV[1],
    'Acidente com Vítima Fatal': COR_SEV[2],
}
# ano mais recente = mais escuro
COR_ANO_PALETA = ['#a9bccb', '#7893a8', '#466b85', '#1c3d59']
COR_TOTAL = '#003b5a'  # total de sinistros
COR_NEUTRA = '#c3ccd4'


def carregar():
    """Retorna (df, ANOS, COR_ANO).

    df: sinistros de todos os anos do BI; ANOS: anos ordenados;
    COR_ANO: cor de cada ano.
    """
    df = pd.read_csv(RAIZ / 'dados_completos.csv', low_memory=False)
    for col in ('Data Abertura', 'Nova data'):
        df[col] = pd.to_datetime(df[col], errors='coerce', format='ISO8601')
    anos = sorted(int(a) for a in df['Ano'].dropna().unique())
    paleta = COR_ANO_PALETA
    if len(anos) <= len(paleta):
        paleta = paleta[-len(anos):]
    cor_ano = {a: paleta[min(k, len(paleta) - 1)]
               for k, a in enumerate(anos)}
    return df, anos, cor_ano


def rotulo_anos(anos):
    """'2023-2024-2025-2026' para títulos."""
    return '-'.join(str(a) for a in anos)


def periodo_dados():
    """Texto do período coberto: '01/01/2023 a 15/12/2026'."""
    datas = pd.to_datetime(
        pd.read_csv(RAIZ / 'dados_completos.csv', usecols=['Data Abertura'])
        ['Data Abertura'], errors='coerce', format='ISO8601')
    return f'{datas.min():%d/%m/%Y} a {datas.max():%d/%m/%Y}'


_MODELO_HTML = '''<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{titulo} - Análise de Acidentes DER</title>
    <style>
        html, body {{
            margin: 0; padding: 0; box-sizing: border-box;
            width: 100%; height: 100%;
            display: flex; flex-direction: column; overflow: hidden;
        }}
        .periodo {{
            flex: 0 0 auto; padding: 4px 12px 0;
            font: 600 12px/1.3 Roboto, "Segoe UI", Arial, sans-serif;
            color: #4a5b69;
        }}
        .chart-wrapper {{
            flex: 1; overflow: hidden;
            display: flex; flex-direction: column;
        }}
        .plotly-graph-div, .js-plotly-plot {{
            width: 100% !important; height: 100% !important;
        }}
    </style>
</head>
<body>
<div class="periodo">Período dos dados: {periodo}</div>
<main class="chart-wrapper">
{html_content}
</main>
</body>
</html>'''


def _tem_legenda(fig):
    """True se o gráfico exibe legenda (2 ou mais séries nomeadas)."""
    if fig.layout.showlegend is False or fig.layout.legend.visible is False:
        return False
    if fig.layout.showlegend:
        return True
    nomeadas = [t for t in fig.data
                if t.showlegend is not False and getattr(t, 'name', None)]
    return len(nomeadas) >= 2


def salvar_grafico_acessivel(fig, filename, titulo):
    """Salva o gráfico como HTML completo, sem navbar/footer (iframe).

    A legenda fica sempre abaixo do gráfico, em uma linha centralizada.
    """
    com_legenda = _tem_legenda(fig)
    fig.update_layout(
        autosize=True, height=None,
        margin={'l': 50, 'r': 50, 't': 80, 'b': 100 if com_legenda else 50,
                'autoexpand': True},
    )
    if com_legenda:
        fig.update_layout(legend={
            'orientation': 'h', 'xref': 'container', 'x': 0.5,
            'xanchor': 'center', 'yref': 'container', 'y': 0.01,
            'yanchor': 'bottom', 'entrywidth': 0, 'title': {'text': ''}})
    html_content = fig.to_html(
        include_plotlyjs='cdn', full_html=False,
        config={'responsive': True},
    )
    html = _MODELO_HTML.format(
        titulo=titulo, periodo=periodo_dados(), html_content=html_content)
    with open(RAIZ / filename, 'w', encoding='utf-8') as f:
        f.write(html)
