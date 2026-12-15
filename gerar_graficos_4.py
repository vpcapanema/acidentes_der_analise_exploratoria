import plotly.graph_objects as go
from plotly.subplots import make_subplots
from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL,
                            COR_CLASSE)

# Dados e anos vêm de comum_graficos (ANOS calculado do CSV; nenhum ano fixo)
df, ANOS, _ = carregar()
ROT = rotulo_anos(ANOS)
CLASSES = list(COR_CLASSE)  # sem vítima · com vítima · fatal

# Correlação (divergente): neutro, sem cores de gravidade
ESCALA_DIV = [[0, '#7a8691'], [0.5, '#ffffff'], [1, COR_TOTAL]]

# Ocorrencia vem com caixa variável no CSV: normaliza para as chaves de COR_CLASSE
_MAPA = {c.lower(): c for c in CLASSES}
df['Ocorrencia'] = df['Ocorrencia'].astype(str).str.strip().str.lower().map(_MAPA)

print("Gerando gráficos de análise de padrões...")

# ===== GRÁFICO 19: CORRELAÇÃO ENTRE VARIÁVEIS =====
df_numeric = df[['Km', 'Leve', 'Grave', 'Fatal', 'Total de Vítimas']].dropna()
corr_matrix = df_numeric.corr()

fig19 = go.Figure(data=go.Heatmap(
    z=corr_matrix.values,
    x=corr_matrix.columns,
    y=corr_matrix.columns,
    colorscale=ESCALA_DIV,
    zmin=-1, zmax=1, zmid=0,
    text=corr_matrix.values.round(3),
    texttemplate='%{text}',
    textfont={"size": 10},
    colorbar=dict(title="Correlação")
))
fig19.update_layout(
    title=f'<b>Matriz de Correlação de Variáveis ({ROT})</b>',
    height=500,
    font=dict(size=11)
)
salvar_grafico_acessivel(fig19, '19_matriz_correlacao.html', 'Matriz de Correlação')
print("✓ Gráfico 19 salvo")

# ===== GRÁFICO 20: TOP 20 RODOVIAS MAIS PERIGOSAS (ÍNDICE COMPOSTO) =====
# Índice por sinistro = 1 + 5*graves + 20*fatais; somado por rodovia e
# decomposto pela classificação do sinistro (a soma é o índice composto).
df['Indice'] = 1 + 5 * df['Grave'].fillna(0) + 20 * df['Fatal'].fillna(0)
ind = df.pivot_table(index='Rodovia', columns='Ocorrencia', values='Indice',
                     aggfunc='sum', fill_value=0).reindex(columns=CLASSES, fill_value=0)
ind['Total'] = ind.sum(axis=1)
top_perigosas = ind.nlargest(20, 'Total')


def formatar_rodovia(r):
    try:
        return f"SP-{int(r):03d}"
    except Exception:
        return f"SP-{r}"


top_perigosas_labels = [formatar_rodovia(r) for r in top_perigosas.index]

fig20 = go.Figure()
for c in CLASSES:
    fig20.add_trace(go.Bar(
        x=top_perigosas[c], y=top_perigosas_labels, orientation='h',
        name=c, marker_color=COR_CLASSE[c],
        hovertemplate='%{y}<br>' + c + ': %{x:,.0f}<extra></extra>'))
fig20.add_trace(go.Scatter(
    x=top_perigosas['Total'], y=top_perigosas_labels, mode='text',
    text=[f"{int(v)}" for v in top_perigosas['Total']], textposition='middle right',
    showlegend=False, hoverinfo='skip'))
fig20.update_layout(
    title=f'<b>Top 20 Rodovias Mais Perigosas (Índice Composto por Classificação) - {ROT}</b>',
    xaxis_title='Índice de Periculosidade (acidentes + 5×graves + 20×fatais)',
    yaxis_title='Rodovia',
    barmode='stack',
    template='plotly_white',
    font=dict(size=10),
    legend=dict(title='Classificação do acidente', orientation='h', y=-0.12),
    height=700
)
fig20.update_xaxes(range=[0, top_perigosas['Total'].max() * 1.1])
fig20.update_yaxes(autorange='reversed')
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
top_taxa = rodovia_taxa.nlargest(20, 'Taxa_Mortalidade')
top_taxa_labels = [formatar_rodovia(r) for r in top_taxa.index]

