import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_NEUTRA)

# Dados e anos vêm do BI (comum_graficos): nenhum ano fixo neste script
df, ANOS, COR_ANO = carregar()
ROT = rotulo_anos(ANOS)
NA = len(ANOS)
# Data do sinistro: 'Nova data' existe em todos os anos ('Data Abertura' falta a partir de 2025)
df['Mes'] = df['Nova data'].dt.month

print("Gerando análises de tendências regionais...")


def escala_ano(ano):
    """Escala sequencial de um matiz só (branco -> cor do ano)."""
    return [[0, '#ffffff'], [1, COR_ANO[ano]]]


# ===== GRÁFICO 24: HEATMAP REGIONAL - ACIDENTES E VÍTIMAS =====
metricas = ['Evento', 'Total de Vítimas', 'Fatal', 'Grave']
metricas_labels = ['Acidentes', 'Vítimas', 'Óbitos', 'Graves']

fig24 = make_subplots(
    rows=1, cols=NA,
    subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'heatmap'}] * NA],
    horizontal_spacing=0.08
)
for i, ano in enumerate(ANOS):
    reg = df[df['Ano'] == ano].groupby('Regional').agg({
        'Evento': 'count', 'Total de Vítimas': 'sum', 'Fatal': 'sum', 'Grave': 'sum'
    })[metricas].T
    x_cb = (i + 1) / NA - 0.02 if i < NA - 1 else 1.0
    fig24.add_trace(
        go.Heatmap(z=reg.values, x=reg.columns, y=metricas_labels,
                   colorscale=escala_ano(ano),
                   colorbar=dict(x=x_cb, len=0.8, thickness=10,
                                 title=dict(text=str(ano), font=dict(size=8)))),
        row=1, col=i + 1
    )
    fig24.update_xaxes(title_text='Regional', row=1, col=i + 1, tickangle=-45, tickfont=dict(size=7))
    fig24.update_yaxes(tickfont=dict(size=9), row=1, col=i + 1)
fig24.update_layout(
    title_text=f'<b>Heatmap Regional: Acidentes e Vítimas ({ROT})</b>',
    height=400,
    font=dict(size=8),
    margin=dict(l=70, r=30, t=60, b=100)
)
salvar_grafico_acessivel(fig24, '24_heatmap_regional.html', 'Heatmap Regional')
print("✓ Gráfico 24 salvo")

# ===== GRÁFICO 25: BOX PLOT - VÍTIMAS POR REGIONAL =====
regionais = sorted(df['Regional'].dropna().unique())
fig25 = make_subplots(
    rows=1, cols=NA,
    subplot_titles=[str(a) for a in ANOS],
    shared_yaxes=True
)
for i, ano in enumerate(ANOS):
    dados = df[df['Ano'] == ano]
    for regional in regionais:
        vitimas = dados[dados['Regional'] == regional]['Total de Vítimas'].dropna()
        if len(vitimas) > 0:
            fig25.add_trace(go.Box(
                y=vitimas,
                name=regional,
                boxmean='sd',
                marker_color=COR_ANO[ano],
                showlegend=False
            ), row=1, col=i + 1)
fig25.update_layout(
    title=f'<b>Distribuição de Vítimas por Regional ({ROT})</b>',
    template='plotly_white',
    font=dict(size=10),
    height=600,
    hovermode='closest'
)
fig25.update_yaxes(title_text='Total de Vítimas', row=1, col=1)
salvar_grafico_acessivel(fig25, '25_boxplot_vitimas_regional.html', 'Boxplot Vítimas por Regional')
print("✓ Gráfico 25 salvo")

# ===== GRÁFICO 26: TENDÊNCIA - TAXA DE VARIAÇÃO MENSAL =====
# Contagem por ano e mês do calendário; o último mês do ano mais recente é parcial e fica de fora.
mensal = df.groupby(['Ano', 'Mes']).size().unstack(0)
ultimo_ano = ANOS[-1]
mes_parcial = int(df[df['Ano'] == ultimo_ano]['Mes'].max())
NOMES_MES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

fig26 = go.Figure()
for k in range(1, NA):
    ant, atual = ANOS[k - 1], ANOS[k]
    serie = mensal[[ant, atual]].dropna()
    serie = serie[serie[ant] > 0]
    if atual == ultimo_ano:
        serie = serie[serie.index != mes_parcial]
    var = ((serie[atual] - serie[ant]) / serie[ant] * 100)
    fig26.add_trace(go.Bar(
        x=[NOMES_MES[int(m) - 1] for m in var.index],
        y=var.values,
        marker_color=COR_ANO[atual],
        text=[f"{v:.1f}%" for v in var.values],
        textposition='outside',
        name=f'Variação {atual} vs {ant}'
    ))
