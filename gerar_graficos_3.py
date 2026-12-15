import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_LEVE, COR_GRAVE, COR_FATAL, COR_CLASSE)

# Carregar dados (todos os anos disponíveis no BI)
df, ANOS, _ = carregar()
df = df[df['Ano'].isin(ANOS)].copy()
ROT = rotulo_anos(ANOS)

# Classificação da ocorrência -> cor (azul sem vítima, amarelo com vítima, vermelho fatal)
CLASSES = [('Acidente sem Vítima', 'Sem vítima'),
           ('Acidente com Vítima', 'Com vítima'),
           ('Acidente com Vítima Fatal', 'Com vítima fatal')]
_norm = {k.lower(): k for k, _ in CLASSES}
df['Classe'] = df['Ocorrencia'].str.strip().str.lower().map(_norm)
ROT_CLASSE = dict(CLASSES)
LEG = dict(orientation='h', yanchor='top', xanchor='center', x=0.5)

print("Gerando análises estatísticas avançadas...")


def barras_classe(fig, dados, x, row=None, col=None, mostradas=None, ordem=None):
    """Adiciona barras empilhadas por classificação (3 cores)."""
    ct = pd.crosstab(dados[x], dados['Classe'])
    if ordem is not None:
        ct = ct.reindex(ordem, fill_value=0)
    for chave, rot in CLASSES:
        y = ct[chave] if chave in ct.columns else pd.Series(0, index=ct.index)
        xs = [str(v) for v in ct.index]
        kw = {} if row is None else dict(row=row, col=col)
        fig.add_trace(go.Bar(x=xs, y=y.values, name=rot, marker_color=COR_CLASSE[chave],
                             legendgroup=chave, showlegend=chave not in mostradas),
                      **kw)
        mostradas.add(chave)


# ===== GRÁFICO 14: VÍTIMAS POR ANO E GRAVIDADE =====
fig14 = go.Figure()
for nome, cor in (('Leve', COR_LEVE), ('Grave', COR_GRAVE), ('Fatal', COR_FATAL)):
    v = [int(df[df['Ano'] == a][nome].sum()) for a in ANOS]
    fig14.add_trace(go.Bar(x=[str(a) for a in ANOS], y=v, name=nome, marker_color=cor,
                           text=[f"{x:,}".replace(',', '.') for x in v], textposition='inside'))
tot = [int(df[df['Ano'] == a][['Leve', 'Grave', 'Fatal']].sum().sum()) for a in ANOS]
fig14.add_trace(go.Scatter(x=[str(a) for a in ANOS], y=tot, mode='text', showlegend=False,
                           text=[f"<b>Total: {t:,}</b>".replace(',', '.') for t in tot],
                           textposition='top center', hoverinfo='skip'))
fig14.update_layout(
    title=f'<b>Vítimas por Ano e Gravidade ({ROT})</b>',
    xaxis_title='Ano', yaxis_title='Vítimas', barmode='stack',
    hovermode='x unified', template='plotly_white', font=dict(size=12), height=550,
    xaxis=dict(type='category'),
    legend=dict(LEG, y=-0.15), margin=dict(b=110)
)
salvar_grafico_acessivel(fig14, '14_comparacao_vitimas.html', 'Comparação de Vítimas')
print("✓ Gráfico 14 salvo")

# ===== GRÁFICO 15: DENSIDADE DE ACIDENTES POR KM =====
rotulos_km = [f"{i}-{i + 50}" for i in range(0, 650, 50)]
df['Faixa_KM'] = pd.cut(df['Km'], bins=range(0, 700, 50), labels=rotulos_km)

fig15 = make_subplots(rows=len(ANOS), cols=1, shared_xaxes=True, vertical_spacing=0.05,
                      subplot_titles=[str(a) for a in ANOS])
mostradas = set()
for i, ano in enumerate(ANOS, start=1):
    barras_classe(fig15, df[df['Ano'] == ano], 'Faixa_KM', row=i, col=1,
                  mostradas=mostradas, ordem=rotulos_km)
    fig15.update_yaxes(title_text='Acidentes', row=i, col=1)
fig15.update_xaxes(title_text='Faixa de Quilometragem (km)', tickangle=-45, row=len(ANOS), col=1)
fig15.update_layout(
    title=f'<b>Densidade de Acidentes por Faixa de Quilometragem e Classificação ({ROT})</b>',
    barmode='stack', hovermode='x unified', template='plotly_white',
    font=dict(size=10), height=300 * len(ANOS) + 150,
    legend=dict(LEG, y=-0.08), margin=dict(b=130)
)
salvar_grafico_acessivel(fig15, '15_densidade_km.html', 'Densidade por Quilometragem')
print("✓ Gráfico 15 salvo")

