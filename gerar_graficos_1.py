import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (
    carregar, rotulo_anos, salvar_grafico_acessivel,
    COR_CLASSE, COR_LEVE, COR_GRAVE, COR_FATAL
)

df, ANOS, _ = carregar()
ROT = rotulo_anos(ANOS)
N = len(ANOS)

print("Gerando gráficos interativos...")

# Classificação normalizada (a capitalização varia entre anos)
_CLASSES = {k.lower(): k for k in COR_CLASSE}
df['Classe'] = df['Ocorrencia'].str.strip().str.lower().map(_CLASSES)
CLASSES = list(COR_CLASSE)
COR_GRAV = {'Leve': COR_LEVE, 'Grave': COR_GRAVE, 'Fatal': COR_FATAL}
GRAVIDADES = list(COR_GRAV)


def legenda_h(y):
    return dict(orientation='h', yanchor='top', y=y, xanchor='center',
                x=0.5, itemwidth=80)


def empilhado_por_ano(nome_arq, titulo_arq, titulo, col, top, altura):
    """Um subplot por ano: Top N horizontal de uma coluna, empilhado
    pela classificação (mesmas categorias, ordenadas pelo total geral)."""
    cats = df[col].value_counts().head(top).index.tolist()
    fig = make_subplots(
        rows=1, cols=N, shared_yaxes=False,
        subplot_titles=[f'Top {top} - {a}' for a in ANOS],
        specs=[[{'type': 'bar'}] * N]
    )
    for i, ano in enumerate(ANOS, start=1):
        d = df[df['Ano'] == ano]
        for c in CLASSES:
            s = d[d['Classe'] == c][col].value_counts().reindex(
                cats, fill_value=0)
            fig.add_trace(
                go.Bar(x=s.values, y=cats, orientation='h', name=c,
                       marker_color=COR_CLASSE[c], legendgroup=c,
                       showlegend=(i == 1)),
                row=1, col=i
            )
        fig.update_xaxes(title_text='Quantidade', row=1, col=i)
        fig.update_yaxes(autorange='reversed', row=1, col=i)
    fig.update_yaxes(title_text=col if col != 'Tipo Acidente'
                     else 'Tipo de Acidente', row=1, col=1)
    fig.update_layout(
        title_text=f'<b>{titulo} ({ROT})</b>', barmode='stack',
        height=altura, template='plotly_white', font=dict(size=10),
        legend=legenda_h(-0.12), margin=dict(b=110)
    )
    salvar_grafico_acessivel(fig, nome_arq, titulo_arq)


def rotulos_total(fig, x, totais, **kw):
    """Traço invisível que escreve o total acima da pilha."""
    fig.add_trace(go.Scatter(
        x=x, y=totais, mode='text', text=[f'{int(t):,}'.replace(',', '.')
                                          for t in totais],
        textposition='top center', showlegend=False, hoverinfo='skip', **kw))


# ===== GRÁFICO 1: TOTAL DE ACIDENTES POR ANO (por classificação) =====
fig1 = go.Figure()
ac = df.groupby(['Ano', 'Classe']).size().unstack(fill_value=0).reindex(ANOS)
for c in CLASSES:
    fig1.add_trace(go.Bar(x=ANOS, y=ac[c].values, name=c,
                          marker_color=COR_CLASSE[c]))
rotulos_total(fig1, ANOS, ac.sum(axis=1).values)
fig1.update_layout(
    title='<b>Acidentes por Ano e Classificação</b>',
    xaxis_title='Ano',
    yaxis_title='Quantidade de Acidentes',
    barmode='stack',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=500,
    legend=legenda_h(-0.15),
    xaxis=dict(tickmode='array', tickvals=ANOS,
               ticktext=[str(a) for a in ANOS])
)
salvar_grafico_acessivel(
    fig1, '01_total_acidentes_por_ano.html',
    'Acidentes por Ano e Classificação'
)
print("✓ Gráfico 1 salvo")

# ===== GRÁFICO 2: VÍTIMAS POR ANO (LEVE, GRAVE, FATAL) =====
fig2 = go.Figure()
vit = df.groupby('Ano')[GRAVIDADES].sum().reindex(ANOS)
for g in GRAVIDADES:
    fig2.add_trace(go.Bar(x=ANOS, y=vit[g].values, name=g,
                          marker_color=COR_GRAV[g],
                          text=vit[g].values, textposition='outside'))
fig2.update_layout(
    title=f'<b>Vítimas por Tipo de Gravidade e Ano ({ROT})</b>',
    xaxis_title='Ano',
    yaxis_title='Quantidade de Vítimas',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=550,
    legend=legenda_h(-0.15),
    margin=dict(b=110),
    xaxis=dict(tickmode='array', tickvals=ANOS,
               ticktext=[str(a) for a in ANOS])
)
salvar_grafico_acessivel(
    fig2, '02_vitimas_por_gravidade.html', 'Vítimas por Gravidade e Ano'
)
print("✓ Gráfico 2 salvo")

