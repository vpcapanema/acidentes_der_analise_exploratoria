import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_LEVE, COR_GRAVE, COR_FATAL, COR_NEUTRA)

# Carregar dados (todos os anos disponíveis no BI)
df, ANOS, COR_ANO = carregar()
df = df[df['Ano'].isin(ANOS)].copy()
ROT = rotulo_anos(ANOS)
VS = ' vs '.join(str(a) for a in ANOS)

COR_GRAV = {'Sem Vítimas': COR_NEUTRA, 'Leve': COR_LEVE, 'Grave': COR_GRAVE, 'Fatal': COR_FATAL}

print("Gerando análises estatísticas avançadas...")

# ===== GRÁFICO 14: ESTATÍSTICAS COMPARATIVAS =====
metricas = ['Leve', 'Grave', 'Fatal', 'Total de Vítimas']
fig14 = go.Figure()
for ano in ANOS:
    s = df[df['Ano'] == ano][metricas].sum()
    fig14.add_trace(go.Bar(
        x=metricas,
        y=s.values,
        name=str(ano),
        marker_color=COR_ANO[ano],
        text=[f"{int(v)}" for v in s.values],
        textposition='outside'
    ))
fig14.update_layout(
    title=f'<b>Comparação de Vítimas: {VS}</b>',
    xaxis_title='Categoria',
    yaxis_title='Quantidade',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=12),
    height=550,
    xaxis=dict(type='category'),
    legend=dict(orientation='h', yanchor='top', y=-0.20, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=130)
)
salvar_grafico_acessivel(fig14, '14_comparacao_vitimas.html', 'Comparação de Vítimas')
print("✓ Gráfico 14 salvo")

# ===== GRÁFICO 15: DENSIDADE DE ACIDENTES POR KM =====
df['Faixa_KM'] = pd.cut(df['Km'], bins=range(0, 700, 50), labels=[f"{i}-{i+50}" for i in range(0, 650, 50)])

fig15 = go.Figure()
for ano in ANOS:
    dens = df[df['Ano'] == ano]['Faixa_KM'].value_counts().sort_index()
    fig15.add_trace(go.Bar(x=dens.index.astype(str), y=dens.values, name=str(ano), marker_color=COR_ANO[ano]))
fig15.update_layout(
    title=f'<b>Densidade de Acidentes por Faixa de Quilometragem ({ROT})</b>',
    xaxis_title='Faixa de Quilometragem (km)',
    yaxis_title='Quantidade de Acidentes',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=10),
    height=550,
    xaxis=dict(type='category', tickangle=-45),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=120)
)
salvar_grafico_acessivel(fig15, '15_densidade_km.html', 'Densidade por Quilometragem')
print("✓ Gráfico 15 salvo")

# ===== GRÁFICO 16: ANÁLISE POR DIA DA SEMANA =====
df['Dia_Semana'] = df['Data Abertura'].dt.day_name()
dias_ordem = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
dias_pt = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']

fig16 = go.Figure()
for ano in ANOS:
    ds = df[df['Ano'] == ano]['Dia_Semana'].value_counts().reindex(dias_ordem, fill_value=0)
    fig16.add_trace(go.Bar(x=dias_pt, y=ds.values, name=str(ano), marker_color=COR_ANO[ano]))
fig16.update_layout(
    title=f'<b>Acidentes por Dia da Semana ({ROT})</b>',
    xaxis_title='Dia da Semana',
    yaxis_title='Quantidade',
    barmode='group',
    hovermode='x unified',
    template='plotly_white',
    font=dict(size=11),
    height=550,
    xaxis=dict(type='category'),
    legend=dict(orientation='h', yanchor='top', y=-0.18, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=130)
)
salvar_grafico_acessivel(fig16, '16_acidentes_dia_semana.html', 'Acidentes por Dia da Semana')
print("✓ Gráfico 16 salvo")

# ===== GRÁFICO 17: SCATTER PLOT - KM vs VÍTIMAS =====
fig17 = go.Figure()
for ano in ANOS:
    base = df[df['Ano'] == ano].dropna(subset=['Km', 'Total de Vítimas'])
    amostra = base.sample(min(1500, len(base)), random_state=42)
    fig17.add_trace(go.Scatter(
        x=amostra['Km'],
        y=amostra['Total de Vítimas'],
        mode='markers',
        name=str(ano),
        marker=dict(size=5, color=COR_ANO[ano], opacity=0.6),
        text=amostra['Rodovia'],
        hovertemplate='<b>Rodovia:</b> %{text}<br><b>KM:</b> %{x}<br><b>Vítimas:</b> %{y}'
    ))
fig17.update_layout(
    title=f'<b>Relação entre Quilometragem e Número de Vítimas ({ROT})</b>',
    xaxis_title='Quilometragem (km)',
    yaxis_title='Total de Vítimas',
    hovermode='closest',
    template='plotly_white',
    font=dict(size=11),
    height=650,
    legend=dict(orientation='h', yanchor='top', y=-0.15, xanchor='center', x=0.5, itemwidth=80),
    margin=dict(b=120)
)
salvar_grafico_acessivel(fig17, '17_scatter_km_vitimas.html', 'Relação KM x Vítimas')
print("✓ Gráfico 17 salvo")

# ===== GRÁFICO 18: DISTRIBUIÇÃO POR TIPO DE ACIDENTE E GRAVIDADE =====
df['Gravidade_Categoria'] = 'Sem Vítimas'
df.loc[df['Leve'] > 0, 'Gravidade_Categoria'] = 'Leve'
df.loc[df['Grave'] > 0, 'Gravidade_Categoria'] = 'Grave'
df.loc[df['Fatal'] > 0, 'Gravidade_Categoria'] = 'Fatal'

top_tipos = df['Tipo Acidente'].value_counts().head(8).index
df_tipos = df[df['Tipo Acidente'].isin(top_tipos)]

fig18 = make_subplots(
    rows=1, cols=len(ANOS),
    subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'bar'}] * len(ANOS)]
)

mostradas = set()
for col, ano in enumerate(ANOS, start=1):
    dados = df_tipos[df_tipos['Ano'] == ano]
    tipo_gravidade = pd.crosstab(dados['Tipo Acidente'], dados['Gravidade_Categoria'])
    for gravidade in ['Sem Vítimas', 'Leve', 'Grave', 'Fatal']:
        if gravidade not in tipo_gravidade.columns:
            continue
        fig18.add_trace(
            go.Bar(x=tipo_gravidade.index, y=tipo_gravidade[gravidade], name=gravidade,
                   marker_color=COR_GRAV[gravidade],
                   legendgroup=gravidade, showlegend=gravidade not in mostradas),
            row=1, col=col
        )
        mostradas.add(gravidade)
    fig18.update_xaxes(title_text='Tipo de Acidente', row=1, col=col, tickangle=-45)

fig18.update_layout(
    title_text=f'<b>Tipos de Acidentes por Categoria de Gravidade (Top 8) - {ROT}</b>',
    height=700,
    barmode='stack',
    template='plotly_white',
    font=dict(size=10),
    legend=dict(orientation='h', yanchor='top', y=-0.25, xanchor='center', x=0.5, itemwidth=60),
    margin=dict(b=150)
)
salvar_grafico_acessivel(fig18, '18_tipos_acidentes_gravidade.html', 'Tipos de Acidentes por Gravidade')
print("✓ Gráfico 18 salvo")

print("\n✓ 5 gráficos de análise estatística gerados com sucesso!")
