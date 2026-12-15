import plotly.graph_objects as go

from comum_graficos import (
    carregar, salvar_grafico_acessivel,
    COR_CLASSE, COR_LEVE, COR_GRAVE, COR_FATAL, COR_TOTAL
)

df, ANOS, _ = carregar()

print("Gerando gráficos interativos...")

# Classificação normalizada (a capitalização varia entre anos)
_CLASSES = {k.lower(): k for k in COR_CLASSE}
df['Classe'] = df['Ocorrencia'].str.strip().str.lower().map(_CLASSES)
CLASSES = list(COR_CLASSE)
CURTO = {'Acidente sem Vítima': 'Sem vítima', 'Acidente com Vítima': 'Com vítima',
         'Acidente com Vítima Fatal': 'Fatal'}
COR_GRAV = {'Leve': COR_LEVE, 'Grave': COR_GRAVE, 'Fatal': COR_FATAL}
GRAVIDADES = list(COR_GRAV)
ANOS_TXT = [str(a) for a in ANOS]

_ULT = df['Data Abertura'].max()
NOTA_PARCIAL = (f'{ANOS[-1]} até {_ULT:%d/%m}'
                if _ULT.month != 12 or _ULT.day < 31 else '')
NOTA_VIT = 'Registro de vítimas mudou em 2025'
ESCALA_TOTAL = [[0, '#f2f6f9'], [1, COR_TOTAL]]


def pt(v):
    """Número com ponto de milhar."""
    return f'{int(v):,}'.replace(',', '.')


def formata(fig, titulo, sub, **eixos):
    """Título curto à esquerda, legenda única horizontal acima do gráfico."""
    fig.update_layout(
        title=dict(text=f'<b>{titulo}</b><br><sup>{sub}</sup>', x=0.005, xref='container',
                   xanchor='left', y=0.97, yanchor='top', font=dict(size=15)),
        template='plotly_white', font=dict(size=12),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='left', x=0,
                    title_text='', itemwidth=40, traceorder='normal'),
        **eixos
    )
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)


def barras_classe(x, tabela, horizontal=False, **kw):
    """Uma barra por classificação (cores fixas, nomes curtos)."""
    for c in CLASSES:
        ob = dict(orientation='h', y=x, x=tabela[c].values) if horizontal \
            else dict(x=x, y=tabela[c].values)
        yield go.Bar(name=CURTO[c], marker_color=COR_CLASSE[c], **ob, **kw)


def rotulos_total(fig, x, totais, horizontal=False):
    """Traço invisível que escreve o total no fim da pilha."""
    txt = [pt(t) for t in totais]
    if horizontal:
        fig.add_trace(go.Scatter(x=totais, y=x, mode='text', text=txt,
                                 textposition='middle right', showlegend=False,
                                 hoverinfo='skip', cliponaxis=False))
    else:
        fig.add_trace(go.Scatter(x=x, y=totais, mode='text', text=txt,
                                 textposition='top center', showlegend=False,
                                 hoverinfo='skip', cliponaxis=False))


def sub_com(*partes):
    return ' · '.join(p for p in partes if p)


ac = df.groupby(['Ano', 'Classe']).size().unstack(fill_value=0).reindex(ANOS)[CLASSES]
vit = df.groupby('Ano')[GRAVIDADES].sum().reindex(ANOS)

# ===== GRÁFICO 1: acidentes por ano =====
fig1 = go.Figure(list(barras_classe(ANOS_TXT, ac)))
rotulos_total(fig1, ANOS_TXT, ac.sum(axis=1).values)
formata(fig1, 'Quantos acidentes ocorrem por ano?',
        sub_com('Total no topo, por classificação', NOTA_PARCIAL),
        barmode='stack', hovermode='x unified',
        yaxis=dict(title='Acidentes', rangemode='tozero'),
        xaxis=dict(type='category'))
salvar_grafico_acessivel(fig1, '01_total_acidentes_por_ano.html',
                         'Acidentes por Ano e Classificação')
print("✓ Gráfico 1 salvo")

# ===== GRÁFICO 2: peso de cada gravidade nas vítimas (100%) =====
pct = vit.div(vit.sum(axis=1), axis=0) * 100
fig2 = go.Figure()
for g in GRAVIDADES:
    fig2.add_trace(go.Bar(
        y=ANOS_TXT, x=pct[g].values, name=g, orientation='h', marker_color=COR_GRAV[g],
        text=[f'{p:.1f}%'.replace('.', ',') for p in pct[g].values],
        textposition='inside', insidetextanchor='middle',
        textfont=dict(color='white', size=12),
        customdata=vit[g].values,
        hovertemplate='%{y}: %{customdata:,} vítimas (%{x:.1f}%)<extra>' + g + '</extra>'))
formata(fig2, 'Qual a gravidade das vítimas?',
        sub_com('% de cada gravidade, por ano', NOTA_PARCIAL, NOTA_VIT),
        barmode='stack', xaxis=dict(title='% das vítimas', range=[0, 100], ticksuffix='%'),
        yaxis=dict(type='category', autorange='reversed', title=''))
fig2.update_traces(textangle=0)
salvar_grafico_acessivel(fig2, '02_vitimas_por_gravidade.html', 'Gravidade das Vítimas por Ano')
print("✓ Gráfico 2 salvo")

# ===== GRÁFICO 3: total de vítimas por ano =====
fig3 = go.Figure()
for g in GRAVIDADES:
    fig3.add_trace(go.Bar(x=ANOS_TXT, y=vit[g].values, name=g, marker_color=COR_GRAV[g]))
