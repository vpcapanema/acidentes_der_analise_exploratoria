import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_LEVE, COR_GRAVE, COR_FATAL, COR_CLASSE, COR_TOTAL)

# Carregar dados (todos os anos disponíveis no BI)
df, ANOS, _ = carregar()
df = df[df['Ano'].isin(ANOS)].copy()
ROT = rotulo_anos(ANOS)
NOTA_PARCIAL = f'{max(ANOS)} inclui dezembro parcial (até 15/12)'
NOTA_REGISTRO = 'Em 2025 mudou o registro de vítimas'
FONTE_TIT = dict(size=15)

# Classificação da ocorrência -> cor (azul sem vítima, amarelo com vítima, vermelho fatal)
CLASSES = [('Acidente sem Vítima', 'Sem vítima'),
           ('Acidente com Vítima', 'Com vítima'),
           ('Acidente com Vítima Fatal', 'Fatal')]
_norm = {k.lower(): k for k, _ in CLASSES}
df['Classe'] = df['Ocorrencia'].str.strip().str.lower().map(_norm)
LEG = dict(orientation='h', yanchor='bottom', y=1.0, xanchor='left', x=0,
           font=dict(size=11), title_text='', traceorder='normal')
MARGEM = dict(l=10, r=15, t=95, b=10)


def milhar(n):
    """Formata inteiro com ponto de milhar."""
    return f"{int(n):,}".replace(',', '.')


def titulo(texto, sub):
    """Título curto à esquerda com subtítulo em <sup>."""
    return dict(text=f'<b>{texto}</b><br><sup>{sub}</sup>', x=0, xanchor='left',
                y=0.97, yanchor='top', font=FONTE_TIT)


print("Gerando análises estatísticas avançadas...")

# ===== GRÁFICO 14: VÍTIMAS POR ANO E GRAVIDADE =====
fig14 = go.Figure()
anos_x = [str(a) for a in ANOS]
for nome, cor in (('Leve', COR_LEVE), ('Grave', COR_GRAVE), ('Fatal', COR_FATAL)):
    v = [int(df[df['Ano'] == a][nome].sum()) for a in ANOS]
    fig14.add_trace(go.Bar(x=anos_x, y=v, name=nome, marker_color=cor,
                           text=[milhar(x) for x in v], textposition='inside',
                           textfont=dict(color='white', size=11)))
tot = [int(df[df['Ano'] == a][['Leve', 'Grave', 'Fatal']].sum().sum()) for a in ANOS]
fig14.add_trace(go.Scatter(x=anos_x, y=tot, mode='text', showlegend=False,
                           text=[f"<b>{milhar(t)}</b>" for t in tot],
                           textposition='top center', hoverinfo='skip',
                           cliponaxis=False))
fig14.update_layout(
    title=titulo('Quantas vítimas por ano e qual a gravidade?',
                 f'Total no topo · {NOTA_REGISTRO} · {NOTA_PARCIAL}'),
    barmode='stack', hovermode='x unified', template='plotly_white',
    font=dict(size=11), legend=LEG, margin=MARGEM,
    xaxis=dict(type='category', automargin=True),
    yaxis=dict(title='Vítimas', automargin=True, range=[0, max(tot) * 1.12])
)
salvar_grafico_acessivel(fig14, '14_comparacao_vitimas.html', 'Comparação de Vítimas')
print("✓ Gráfico 14 salvo")

# ===== GRÁFICO 15: ACIDENTES POR FAIXA DE KM =====
rotulos_km = [f"{i}-{i + 50}" for i in range(0, 650, 50)]
df['Faixa_KM'] = pd.cut(df['Km'], bins=range(0, 700, 50), labels=rotulos_km)
ct15 = pd.crosstab(df['Faixa_KM'], df['Classe']).reindex(rotulos_km, fill_value=0)
fig15 = go.Figure()
for chave, rot in CLASSES:
    y = ct15[chave] if chave in ct15.columns else 0 * ct15.iloc[:, 0]
    fig15.add_trace(go.Bar(x=rotulos_km, y=y.values, name=rot,
                           marker_color=COR_CLASSE[chave]))
fig15.update_layout(
    title=titulo('Em quais trechos (km) se concentram os acidentes?',
                 f'Faixas de 50 km, soma {ROT} · {NOTA_PARCIAL}'),
    barmode='stack', hovermode='x unified', template='plotly_white',
    font=dict(size=11), legend=LEG, margin=MARGEM,
    xaxis=dict(title='Faixa de km', tickangle=-90, automargin=True, type='category'),
    yaxis=dict(title='Acidentes', automargin=True)
)
salvar_grafico_acessivel(fig15, '15_densidade_km.html', 'Densidade por Quilometragem')
print("✓ Gráfico 15 salvo")

# ===== GRÁFICO 16: DIA DA SEMANA x ANO (MAPA DE CALOR) =====
dias_pt = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
df['Dia_Semana'] = df['Data Abertura'].dt.dayofweek.map(dict(enumerate(dias_pt)))
z16 = pd.crosstab(df['Ano'], df['Dia_Semana']).reindex(index=ANOS, columns=dias_pt,
                                                       fill_value=0)