fig26.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Zero")
fig26.update_layout(
    title=f'<b>Taxa de Variação Mensal de Acidentes ({ROT})</b>',
    xaxis_title=f'Mês (em {ultimo_ano}, {NOMES_MES[mes_parcial - 1]} não é exibido por ser parcial)',
    yaxis_title='Variação (%)',
    template='plotly_white',
    font=dict(size=10),
    height=550,
    hovermode='x unified',
    barmode='group',
    xaxis=dict(type='category', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=120)
)
salvar_grafico_acessivel(fig26, '26_tendencia_variacao_mensal.html', 'Tendência Variação Mensal')
print("✓ Gráfico 26 salvo")

# ===== GRÁFICO 27: ANÁLISE DE PERCENTIL DE VÍTIMAS =====
percentis = [10, 25, 50, 75, 90, 95, 99]
fig27 = go.Figure()
for ano in ANOS:
    vit = df[df['Ano'] == ano]['Total de Vítimas'].dropna()
    fig27.add_trace(go.Scatter(
        x=[f"P{p}" for p in percentis],
        y=[vit.quantile(p / 100) for p in percentis],
        mode='lines+markers',
        name=str(ano),
        line=dict(color=COR_ANO[ano], width=3),
        marker=dict(size=10)
    ))
fig27.update_layout(
    title=f'<b>Análise de Percentis do Número de Vítimas ({ROT})</b>',
    xaxis_title='Percentil',
    yaxis_title='Vítimas',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=550,
    legend=dict(orientation='h', yanchor='top', y=-0.12, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=100)
)
salvar_grafico_acessivel(fig27, '27_analise_percentis.html', 'Análise de Percentis')
print("✓ Gráfico 27 salvo")

# ===== GRÁFICO 28: MATRIZ DE FREQUÊNCIA RODOVIA x TIPO ACIDENTE =====
top_rodovias = df['Rodovia'].value_counts().head(10).index
top_tipos = df['Tipo Acidente'].value_counts().head(10).index

df_freq = df[df['Rodovia'].isin(top_rodovias) & df['Tipo Acidente'].isin(top_tipos)]
matriz_freq = pd.crosstab(df_freq['Rodovia'], df_freq['Tipo Acidente'])


def formatar_rodovia(r):
    """Prefixo SP- e 3 dígitos (ex: 8 => SP-008)."""
    try:
        return f"SP-{int(r):03d}"
    except (TypeError, ValueError):
        return f"SP-{r}"


rodovias_formatadas = [formatar_rodovia(r) for r in matriz_freq.index]

fig28 = go.Figure(data=go.Heatmap(
    z=matriz_freq.values,
    x=matriz_freq.columns,
    y=rodovias_formatadas,
    colorscale=[[0, '#ffffff'], [1, COR_TOTAL]],   # um matiz só: contagem total de sinistros
    text=matriz_freq.values,
    texttemplate='%{text}',
    textfont={"size": 7}
))
fig28.update_layout(
    title=f'<b>Matriz de Frequência: Top 10 Rodovias x Top 10 Tipos de Acidentes ({ROT})</b>',
    xaxis_title='Tipo de Acidente',
    yaxis_title='Rodovia',
    height=550,
    font=dict(size=8),
    xaxis=dict(tickangle=-45, tickfont=dict(size=7)),
    yaxis=dict(tickfont=dict(size=8)),
    margin=dict(l=80, r=30, t=60, b=120)
)
salvar_grafico_acessivel(fig28, '28_matriz_rodovia_tipo.html', 'Matriz Rodovia x Tipo')
print("✓ Gráfico 28 salvo")

# ===== GRÁFICO 29: RESUMO ESTATÍSTICO COMPARATIVO =====
indice = ['Total Acidentes', 'Total Vítimas', 'Óbitos', 'Graves', 'Leves']
stats_comparativo = pd.DataFrame({
    str(ano): [
        len(d), d['Total de Vítimas'].sum(), d['Fatal'].sum(), d['Grave'].sum(), d['Leve'].sum()
    ]
    for ano in ANOS for d in [df[df['Ano'] == ano]]
}, index=indice)

fig29 = go.Figure(data=[
    go.Bar(name=str(ano), x=stats_comparativo.index, y=stats_comparativo[str(ano)], marker_color=COR_ANO[ano])
    for ano in ANOS
])
fig29.update_layout(
    title=f'<b>Resumo Estatístico Comparativo ({ROT})</b>',
    yaxis_title='Valor',
    barmode='group',
    template='plotly_white',
    font=dict(size=10),
    height=550,
    xaxis=dict(type='category', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=120)
)
salvar_grafico_acessivel(fig29, '29_resumo_estatistico.html', 'Resumo Estatístico')
print("✓ Gráfico 29 salvo")
print(stats_comparativo.loc['Total Acidentes'].to_dict())

print("\n✓ 6 gráficos de tendências regionais gerados com sucesso!")
