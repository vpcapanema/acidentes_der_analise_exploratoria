import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL)

# Dados e anos vêm do BI (comum_graficos): nenhum ano fixo neste script
df, ANOS, _ = carregar()  # a cor não distingue ano: ver CLASSES/GRAVID
ROT = rotulo_anos(ANOS)
NA = len(ANOS)
# Data do sinistro: 'Nova data' existe em todos os anos ('Data Abertura' falta a partir de 2025)
df['Mes'] = df['Nova data'].dt.month

print("Gerando análises de tendências regionais...")


# Classificação (Ocorrencia) -> cor de gravidade (o CSV vem com 'Com'/'Sem' capitalizado)
CLASSES = [('Acidente Sem Vítima', 'Sem vítima', COR_LEVE),
           ('Acidente Com Vítima', 'Com vítima', COR_GRAVE),
           ('Acidente Com Vítima Fatal', 'Com vítima fatal', COR_FATAL)]
GRAVID = [('Leve', 'Leves', COR_LEVE), ('Grave', 'Graves',
                                        COR_GRAVE), ('Fatal', 'Fatais', COR_FATAL)]
df['Periodo'] = df['Nova data'].dt.to_period('M')
ultimo_ano = ANOS[-1]
mes_parcial = int(df[df['Ano'] == ultimo_ano]['Mes'].max())
NOMES_MES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']


def rampa(cor):
    """Escala sequencial de um matiz só (branco -> cor do dado)."""
    return [[0, '#ffffff'], [1, cor]]


# ===== GRÁFICO 24: HEATMAP REGIONAL - ACIDENTES E VÍTIMAS =====
# Ano = coluna de subplots; cada métrica = linha, com a rampa da sua cor
metricas = [('Evento', 'Acidentes', COR_TOTAL), ('Total de Vítimas', 'Vítimas', COR_TOTAL),
            ('Fatal', 'Óbitos', COR_FATAL), ('Grave', 'Graves', COR_GRAVE)]

fig24 = make_subplots(
    rows=len(metricas), cols=NA,
    subplot_titles=[str(a) if r == 0 else '' for r in range(len(metricas)) for a in ANOS],
    specs=[[{'type': 'heatmap'}] * NA] * len(metricas),
    horizontal_spacing=0.04, vertical_spacing=0.06
)
for i, ano in enumerate(ANOS):
    reg = df[df['Ano'] == ano].groupby('Regional').agg({
        'Evento': 'count', 'Total de Vítimas': 'sum', 'Fatal': 'sum', 'Grave': 'sum'
    })
    for r, (col, rot, cor) in enumerate(metricas):
        fig24.add_trace(
            go.Heatmap(z=[reg[col].values], x=reg.index, y=[rot], colorscale=rampa(cor),
                       showscale=False, text=[reg[col].values], texttemplate='%{text}',
                       textfont=dict(size=8),
                       hovertemplate='%{x}<br>' + rot + ': %{z}<extra>' + str(ano) + '</extra>'),
            row=r + 1, col=i + 1)
        fig24.update_xaxes(showticklabels=(r == len(metricas) - 1), tickangle=-45,
                           tickfont=dict(size=7), row=r + 1, col=i + 1)
        fig24.update_yaxes(tickfont=dict(size=9), row=r + 1, col=i + 1)
