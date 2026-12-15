import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL,
                            COR_CLASSE)

# Dados e anos vêm de comum_graficos (ANOS calculado do CSV; nenhum ano fixo)
df, ANOS, _ = carregar()
ROT = rotulo_anos(ANOS)
CLASSES = list(COR_CLASSE)  # sem vítima · com vítima · fatal

# Rampa de um matiz (azul-marinho) para totais
ESCALA_TOTAL = [[0, '#f1f5f8'], [1, COR_TOTAL]]
CURTO = {'Acidente sem Vítima': 'Sem vítima', 'Acidente com Vítima': 'Com vítima',
         'Acidente com Vítima Fatal': 'Fatal'}
LEG = dict(orientation='h', yanchor='bottom', y=1.0, xanchor='left', x=0,
           traceorder='normal', font=dict(size=11), title=dict(text=''))
PARCIAL = df['Data Abertura'].max()
NOTA_PARCIAL = f'dez/{PARCIAL.year} parcial até {PARCIAL:%d/%m}' if PARCIAL.month == 12 else ''


def titulo(txt, sub):
    """Título curto à esquerda com subtítulo em <sup>."""
    return dict(text=f'<b>{txt}</b><br><sup>{sub}</sup>', x=0, xanchor='left',
                font=dict(size=15), y=0.97, yanchor='top')


# Ocorrencia vem com caixa variável no CSV: normaliza para as chaves de COR_CLASSE
_MAPA = {c.lower(): c for c in CLASSES}
df['Ocorrencia'] = df['Ocorrencia'].astype(str).str.strip().str.lower().map(_MAPA)

print("Gerando gráficos de análise de padrões...")

# ===== GRÁFICO 19: DIA DA SEMANA x MÊS =====
DIAS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
dd = df.dropna(subset=['Data Abertura'])
cal = pd.crosstab(dd['Data Abertura'].dt.dayofweek, dd['Data Abertura'].dt.month)
cal = cal.reindex(index=range(7), columns=range(1, 13), fill_value=0)

fig19 = go.Figure(go.Heatmap(
    z=cal.values, x=MESES, y=DIAS, colorscale=ESCALA_TOTAL,
    text=cal.values, texttemplate='%{text:,}', textfont=dict(size=9),
    xgap=2, ygap=2, showscale=False,
    hovertemplate='%{y}, %{x}: %{z:,} acidentes<extra></extra>'))
fig19.update_layout(
    title=titulo('Em que dia da semana e mês há mais acidentes?',
                 f'Acidentes somados em {ROT}; quanto mais escuro, mais acidentes'),
    template='plotly_white', font=dict(size=11),
    margin=dict(l=45, r=15, t=80, b=40))
fig19.update_xaxes(side='bottom', automargin=True)
fig19.update_yaxes(autorange='reversed', automargin=True)
salvar_grafico_acessivel(fig19, '19_matriz_correlacao.html', 'Dia da semana e mês')
print("✓ Gráfico 19 salvo")

# ===== GRÁFICO 20: TOP RODOVIAS PERIGOSAS (ÍNDICE COMPOSTO) =====
# Índice por sinistro = 1 + 5*graves + 20*fatais; somado por rodovia e
# decomposto pela classificação do sinistro (a soma é o índice composto).
df['Indice'] = 1 + 5 * df['Grave'].fillna(0) + 20 * df['Fatal'].fillna(0)
ind = df.pivot_table(index='Rodovia', columns='Ocorrencia', values='Indice',
                     aggfunc='sum', fill_value=0).reindex(columns=CLASSES, fill_value=0)
ind['Total'] = ind.sum(axis=1)
TOP_N = 12
top_perigosas = ind.nlargest(TOP_N, 'Total')


def formatar_rodovia(r):
    try:
        return f"SP-{int(r):03d}"
    except (TypeError, ValueError):
        return f"SP-{r}"


top_perigosas_labels = [formatar_rodovia(r) for r in top_perigosas.index]