fig16 = go.Figure(go.Heatmap(
    z=z16.values, x=dias_pt, y=[str(a) for a in ANOS],
    colorscale=[[0, '#e6eef4'], [1, COR_TOTAL]], showscale=False, xgap=2, ygap=2,
    text=[[milhar(v) for v in lin] for lin in z16.values], texttemplate='%{text}',
    textfont=dict(size=11), hovertemplate='%{y} · %{x}: %{text} acidentes<extra></extra>'))
fig16.update_layout(
    title=titulo('Quais dias da semana têm mais acidentes?',
                 f'Acidentes por ano e dia (mais escuro = mais) · {NOTA_PARCIAL}'),
    template='plotly_white', font=dict(size=11), margin=dict(MARGEM, t=85),
    xaxis=dict(side='top', automargin=True, fixedrange=True),
    yaxis=dict(type='category', autorange='reversed', automargin=True)
)
salvar_grafico_acessivel(fig16, '16_acidentes_dia_semana.html', 'Acidentes por Dia da Semana')
print("✓ Gráfico 16 salvo")

# ===== GRÁFICO 17: % DE ACIDENTES FATAIS POR FAIXA DE KM =====
grp = df.dropna(subset=['Faixa_KM', 'Classe']).groupby('Faixa_KM', observed=False)
n17 = grp.size().reindex(rotulos_km, fill_value=0)
fat17 = grp['Classe'].apply(lambda s: (s == 'Acidente com Vítima Fatal').sum())
fat17 = fat17.reindex(rotulos_km, fill_value=0)
faixas = [r for r in rotulos_km if n17[r] >= 300]
pct = [100 * fat17[r] / n17[r] for r in faixas]
media = 100 * fat17.sum() / n17.sum()
fig17 = go.Figure(go.Bar(
    x=faixas, y=pct, marker_color=COR_FATAL, name='% fatais',
    text=[f"{p:.1f}".replace('.', ',') for p in pct], textposition='outside',
    cliponaxis=False, textfont=dict(size=10),
    customdata=np.column_stack([fat17[faixas], n17[faixas]]),
    hovertemplate='km %{x}: %{y:.1f}% (%{customdata[0]} de %{customdata[1]})'
                  '<extra></extra>'))
fig17.add_hline(y=media, line=dict(color='#6b7785', dash='dash', width=1.5),
                annotation_text=f"média {media:.1f}%".replace('.', ','),
                annotation_position='top left', annotation_font=dict(size=10))
fig17.update_layout(
    title=titulo('Em quais trechos o acidente é mais grave?',
                 f'% de acidentes fatais por faixa de 50 km (faixas com 300+ acidentes) · {ROT}'),
    template='plotly_white', font=dict(size=11), margin=MARGEM, showlegend=False,
    xaxis=dict(title='Faixa de km', tickangle=-90, automargin=True, type='category'),
    yaxis=dict(title='% fatais', automargin=True, range=[0, max(pct) * 1.2])
)
salvar_grafico_acessivel(fig17, '17_scatter_km_vitimas.html', 'Trechos mais graves por km')
print("✓ Gráfico 17 salvo")

# ===== GRÁFICO 18: TIPOS DE ACIDENTE: PESO E GRAVIDADE =====
top_tipos = list(df['Tipo Acidente'].value_counts().head(8).index)[::-1]
df_t = df[df['Tipo Acidente'].isin(top_tipos)]
ct18 = pd.crosstab(df_t['Tipo Acidente'], df_t['Classe']).reindex(top_tipos, fill_value=0)
fig18 = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.64, 0.36],
                      horizontal_spacing=0.03)
for chave, rot in CLASSES:
    y = ct18[chave] if chave in ct18.columns else 0 * ct18.iloc[:, 0]
    fig18.add_trace(go.Bar(y=top_tipos, x=y.values, name=rot, orientation='h',
                           marker_color=COR_CLASSE[chave]), row=1, col=1)
fatal = ct18['Acidente com Vítima Fatal'] if 'Acidente com Vítima Fatal' in ct18 else 0
pf = 100 * fatal / ct18.sum(axis=1)
fig18.add_trace(go.Bar(y=top_tipos, x=pf.values, orientation='h', showlegend=False,
                       marker_color=COR_FATAL, name='% fatais',
                       text=[f"{p:.1f}%".replace('.', ',') for p in pf],
                       textposition='outside', cliponaxis=False,
                       textfont=dict(size=10)), row=1, col=2)
fig18.update_xaxes(title_text='Acidentes', automargin=True, row=1, col=1)
fig18.update_xaxes(title_text='% fatais', range=[0, max(pf) * 1.45], automargin=True,
                   row=1, col=2)
fig18.update_yaxes(automargin=True, ticksuffix=' ')
fig18.update_layout(
    title=titulo('Quais tipos de acidente pesam mais e matam mais?',
                 f'8 tipos mais frequentes, {ROT} · {NOTA_PARCIAL}'),
    barmode='stack', template='plotly_white', font=dict(size=11),
    legend=LEG, margin=MARGEM, hovermode='y unified'
)
salvar_grafico_acessivel(
    fig18,
    '18_tipos_acidentes_gravidade.html',
    'Tipos de Acidentes por Gravidade')
print("✓ Gráfico 18 salvo")

print("\n✓ 5 gráficos de análise estatística gerados com sucesso!")
