import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (
    carregar, rotulo_anos, salvar_grafico_acessivel
)

df, ANOS, COR_ANO = carregar()
ROT = rotulo_anos(ANOS)
N = len(ANOS)

print("Gerando gráficos interativos...")


def legenda_h(y):
    return dict(orientation='h', yanchor='top', y=y, xanchor='center',
                x=0.5, itemwidth=80)


def barras_por_ano_horizontal(nome_arq, titulo_arq, titulo, rotulo, top, altura):
    """Um subplot por ano com o Top N horizontal de uma coluna."""
    fig = make_subplots(
        rows=1, cols=N,
        subplot_titles=[f'Top {top} {rotulo} - {a}' for a in ANOS],
        specs=[[{'type': 'bar'}] * N]
    )
    for i, ano in enumerate(ANOS, start=1):
        s = df[df['Ano'] == ano][COLUNA[rotulo]].value_counts().head(top)
        fig.add_trace(
            go.Bar(x=s.values, y=s.index, orientation='h',
                   marker_color=COR_ANO[ano], name=str(ano)),
            row=1, col=i
        )
        fig.update_xaxes(title_text='Quantidade', row=1, col=i)
        fig.update_yaxes(autorange='reversed', row=1, col=i)
    fig.update_yaxes(title_text=YTITULO[rotulo], row=1, col=1)
    fig.update_layout(
        title_text=f'<b>{titulo} ({ROT})</b>',
        height=altura, showlegend=False,
        template='plotly_white', font=dict(size=10)
    )
    salvar_grafico_acessivel(fig, nome_arq, titulo_arq)


COLUNA = {'Tipos': 'Tipo Acidente', 'Rodovias': 'Rodovia'}
YTITULO = {'Tipos': 'Tipo de Acidente', 'Rodovias': 'Rodovia'}

# ===== GRÁFICO 1: TOTAL DE ACIDENTES POR ANO =====
fig1 = go.Figure()
acidentes_por_ano = df.groupby('Ano').size().reindex(ANOS)
fig1.add_trace(go.Bar(
    x=acidentes_por_ano.index,
    y=acidentes_por_ano.values,
    marker_color=[COR_ANO[a] for a in ANOS],
    text=acidentes_por_ano.values,
    textposition='outside',
    name='Total de Acidentes'
))
fig1.update_layout(
    title='<b>Total de Acidentes por Ano</b>',
    xaxis_title='Ano',
    yaxis_title='Quantidade de Acidentes',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=500,
    xaxis=dict(
        tickmode='array',
        tickvals=ANOS,
        ticktext=[str(a) for a in ANOS]
    )
)
salvar_grafico_acessivel(
    fig1, '01_total_acidentes_por_ano.html', 'Total de Acidentes por Ano'
)
print("✓ Gráfico 1 salvo")

# ===== GRÁFICO 2: VÍTIMAS POR ANO (LEVE, GRAVE, FATAL) =====
GRAVIDADES = ['Leve', 'Grave', 'Fatal']
fig2 = go.Figure()
for ano in ANOS:
    v = df[df['Ano'] == ano][GRAVIDADES].sum()
    fig2.add_trace(go.Bar(
        x=GRAVIDADES, y=v.values, name=str(ano), marker_color=COR_ANO[ano]
    ))
fig2.update_layout(
    title=f'<b>Vítimas por Tipo de Gravidade ({ROT})</b>',
    xaxis_title='Tipo de Vítima',
    yaxis_title='Quantidade',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=550,
    xaxis=dict(type='category'),
    legend=legenda_h(-0.20),
    margin=dict(b=130)
)
salvar_grafico_acessivel(
    fig2, '02_vitimas_por_gravidade.html', 'Vítimas por Gravidade'
)
print("✓ Gráfico 2 salvo")

# ===== GRÁFICO 3: TOTAL DE VÍTIMAS POR ANO =====
fig3 = go.Figure()
vitimas_total = df.groupby('Ano')['Total de Vítimas'].sum().reindex(ANOS)
fig3.add_trace(go.Bar(
    x=vitimas_total.index,
    y=vitimas_total.values,
    marker_color=[COR_ANO[a] for a in ANOS],
    text=vitimas_total.values,
    textposition='outside',
    name='Total de Vítimas'
))
fig3.update_layout(
    title='<b>Total de Vítimas por Ano</b>',
    xaxis_title='Ano',
    yaxis_title='Total de Vítimas',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=500,
    xaxis=dict(
        tickmode='array',
        tickvals=ANOS,
        ticktext=[str(a) for a in ANOS]
    )
)
salvar_grafico_acessivel(
    fig3, '03_total_vitimas_por_ano.html', 'Total de Vítimas por Ano'
)
print("✓ Gráfico 3 salvo")

# ===== GRÁFICO 4: TIPOS DE ACIDENTES =====
barras_por_ano_horizontal(
    '04_tipos_acidentes.html', 'Tipos de Acidentes',
    'Top 10 Tipos de Acidentes por Ano', 'Tipos', 10, 600
)
print("✓ Gráfico 4 salvo")

# ===== GRÁFICO 5: RODOVIAS COM MAIS ACIDENTES =====
barras_por_ano_horizontal(
    '05_rodovias_mais_acidentes.html', 'Rodovias com Mais Acidentes',
    'Top 15 Rodovias com Mais Acidentes', 'Rodovias', 15, 700
)
print("✓ Gráfico 5 salvo")

# ===== GRÁFICO 6: REGIÕES COM MAIS ACIDENTES =====
fig6 = go.Figure()
for ano in ANOS:
    r = df[df['Ano'] == ano]['Regional'].value_counts()
    fig6.add_trace(go.Bar(
        x=r.index, y=r.values, name=str(ano), marker_color=COR_ANO[ano]
    ))
fig6.update_layout(
    title=f'<b>Acidentes por Regional ({ROT})</b>',
    xaxis_title='Regional',
    yaxis_title='Quantidade de Acidentes',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=550,
    xaxis=dict(type='category', tickangle=-45),
    legend=legenda_h(-0.25),
    margin=dict(b=120)
)
salvar_grafico_acessivel(
    fig6, '06_acidentes_por_regional.html', 'Acidentes por Regional'
)
print("✓ Gráfico 6 salvo")

# ===== GRÁFICO 7: OCORRÊNCIAS =====
# Normalizar os nomes de ocorrência (capitalização varia entre anos)
df['Ocorrencia_Norm'] = df['Ocorrencia'].str.title()

# Mesmas categorias (top 12 geral) para todos os anos
top_ocorrencias = df['Ocorrencia_Norm'].value_counts().head(12).index.tolist()

fig7 = go.Figure()
for ano in ANOS:
    o = (df[df['Ano'] == ano]['Ocorrencia_Norm']
         .value_counts().reindex(top_ocorrencias, fill_value=0))
    fig7.add_trace(go.Bar(
        x=top_ocorrencias, y=o.values, name=str(ano),
        marker_color=COR_ANO[ano]
    ))
fig7.update_layout(
    title=f'<b>Tipos de Ocorrências (Top 12) - {ROT}</b>',
    xaxis_title='Tipo de Ocorrência',
    yaxis_title='Quantidade',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=10),
    height=600,
    xaxis=dict(type='category', tickangle=-45),
    legend=legenda_h(-0.25),
    margin=dict(b=120)
)
salvar_grafico_acessivel(
    fig7, '07_tipos_ocorrencias.html', 'Tipos de Ocorrências'
)
print("✓ Gráfico 7 salvo")

print("\n✓ 7 gráficos gerados com sucesso!")