# ===== GRÁFICO 16: ANÁLISE POR DIA DA SEMANA =====
df['Dia_Semana'] = df['Data Abertura'].dt.day_name()
dias_ordem = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
dias_pt = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
df['Dia_Semana'] = df['Dia_Semana'].map(dict(zip(dias_ordem, dias_pt)))

fig16 = make_subplots(rows=1, cols=len(ANOS), shared_yaxes=True, horizontal_spacing=0.02,
                      subplot_titles=[str(a) for a in ANOS])
mostradas = set()
for col, ano in enumerate(ANOS, start=1):
    barras_classe(fig16, df[df['Ano'] == ano], 'Dia_Semana', row=1, col=col,
                  mostradas=mostradas, ordem=dias_pt)
    fig16.update_xaxes(tickangle=-45, row=1, col=col)
fig16.update_yaxes(title_text='Acidentes', row=1, col=1)
fig16.update_layout(
    title=f'<b>Acidentes por Dia da Semana e Classificação ({ROT})</b>',
    barmode='stack', hovermode='x unified', template='plotly_white',
    font=dict(size=11), height=550,
    legend=dict(LEG, y=-0.2), margin=dict(b=140)
)
salvar_grafico_acessivel(fig16, '16_acidentes_dia_semana.html', 'Acidentes por Dia da Semana')
print("✓ Gráfico 16 salvo")

# ===== GRÁFICO 17: SCATTER PLOT - KM vs VÍTIMAS =====
fig17 = make_subplots(rows=1, cols=len(ANOS), shared_yaxes=True, horizontal_spacing=0.02,
                      subplot_titles=[str(a) for a in ANOS])
mostradas = set()
for col, ano in enumerate(ANOS, start=1):
    base = df[(df['Ano'] == ano)].dropna(subset=['Km', 'Total de Vítimas', 'Classe'])
    amostra = base.sample(min(1500, len(base)), random_state=42)
    for chave, rot in CLASSES:
        a = amostra[amostra['Classe'] == chave]
        fig17.add_trace(go.Scatter(
            x=a['Km'], y=a['Total de Vítimas'], mode='markers', name=rot,
            legendgroup=chave, showlegend=chave not in mostradas,
            marker=dict(size=5, color=COR_CLASSE[chave], opacity=0.6),
            text=a['Rodovia'],
            hovertemplate='<b>Rodovia:</b> %{text}<br><b>KM:</b> %{x}<br><b>Vítimas:</b> %{y}'
        ), row=1, col=col)
        mostradas.add(chave)
    fig17.update_xaxes(title_text='Quilometragem (km)', row=1, col=col)
fig17.update_yaxes(title_text='Total de Vítimas', row=1, col=1)
fig17.update_layout(
    title=f'<b>Relação entre Quilometragem e Número de Vítimas por Classificação ({ROT})</b>',
    hovermode='closest', template='plotly_white', font=dict(size=11), height=650,
    legend=dict(LEG, y=-0.15, itemsizing='constant'), margin=dict(b=120)
)
salvar_grafico_acessivel(fig17, '17_scatter_km_vitimas.html', 'Relação KM x Vítimas')
print("✓ Gráfico 17 salvo")

# ===== GRÁFICO 18: DISTRIBUIÇÃO POR TIPO DE ACIDENTE E CLASSIFICAÇÃO =====
top_tipos = df['Tipo Acidente'].value_counts().head(8).index
df_tipos = df[df['Tipo Acidente'].isin(top_tipos)]

fig18 = make_subplots(
    rows=1, cols=len(ANOS), shared_yaxes=True, horizontal_spacing=0.02,
    subplot_titles=[str(a) for a in ANOS],
    specs=[[{'type': 'bar'}] * len(ANOS)]
)
mostradas = set()
for col, ano in enumerate(ANOS, start=1):
    barras_classe(fig18, df_tipos[df_tipos['Ano'] == ano], 'Tipo Acidente', row=1, col=col,
                  mostradas=mostradas, ordem=list(top_tipos))
    fig18.update_xaxes(title_text='Tipo de Acidente', row=1, col=col, tickangle=-45)

fig18.update_layout(
    title_text=f'<b>Tipos de Acidentes por Classificação (Top 8) - {ROT}</b>',
    height=700, barmode='stack', template='plotly_white', font=dict(size=10),
    legend=dict(LEG, y=-0.3, itemwidth=60), margin=dict(b=170)
)
salvar_grafico_acessivel(
    fig18,
    '18_tipos_acidentes_gravidade.html',
    'Tipos de Acidentes por Gravidade')
print("✓ Gráfico 18 salvo")

print("\n✓ 5 gráficos de análise estatística gerados com sucesso!")