fig21 = go.Figure()
fig21.add_trace(go.Bar(
    x=top_taxa['Taxa_Mortalidade'],
    y=top_taxa_labels,
    orientation='h',
    name='Taxa de mortalidade (vítimas fatais por 100 acidentes)',
    marker_color=COR_FATAL,
    customdata=top_taxa[['Fatal', 'Total']].values,
    hovertemplate='%{y}<br>Taxa: %{x:.2f}%<br>Óbitos: %{customdata[0]:,.0f}'
                  '<br>Acidentes: %{customdata[1]:,.0f}<extra></extra>',
    text=[f"{v:.2f}%" for v in top_taxa['Taxa_Mortalidade']],
    textposition='outside'
))
fig21.update_layout(
    title=f'<b>Taxa de Mortalidade por Rodovia (com ≥100 acidentes) - {ROT}</b>',
    xaxis_title='Taxa de Mortalidade (%)',
    yaxis_title='Rodovia',
    template='plotly_white',
    font=dict(size=10),
    showlegend=False,
    height=700
)
fig21.update_yaxes(autorange='reversed')
salvar_grafico_acessivel(
    fig21,
    '21_taxa_mortalidade_rodovia.html',
    'Taxa de Mortalidade por Rodovia')
print("✓ Gráfico 21 salvo")

# ===== GRÁFICO 22: ANÁLISE SAZONAL (LINHA DO TEMPO MÊS A MÊS) =====
df['Mes'] = df['Data Abertura'].dt.month
mensal = (df.groupby(['Ano', 'Mes', 'Ocorrencia']).size().unstack('Ocorrencia')
          .reindex(columns=CLASSES, fill_value=0).fillna(0))
obitos = df.groupby(['Ano', 'Mes'])['Fatal'].sum().reindex(mensal.index).fillna(0)
datas = [f"{int(a)}-{int(m):02d}-01" for a, m in mensal.index]

fig22 = make_subplots(specs=[[{"secondary_y": True}]])
for c in CLASSES:
    fig22.add_trace(
        go.Bar(x=datas, y=mensal[c], name=c, marker_color=COR_CLASSE[c]),
        secondary_y=False
    )
fig22.add_trace(
    go.Scatter(x=datas, y=obitos, name='Óbitos (vítimas fatais, eixo direito)',
               mode='lines+markers', line=dict(color=COR_FATAL, width=2, dash='dot'),
               marker=dict(size=5, color=COR_FATAL, line=dict(color='#ffffff', width=1))),
    secondary_y=True
)
ult = df['Data Abertura'].max()
if ult.is_month_end is False:
    fig22.add_annotation(
        x=datas[-1], y=1.0, yref='paper', text=f"Parcial: até {ult:%d/%m/%Y}",
        showarrow=False, yanchor='bottom', xanchor='right', font=dict(size=10, color='#555'))

fig22.update_layout(
    title=f'<b>Análise Sazonal: Acidentes por Classificação e Óbitos, mês a mês ({ROT})</b>',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=700,
    barmode='stack',
    xaxis=dict(type='date', tickformat='%b/%Y', dtick='M3', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5),
    margin=dict(b=150)
)
fig22.update_yaxes(title_text='Quantidade de Acidentes', secondary_y=False)
fig22.update_yaxes(title_text='Quantidade de Óbitos', secondary_y=True, rangemode='tozero')
salvar_grafico_acessivel(fig22, '22_analise_sazonal.html', 'Análise Sazonal')
print("✓ Gráfico 22 salvo")

# ===== GRÁFICO 23: MÉDIA DE VÍTIMAS POR ACIDENTE, POR TIPO =====
# Média de vítimas por acidente decomposta em leves / graves / fatais
# (a soma das três é a média total de vítimas do tipo).
fig23 = make_subplots(
    rows=1, cols=len(ANOS),
    subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'bar'}] * len(ANOS)]
)
SEV = [('Leve', 'Vítimas leves', COR_LEVE), ('Grave', 'Vítimas graves', COR_GRAVE),
       ('Fatal', 'Vítimas fatais', COR_FATAL)]
for k, ano in enumerate(ANOS, start=1):
    g = df[df['Ano'] == ano].groupby('Tipo Acidente')[
        ['Leve', 'Grave', 'Fatal', 'Total de Vítimas']].mean()
    g = g.nlargest(15, 'Total de Vítimas')
    for col, nome, cor in SEV:
        fig23.add_trace(
            go.Bar(x=g[col], y=g.index, orientation='h', marker_color=cor,
                   name=nome, legendgroup=col, showlegend=(k == 1),
                   hovertemplate='%{y}<br>' + nome + ': %{x:.3f}<extra>' + str(ano) + '</extra>'),
            row=1, col=k
        )
    fig23.update_xaxes(title_text='Média de Vítimas', row=1, col=k)
    fig23.update_yaxes(autorange='reversed', row=1, col=k)
fig23.update_layout(
    title_text=f'<b>Média de Vítimas por Tipo de Acidente (Top 15) - {ROT}</b>',
    height=650,
    barmode='stack',
    legend=dict(orientation='h', y=-0.12),
    template='plotly_white',
    font=dict(size=10)
)
salvar_grafico_acessivel(fig23, '23_media_vitimas_tipo_acidente.html',
                         'Média de Vítimas por Tipo de Acidente')
print("✓ Gráfico 23 salvo")

print("\n✓ 5 gráficos de padrões e correlações gerados com sucesso!")