fig20 = go.Figure()
for c in CLASSES:
    fig20.add_trace(go.Bar(
        x=top_perigosas[c], y=top_perigosas_labels, orientation='h',
        name=CURTO[c], marker_color=COR_CLASSE[c],
        hovertemplate='%{y}<br>' + CURTO[c] + ': %{x:,.0f}<extra></extra>'))
fig20.add_trace(go.Scatter(
    x=top_perigosas['Total'], y=top_perigosas_labels, mode='text',
    text=[f"{int(v):,}".replace(',', '.') for v in top_perigosas['Total']],
    textposition='middle right', showlegend=False, hoverinfo='skip'))
fig20.update_layout(
    title=titulo(f'Quais as {TOP_N} rodovias mais perigosas?',
                 f'Índice = acidentes + 5×graves + 20×fatais, {ROT}'),
    xaxis_title='Índice de periculosidade',
    barmode='stack', template='plotly_white', font=dict(size=11),
    legend=LEG, margin=dict(l=10, r=15, t=115, b=10))
fig20.update_xaxes(range=[0, top_perigosas['Total'].max() * 1.15], automargin=True)
fig20.update_yaxes(autorange='reversed', automargin=True, title_text='')
salvar_grafico_acessivel(fig20, '20_top_rodovias_perigosas.html', 'Rodovias Mais Perigosas')
print("✓ Gráfico 20 salvo")

# ===== GRÁFICO 21: TAXA DE MORTALIDADE POR RODOVIA =====
rodovia_taxa = df.groupby('Rodovia').agg({
    'Fatal': 'sum',
    'Evento': 'count'
}).rename(columns={'Evento': 'Total'})

# Filtrar rodovias com pelo menos 100 acidentes
rodovia_taxa = rodovia_taxa[rodovia_taxa['Total'] >= 100]
rodovia_taxa['Taxa_Mortalidade'] = (rodovia_taxa['Fatal'] / rodovia_taxa['Total'] * 100)
top_taxa = rodovia_taxa.nlargest(12, 'Taxa_Mortalidade')
top_taxa_labels = [formatar_rodovia(r) for r in top_taxa.index]

fig21 = go.Figure()
fig21.add_trace(go.Bar(
    x=top_taxa['Taxa_Mortalidade'],
    y=top_taxa_labels,
    orientation='h',
    marker_color=COR_FATAL,
    customdata=top_taxa[['Fatal', 'Total']].values,
    hovertemplate='%{y}<br>Óbitos por 100 acidentes: %{x:.1f}'
                  '<br>Óbitos: %{customdata[0]:,.0f}'
                  '<br>Acidentes: %{customdata[1]:,.0f}<extra></extra>',
    text=[f"{v:.1f}" for v in top_taxa['Taxa_Mortalidade']],
    textposition='outside', cliponaxis=False
))
fig21.update_layout(
    title=titulo('Em quais rodovias o acidente mais mata?',
                 f'Óbitos por 100 acidentes, rodovias com 100+ acidentes, {ROT}'),
    xaxis_title='Óbitos por 100 acidentes',
    template='plotly_white', font=dict(size=11), showlegend=False,
    margin=dict(l=10, r=30, t=80, b=10)
)
fig21.update_xaxes(range=[0, top_taxa['Taxa_Mortalidade'].max() * 1.15], automargin=True)
fig21.update_yaxes(autorange='reversed', automargin=True)
salvar_grafico_acessivel(
    fig21,
    '21_taxa_mortalidade_rodovia.html',
    'Taxa de Mortalidade por Rodovia')
print("✓ Gráfico 21 salvo")

# ===== GRÁFICO 22: LINHA DO TEMPO MÊS A MÊS =====
df['Mes'] = df['Data Abertura'].dt.month
mensal = (df.groupby(['Ano', 'Mes', 'Ocorrencia']).size().unstack('Ocorrencia')
          .reindex(columns=CLASSES, fill_value=0).fillna(0))