# ===== GRÁFICO 3: TOTAL DE VÍTIMAS POR ANO (por gravidade) =====
fig3 = go.Figure()
for g in GRAVIDADES:
    fig3.add_trace(go.Bar(x=ANOS, y=vit[g].values, name=g,
                          marker_color=COR_GRAV[g]))
rotulos_total(fig3, ANOS, vit.sum(axis=1).values)
fig3.update_layout(
    title='<b>Total de Vítimas por Ano e Gravidade</b>',
    xaxis_title='Ano',
    yaxis_title='Total de Vítimas',
    barmode='stack',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=500,
    legend=legenda_h(-0.15),
    xaxis=dict(tickmode='array', tickvals=ANOS,
               ticktext=[str(a) for a in ANOS])
)
salvar_grafico_acessivel(
    fig3, '03_total_vitimas_por_ano.html', 'Total de Vítimas por Ano'
)
print("✓ Gráfico 3 salvo")

# ===== GRÁFICO 4: TIPOS DE ACIDENTES =====
empilhado_por_ano(
    '04_tipos_acidentes.html', 'Tipos de Acidentes',
    'Top 10 Tipos de Acidentes por Ano e Classificação',
    'Tipo Acidente', 10, 600
)
print("✓ Gráfico 4 salvo")

# ===== GRÁFICO 5: RODOVIAS COM MAIS ACIDENTES =====
empilhado_por_ano(
    '05_rodovias_mais_acidentes.html', 'Rodovias com Mais Acidentes',
    'Top 15 Rodovias com Mais Acidentes por Ano e Classificação',
    'Rodovia', 15, 700
)
print("✓ Gráfico 5 salvo")

# ===== GRÁFICO 6: ACIDENTES POR REGIONAL (um painel por ano) =====
regionais = df['Regional'].value_counts().index.tolist()
fig6 = make_subplots(
    rows=N, cols=1, shared_xaxes=True, vertical_spacing=0.06,
    subplot_titles=[str(a) for a in ANOS]
)
for i, ano in enumerate(ANOS, start=1):
    d = df[df['Ano'] == ano]
    for c in CLASSES:
        r = d[d['Classe'] == c]['Regional'].value_counts().reindex(
            regionais, fill_value=0)
        fig6.add_trace(
            go.Bar(x=regionais, y=r.values, name=c,
                   marker_color=COR_CLASSE[c], legendgroup=c,
                   showlegend=(i == 1)),
            row=i, col=1)
    fig6.update_yaxes(title_text='Acidentes', row=i, col=1)
fig6.update_xaxes(type='category', tickangle=-45, row=N, col=1)
fig6.update_layout(
    title=f'<b>Acidentes por Regional e Classificação ({ROT})</b>',
    barmode='stack',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=260 * N + 200,
    legend=legenda_h(-0.12 if N <= 2 else -0.5 / N),
    margin=dict(b=140)
)
salvar_grafico_acessivel(
    fig6, '06_acidentes_por_regional.html', 'Acidentes por Regional'
)
print("✓ Gráfico 6 salvo")

# ===== GRÁFICO 7: CLASSIFICAÇÃO DAS OCORRÊNCIAS =====
# A coluna Ocorrencia só tem as 3 classificações; um painel por ano.
fig7 = make_subplots(
    rows=1, cols=N, subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'bar'}] * N], shared_yaxes=True
)
for i, ano in enumerate(ANOS, start=1):
    d = df[df['Ano'] == ano]['Classe'].value_counts().reindex(
        CLASSES, fill_value=0)
    pct = d / d.sum() * 100
    fig7.add_trace(
        go.Bar(x=['Sem vítima', 'Com vítima', 'Fatal'], y=d.values,
               marker_color=[COR_CLASSE[c] for c in CLASSES],
               text=[f'{v:,}'.replace(',', '.') +
                     f'<br>({p:.1f}%)'.replace('.', ',')
                     for v, p in zip(d.values, pct)],
               textposition='outside', showlegend=False,
               hovertemplate='%{x}: %{y:,}<extra>' + str(ano) + '</extra>'),
        row=1, col=i)
# legenda explicando as classes (traços vazios)
for c in CLASSES:
    fig7.add_trace(go.Bar(x=[None], y=[None], name=c,
                          marker_color=COR_CLASSE[c]), row=1, col=1)
fig7.update_yaxes(title_text='Quantidade', row=1, col=1)
fig7.update_xaxes(type='category')
fig7.update_layout(
    title=f'<b>Classificação das Ocorrências por Ano ({ROT})</b>',
    template='plotly_white',
    font=dict(size=11),
    height=550,
    legend=legenda_h(-0.12),
    margin=dict(b=110)
)
salvar_grafico_acessivel(
    fig7, '07_tipos_ocorrencias.html', 'Classificação das Ocorrências'
)
print("✓ Gráfico 7 salvo")

print("\n✓ 7 gráficos gerados com sucesso!")