rotulos_total(fig3, ANOS_TXT, vit.sum(axis=1).values)
formata(fig3, 'Quantas vítimas por ano?',
        sub_com('Total no topo, por gravidade', NOTA_PARCIAL, NOTA_VIT),
        barmode='stack', hovermode='x unified',
        yaxis=dict(title='Vítimas', rangemode='tozero'), xaxis=dict(type='category'))
salvar_grafico_acessivel(fig3, '03_total_vitimas_por_ano.html', 'Total de Vítimas por Ano')
print("✓ Gráfico 3 salvo")

# ===== GRÁFICO 4: tipos de acidente (período todo, horizontal) =====
TOP_T = 10
tip = df.assign(Tipo=df['Tipo Acidente'].str.strip().str.capitalize())
cats = tip['Tipo'].value_counts().head(TOP_T).index.tolist()
tt = tip.groupby(['Tipo', 'Classe']).size().unstack(fill_value=0).reindex(cats)[CLASSES]
fig4 = go.Figure(list(barras_classe(cats, tt, horizontal=True)))
rotulos_total(fig4, cats, tt.sum(axis=1).values, horizontal=True)
formata(fig4, 'Quais tipos de acidente mais pesam?',
        sub_com(f'Top {TOP_T}, {ANOS[0]}-{ANOS[-1]}, por classificação', NOTA_PARCIAL),
        barmode='stack', hovermode='y unified',
        xaxis=dict(title='Acidentes', rangemode='tozero'),
        yaxis=dict(autorange='reversed', title=''))
salvar_grafico_acessivel(fig4, '04_tipos_acidentes.html', 'Tipos de Acidentes')
print("✓ Gráfico 4 salvo")

# ===== GRÁFICO 5: rodovias x ano (mapa de calor) =====
TOP_R = 12
rod = df['Rodovia'].astype(str).str.strip()
top_r = rod.value_counts().head(TOP_R).index.tolist()
mr = df.assign(R=rod).groupby(['R', 'Ano']).size().unstack(fill_value=0)
mr = mr.reindex(top_r).reindex(columns=ANOS, fill_value=0)
fig5 = go.Figure(go.Heatmap(
    z=mr.values, x=ANOS_TXT, y=[f'Rod. {r}' for r in top_r], colorscale=ESCALA_TOTAL,
    xgap=2, ygap=2, showscale=False, texttemplate='%{z:,}', textfont=dict(size=12),
    hovertemplate='%{y}, %{x}: %{z:,} acidentes<extra></extra>'))
formata(fig5, 'Quais rodovias concentram acidentes?',
        sub_com(f'Top {TOP_R} · acidentes por ano (mais escuro = mais)', NOTA_PARCIAL),
        xaxis=dict(type='category', side='top', title=''),
        yaxis=dict(autorange='reversed', type='category', title=''))
fig5.update_layout(legend=dict(visible=False))
salvar_grafico_acessivel(fig5, '05_rodovias_mais_acidentes.html', 'Rodovias com Mais Acidentes')
print("✓ Gráfico 5 salvo")

# ===== GRÁFICO 6: regionais (período todo, horizontal) =====
reg = df['Regional'].astype(str).str.strip()
reg = reg[reg.str.upper().str.startswith('CR')]
dr = df.loc[reg.index].assign(Reg=reg)
ordem = reg.value_counts().index.tolist()
tr = dr.groupby(['Reg', 'Classe']).size().unstack(fill_value=0).reindex(ordem)[CLASSES]
fig6 = go.Figure(list(barras_classe(ordem, tr, horizontal=True)))
rotulos_total(fig6, ordem, tr.sum(axis=1).values, horizontal=True)
formata(fig6, 'Quais regionais têm mais acidentes?',
        sub_com(f'{ANOS[0]}-{ANOS[-1]}, por classificação', NOTA_PARCIAL),
        barmode='stack', hovermode='y unified',
        xaxis=dict(title='Acidentes', rangemode='tozero'),
        yaxis=dict(autorange='reversed', type='category', title='', dtick=1))
salvar_grafico_acessivel(fig6, '06_acidentes_por_regional.html', 'Acidentes por Regional')
print("✓ Gráfico 6 salvo")

# ===== GRÁFICO 7: proporção de cada classificação por ano (100%) =====
pc = ac.div(ac.sum(axis=1), axis=0) * 100
fig7 = go.Figure()
for c in CLASSES:
    fig7.add_trace(go.Bar(
        x=ANOS_TXT, y=pc[c].values, name=CURTO[c], marker_color=COR_CLASSE[c],
        text=[f'{p:.1f}%'.replace('.', ',') for p in pc[c].values],
        textposition='inside', insidetextanchor='middle', textfont=dict(color='white'),
        customdata=ac[c].values,
        hovertemplate='%{x}: %{customdata:,} acidentes (%{y:.1f}%)<extra>' + CURTO[c]
        + '</extra>'))
formata(fig7, 'Qual a gravidade dos acidentes?',
        sub_com('% por classificação, por ano', NOTA_PARCIAL),
        barmode='stack', yaxis=dict(title='% dos acidentes', range=[0, 100], ticksuffix='%'),
        xaxis=dict(type='category'))
salvar_grafico_acessivel(fig7, '07_tipos_ocorrencias.html', 'Classificação das Ocorrências')
print("✓ Gráfico 7 salvo")

print("\n✓ 7 gráficos gerados com sucesso!")