obitos = df.groupby(['Ano', 'Mes'])['Fatal'].sum().reindex(mensal.index).fillna(0)
datas = [f"{int(a)}-{int(m):02d}-01" for a, m in mensal.index]

fig22 = make_subplots(specs=[[{"secondary_y": True}]])
for c in CLASSES:
    fig22.add_trace(
        go.Bar(x=datas, y=mensal[c], name=CURTO[c], marker_color=COR_CLASSE[c]),
        secondary_y=False
    )
fig22.add_trace(
    go.Scatter(x=datas, y=obitos, name='Óbitos (eixo dir.)',
               mode='lines+markers', line=dict(color=COR_FATAL, width=2, dash='dot'),
               marker=dict(size=4, color=COR_FATAL, line=dict(color='#ffffff', width=1))),
    secondary_y=True
)
sub22 = f'Acidentes por mês e óbitos, {ROT}'
if NOTA_PARCIAL:
    sub22 += f'; {NOTA_PARCIAL}'
fig22.update_layout(
    title=titulo('Como os acidentes variam mês a mês?', sub22),
    hovermode='x unified', template='plotly_white', font=dict(size=11),
    barmode='stack', legend=LEG,
    xaxis=dict(type='date', tickformat='%b/%y', dtick='M6', tickangle=-45, automargin=True),
    margin=dict(l=10, r=10, t=115, b=10)
)
fig22.update_yaxes(title_text='Acidentes', secondary_y=False, automargin=True)
fig22.update_yaxes(title_text='Óbitos', secondary_y=True, rangemode='tozero',
                   automargin=True, showgrid=False)
salvar_grafico_acessivel(fig22, '22_analise_sazonal.html', 'Análise Sazonal')
print("✓ Gráfico 22 salvo")

# ===== GRÁFICO 23: MÉDIA DE VÍTIMAS POR ACIDENTE, POR TIPO =====
# Média decomposta em leves / graves / fatais (a soma é a média total do tipo);
# tipos com poucos casos ficam de fora para evitar médias instáveis.
g23 = df.groupby('Tipo Acidente').agg(
    Leve=('Leve', 'mean'), Grave=('Grave', 'mean'), Fatal=('Fatal', 'mean'),
    Total=('Total de Vítimas', 'mean'), N=('Evento', 'count'))
g23 = g23[g23['N'] >= 100].nlargest(10, 'Total')
SEV = [('Leve', 'Leve', COR_LEVE), ('Grave', 'Grave', COR_GRAVE),
       ('Fatal', 'Fatal', COR_FATAL)]
fig23 = go.Figure()
for col, nome, cor in SEV:
    fig23.add_trace(go.Bar(
        x=g23[col], y=g23.index, orientation='h', marker_color=cor, name=nome,
        customdata=g23[['N']].values,
        hovertemplate='%{y}<br>' + nome + ': %{x:.2f} por acidente'
                      '<br>Acidentes: %{customdata[0]:,.0f}<extra></extra>'))
fig23.add_trace(go.Scatter(
    x=g23['Total'], y=g23.index, mode='text', showlegend=False, hoverinfo='skip',
    text=[f"{v:.2f}" for v in g23['Total']], textposition='middle right'))
fig23.update_layout(
    title=titulo('Quantas vítimas cada tipo de acidente causa, em média?',
                 f'Vítimas por acidente, tipos com 100+ casos, {ROT}'),
    xaxis_title='Vítimas por acidente', barmode='stack',
    template='plotly_white', font=dict(size=11), legend=LEG,
    margin=dict(l=10, r=15, t=115, b=10))
fig23.update_xaxes(range=[0, g23['Total'].max() * 1.15], automargin=True)
fig23.update_yaxes(autorange='reversed', automargin=True)
salvar_grafico_acessivel(fig23, '23_media_vitimas_tipo_acidente.html',
                         'Média de Vítimas por Tipo de Acidente')
print("✓ Gráfico 23 salvo")

print("\n✓ 5 gráficos de padrões e correlações gerados com sucesso!")