fig24.update_layout(
    title_text=f'<b>Heatmap Regional: Acidentes e Vítimas ({ROT})</b>',
    height=560,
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
                marker_color=COR_TOTAL,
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
# Linha do tempo contínua: variação % de cada mês contra o mesmo mês do ano anterior,
# uma linha por classificação. O último mês do ano mais recente é parcial e fica de fora.
mensal = df.groupby(['Periodo', 'Ocorrencia']).size().unstack(1).fillna(0)
mensal = mensal.reindex(
    pd.period_range(
        mensal.index.min(),
        mensal.index.max(),
        freq='M'),
    fill_value=0)
parcial = pd.Period(year=ultimo_ano, month=mes_parcial, freq='M')

fig26 = go.Figure()
for chave, rot, cor in CLASSES:
    ant = mensal[chave].shift(12)
    var = ((mensal[chave] - ant) / ant.where(ant > 0) * 100).dropna()
    var = var[var.index != parcial]
    fig26.add_trace(go.Scatter(
        x=[p.to_timestamp() for p in var.index], y=var.values,
        mode='lines+markers', name=rot, line=dict(color=cor, width=2), marker=dict(size=5),
        hovertemplate='%{x|%m/%Y}: %{y:.1f}%<extra>' + rot + '</extra>'))
fig26.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Zero")
fig26.update_layout(
    title=(f'<b>Taxa de Variação Mensal de Acidentes por Classificação, '
           f'vs. mesmo mês do ano anterior ({ROT})</b>'),
    xaxis_title=f'Mês ({NOMES_MES[mes_parcial - 1]}/{ultimo_ano} não é exibido por ser parcial)',
    yaxis_title='Variação (%)',
    template='plotly_white',
    font=dict(size=10),
    height=550,
    hovermode='x unified',
    xaxis=dict(tickformat='%m/%Y', dtick='M3', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=120)
)
salvar_grafico_acessivel(fig26, '26_tendencia_variacao_mensal.html', 'Tendência Variação Mensal')
print("✓ Gráfico 26 salvo")

# ===== GRÁFICO 27: ANÁLISE DE PERCENTIL DE VÍTIMAS =====
# Série única (sem gravidade): azul-marinho, um painel por ano
percentis = [10, 25, 50, 75, 90, 95, 99]
fig27 = make_subplots(rows=1, cols=NA, subplot_titles=[str(a) for a in ANOS], shared_yaxes=True)
for i, ano in enumerate(ANOS):
    vit = df[df['Ano'] == ano]['Total de Vítimas'].dropna()
    fig27.add_trace(go.Scatter(
        x=[f"P{p}" for p in percentis],
        y=[vit.quantile(p / 100) for p in percentis],
        mode='lines+markers',
        name='Vítimas por acidente',
        showlegend=False,
        line=dict(color=COR_TOTAL, width=3),
        marker=dict(size=10)
    ), row=1, col=i + 1)
fig27.update_layout(
    title=f'<b>Análise de Percentis do Número de Vítimas ({ROT})</b>',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=550,
    margin=dict(b=100)
)
fig27.update_xaxes(title_text='Percentil')
fig27.update_yaxes(title_text='Vítimas', row=1, col=1)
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
# Ano no eixo x; esquerda: acidentes por classificação; direita: vítimas por gravidade
indice = ['Total Acidentes', 'Total Vítimas', 'Óbitos', 'Graves', 'Leves']
stats_comparativo = pd.DataFrame({
    str(ano): [
        len(d), d['Total de Vítimas'].sum(), d['Fatal'].sum(), d['Grave'].sum(), d['Leve'].sum()
    ]
    for ano in ANOS for d in [df[df['Ano'] == ano]]
}, index=indice)

fig29 = make_subplots(
    rows=1,
    cols=2,
    subplot_titles=[
        'Acidentes por classificação',
        'Vítimas por gravidade'])
xs = [str(a) for a in ANOS]
for chave, rot, cor in CLASSES:
    y = [int((df[df['Ano'] == a]['Ocorrencia'] == chave).sum()) for a in ANOS]
    fig29.add_trace(go.Bar(name=rot, x=xs, y=y, marker_color=cor, legendgroup='c',
                           legendgrouptitle_text='Acidentes'), row=1, col=1)
for col, rot, cor in GRAVID:
    y = [int(df[df['Ano'] == a][col].sum()) for a in ANOS]
    fig29.add_trace(go.Bar(name=f'{rot} (vítimas)', x=xs, y=y, marker_color=cor, legendgroup='v',
                           legendgrouptitle_text='Vítimas'), row=1, col=2)
fig29.update_layout(
    title=f'<b>Resumo Estatístico Comparativo ({ROT})</b>',
    barmode='stack',
    template='plotly_white',
    font=dict(size=10),
    height=550,
    legend=dict(orientation='h', yanchor='top', y=-0.12, xanchor='center', x=0.5),
    margin=dict(b=120)
)
fig29.update_xaxes(type='category')
fig29.update_yaxes(title_text='Acidentes', row=1, col=1)
fig29.update_yaxes(title_text='Vítimas', row=1, col=2)
salvar_grafico_acessivel(fig29, '29_resumo_estatistico.html', 'Resumo Estatístico')
print("✓ Gráfico 29 salvo")
print(stats_comparativo.loc['Total Acidentes'].to_dict())

print("\n✓ 6 gráficos de tendências regionais gerados com sucesso!")
