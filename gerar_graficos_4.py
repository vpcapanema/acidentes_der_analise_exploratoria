import plotly.graph_objects as go
from plotly.subplots import make_subplots
from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_NEUTRA)

# Dados e anos vêm de comum_graficos (ANOS calculado do CSV; nenhum ano fixo)
df, ANOS, COR_ANO = carregar()
ROT = rotulo_anos(ANOS)
DASHES = ['solid', 'dash', 'dot', 'dashdot', 'longdash']

# Escalas de um matiz só (azul-petróleo do total), sem cores de gravidade
ESCALA_SEQ = [[0, '#dfe7ee'], [1, COR_TOTAL]]
ESCALA_DIV = [[0, '#7a8691'], [0.5, '#ffffff'], [1, COR_TOTAL]]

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
rodovia_stats = df.groupby('Rodovia').agg({
    'Evento': 'count',
    'Fatal': 'sum',
    'Grave': 'sum',
    'Total de Vítimas': 'sum'
}).rename(columns={'Evento': 'Total_Acidentes'})

# Índice composto: acidentes + 5*graves + 20*fatais
rodovia_stats['Indice_Periculosidade'] = (
    rodovia_stats['Total_Acidentes'] * 1 +
    rodovia_stats['Grave'] * 5 +
    rodovia_stats['Fatal'] * 20
)

top_perigosas = rodovia_stats.nlargest(20, 'Indice_Periculosidade')

def formatar_rodovia(r):
    try:
        return f"SP-{int(r):03d}"
    except Exception:
        return f"SP-{r}"

top_perigosas_labels = [formatar_rodovia(r) for r in top_perigosas.index]

fig20 = go.Figure()
fig20.add_trace(go.Bar(
    x=top_perigosas['Indice_Periculosidade'],
    y=top_perigosas_labels,
    orientation='h',
    marker=dict(
        color=top_perigosas['Total de Vítimas'],
        colorscale=ESCALA_SEQ,
        showscale=True,
        colorbar=dict(title="Total de<br>Vítimas")
    ),
    text=[f"{int(v)}" for v in top_perigosas['Indice_Periculosidade']],
    textposition='outside'
))
fig20.update_layout(
    title=f'<b>Top 20 Rodovias Mais Perigosas (Índice Composto) - {ROT}</b>',
    xaxis_title='Índice de Periculosidade',
    yaxis_title='Rodovia',
    template='plotly_white',
    font=dict(size=10),
    height=700
)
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
    marker=dict(
        color=top_taxa['Total'],
        colorscale=ESCALA_SEQ,
        showscale=True,
        colorbar=dict(title="Total de<br>Acidentes")
    ),
    text=[f"{v:.2f}%" for v in top_taxa['Taxa_Mortalidade']],
    textposition='outside'
))
fig21.update_layout(
    title=f'<b>Taxa de Mortalidade por Rodovia (com ≥100 acidentes) - {ROT}</b>',
    xaxis_title='Taxa de Mortalidade (%)',
    yaxis_title='Rodovia',
    template='plotly_white',
    font=dict(size=10),
    height=700
)
fig21.update_yaxes(autorange='reversed')
salvar_grafico_acessivel(fig21, '21_taxa_mortalidade_rodovia.html', 'Taxa de Mortalidade por Rodovia')
print("✓ Gráfico 21 salvo")

# ===== GRÁFICO 22: ANÁLISE SAZONAL =====
df['Mes'] = df['Data Abertura'].dt.month
meses_pt = {1:'Janeiro', 2:'Fevereiro', 3:'Março', 4:'Abril', 5:'Maio', 6:'Junho',
            7:'Julho', 8:'Agosto', 9:'Setembro', 10:'Outubro', 11:'Novembro', 12:'Dezembro'}
df['Mes_Nome'] = df['Mes'].map(meses_pt)
ordem_meses = list(meses_pt.values())

sazonal = {}
for ano in ANOS:
    s = df[df['Ano'] == ano].groupby('Mes_Nome').agg({'Evento': 'count', 'Fatal': 'sum'})
    sazonal[ano] = s.reindex([m for m in ordem_meses if m in s.index])

fig22 = make_subplots(specs=[[{"secondary_y": True}]])
for ano in ANOS:
    fig22.add_trace(
        go.Bar(x=sazonal[ano].index, y=sazonal[ano]['Evento'], name=f'Acidentes {ano}',
               marker_color=COR_ANO[ano], opacity=0.85),
        secondary_y=False
    )
for k, ano in enumerate(ANOS):
    fig22.add_trace(
        go.Scatter(x=sazonal[ano].index, y=sazonal[ano]['Fatal'], name=f'Óbitos {ano}',
                   mode='lines+markers',
                   line=dict(color=COR_ANO[ano], width=3, dash=DASHES[k % len(DASHES)])),
        secondary_y=True
    )

fig22.update_layout(
    title=f'<b>Análise Sazonal: Acidentes vs Óbitos ({ROT})</b>',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=700,
    barmode='group',
    xaxis=dict(type='category', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=60),
    margin=dict(b=150)
)
fig22.update_yaxes(title_text='Quantidade de Acidentes', secondary_y=False)
fig22.update_yaxes(title_text='Quantidade de Óbitos', secondary_y=True)
salvar_grafico_acessivel(fig22, '22_analise_sazonal.html', 'Análise Sazonal')
print("✓ Gráfico 22 salvo")

# ===== GRÁFICO 23: MÉDIA DE VÍTIMAS POR ACIDENTE, POR TIPO =====
fig23 = make_subplots(
    rows=1, cols=len(ANOS),
    subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'bar'}] * len(ANOS)]
)
for k, ano in enumerate(ANOS, start=1):
    media = df[df['Ano'] == ano].groupby('Tipo Acidente')['Total de Vítimas'].mean().nlargest(15)
    fig23.add_trace(
        go.Bar(x=media.values, y=media.index, orientation='h',
               marker_color=COR_ANO[ano], name=str(ano)),
        row=1, col=k
    )
    fig23.update_xaxes(title_text='Média de Vítimas', row=1, col=k)
    fig23.update_yaxes(autorange='reversed', row=1, col=k)
fig23.update_layout(
    title_text=f'<b>Média de Vítimas por Tipo de Acidente (Top 15) - {ROT}</b>',
    height=600,
    showlegend=False,
    template='plotly_white',
    font=dict(size=10)
)
salvar_grafico_acessivel(fig23, '23_media_vitimas_tipo_acidente.html', 'Média de Vítimas por Tipo de Acidente')
print("✓ Gráfico 23 salvo")

print("\n✓ 5 gráficos de padrões e correlações gerados com sucesso!")
