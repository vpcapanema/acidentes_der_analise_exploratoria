import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL)

df, ANOS, _ = carregar()
ROT = rotulo_anos(ANOS)
N = len(ANOS)
LEGENDA = dict(orientation='h', yanchor='top', y=-0.18, xanchor='center', x=0.5, itemwidth=80)

print("Gerando gráficos avançados...")

# ===== GRÁFICO 8: SÉRIE TEMPORAL DE ACIDENTES MENSAIS =====
df['Mes'] = df['Data Abertura'].dt.month
meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

CLASSES = [('Acidente Sem Vítima', 'Sem vítima', COR_LEVE),
           ('Acidente Com Vítima', 'Com vítima', COR_GRAVE),
           ('Acidente Com Vítima Fatal', 'Com vítima fatal', COR_FATAL)]
VITIMAS = [('Leve', 'Leves', COR_LEVE), ('Grave', 'Graves',
                                         COR_GRAVE), ('Fatal', 'Fatais', COR_FATAL)]
df['Periodo'] = df['Data Abertura'].dt.to_period('M').dt.to_timestamp()
ULT = df['Data Abertura'].max()
AVISO_PARCIAL = f"{ULT.strftime('%m/%Y')} parcial (até {ULT.strftime('%d/%m')})"


def serie_mensal(modo):
    """Linha do tempo contínua mês a mês, uma linha por classificação/gravidade."""
    fig = go.Figure()
    idx = pd.date_range(df['Periodo'].min(), df['Periodo'].max(), freq='MS')
    itens = CLASSES if modo == 'classe' else VITIMAS
    for chave, nome, cor in itens:
        if modo == 'classe':
            s = df[df['Ocorrencia'] == chave].groupby('Periodo').size()
        else:
            s = df.groupby('Periodo')[chave].sum()
        s = s.reindex(idx, fill_value=0)
        fig.add_trace(go.Scatter(x=idx, y=s.values, mode='lines+markers', name=nome,
                                 marker=dict(size=6, color=cor), line=dict(width=2.5, color=cor),
                                 hovertemplate='%{x|%m/%Y}: %{y:,.0f}<extra>' + nome + '</extra>'))
    fig.add_annotation(x=idx[-1], y=1, yref='paper', text=f'⚠️ {AVISO_PARCIAL}', showarrow=False,
                       xanchor='right', yanchor='bottom', font=dict(size=10, color='#555'))
    fig.update_xaxes(dtick='M3', tickformat='%m/%Y', tickangle=-45)
    return fig


fig8 = serie_mensal('classe')
fig8.update_layout(
    title=f'<b>Série Temporal: Acidentes por Mês e Classificação ({ROT})</b>',
    xaxis_title='Mês', yaxis_title='Quantidade de Acidentes', hovermode='x unified',
    template='plotly_white', font=dict(size=11), height=650,
    legend=LEGENDA, margin=dict(b=130, t=90)
)
salvar_grafico_acessivel(fig8, '08_serie_temporal_acidentes.html', 'Série Temporal de Acidentes')
print("✓ Gráfico 8 salvo")

# ===== GRÁFICO 9: SÉRIE TEMPORAL DE VÍTIMAS MENSAIS =====
fig9 = serie_mensal('vitima')
fig9.update_layout(
    title=f'<b>Série Temporal: Vítimas por Mês e Gravidade ({ROT})</b>',
    xaxis_title='Mês', yaxis_title='Vítimas', hovermode='x unified',
    template='plotly_white', font=dict(size=11), height=650,
    legend=LEGENDA, margin=dict(b=130, t=90)
)
salvar_grafico_acessivel(fig9, '09_serie_temporal_vitimas.html', 'Série Temporal de Vítimas')
print("✓ Gráfico 9 salvo")

# ===== GRÁFICO 10: TAXA DE SEVERIDADE (GRAVES E FATAIS) =====
df['Severidade'] = ((df['Grave'] + df['Fatal'] * 2) /
                    (df['Leve'] + df['Grave'] + df['Fatal'] + 1)) * 100

fig10 = go.Figure()
for ano in ANOS:
    fig10.add_trace(go.Box(y=df.loc[df['Ano'] == ano, 'Severidade'], name=str(ano),
                           marker_color=COR_TOTAL, line=dict(color=COR_TOTAL), boxmean='sd',
                           showlegend=False))
fig10.update_layout(
    title=f'<b>Distribuição do Índice de Severidade dos Acidentes ({ROT})</b>',
    yaxis_title='Índice de Severidade (%)', hovermode='y unified',
    template='plotly_white', font=dict(size=11), height=550,
    xaxis_title='Ano', margin=dict(b=60)
)
salvar_grafico_acessivel(fig10, '10_severidade_acidentes.html', 'Severidade dos Acidentes')
print("✓ Gráfico 10 salvo")

# ===== GRÁFICO 11: DISTRIBUIÇÃO POR SENTIDO =====
# O padrão de registro mudou ao longo do tempo: Crescente/Decrescente -> pontos cardeais.
# Agrupamos por padrão de registro (predominante em cada ano), não por ano fixo.
CRESC = {'Crescente', 'Decrescente'}
CARD = {'Norte', 'Sul', 'Leste', 'Oeste'}
# Crescente/Decrescente em verde-azulado; pontos cardeais em cinzas; nunca cores de gravidade/ano
TOM_SENT = {
    'Crescente': '#1f5f5b', 'Decrescente': '#7bb8b1',
    'Norte': '#3d4a55', 'Sul': '#6b7884', 'Leste': '#98a4ae', 'Oeste': '#c9d1d8',
    'Outros': '#eef1f4',
}


def padrao_ano(s):
    n_cresc = s.reindex(list(CRESC)).fillna(0).sum()
    n_card = s.reindex(list(CARD)).fillna(0).sum()
    return 'Crescente/Decrescente' if n_cresc >= n_card else 'Coordenadas Cardeais'


sent_ano, padrao = {}, {}
for ano in ANOS:
    raw = df.loc[df['Ano'] == ano, 'Sentido'].value_counts()
    padrao[ano] = padrao_ano(raw)
    principais = CRESC if padrao[ano] == 'Crescente/Decrescente' else CARD
    ser = raw[raw.index.isin(principais)].sort_values(ascending=False)
    outros = raw[~raw.index.isin(principais)].sum()
    if outros > 0:
        ser['Outros'] = outros
    sent_ano[ano] = ser

grupos = {}
for ano in ANOS:
    grupos.setdefault(padrao[ano], []).append(ano)
nota = '; '.join(f"{p}: {', '.join(str(a) for a in anos)}" for p, anos in grupos.items())

fig11 = make_subplots(
    rows=1, cols=N,
    subplot_titles=tuple(f'{ano}<br><sup>{padrao[ano]}</sup>' for ano in ANOS),
    specs=[[{'type': 'pie'}] * N]
)
for k, ano in enumerate(ANOS, start=1):
    s = sent_ano[ano]
    fig11.add_trace(
        go.Pie(labels=s.index, values=s.values, name=str(ano),
               marker=dict(colors=[TOM_SENT.get(lab, '#c3ccd4') for lab in s.index])),
        row=1, col=k
    )
fig11.update_layout(
    title_text=(f'<b>Acidentes por Sentido da Via ({ROT})</b><br><sup>⚠️ O padrão de registro '
                'do sentido mudou: de Crescente/Decrescente para coordenadas cardeais '
                '(Norte/Sul/Leste/Oeste).</sup>'),
    height=550,
    font=dict(size=11)
)
salvar_grafico_acessivel(fig11, '11_acidentes_por_sentido.html', 'Acidentes por Sentido')
print("✓ Gráfico 11 salvo")

# ===== GRÁFICO 12: DISTRIBUIÇÃO DE KM =====
fig12 = make_subplots(rows=1, cols=N, subplot_titles=tuple(str(a) for a in ANOS),
                      shared_yaxes=True, shared_xaxes=True)
for k, ano in enumerate(ANOS, start=1):
    fig12.add_trace(go.Histogram(
        x=df.loc[df['Ano'] == ano, 'Km'].dropna(), nbinsx=50, name=str(ano),
        marker_color=COR_TOTAL, showlegend=False,
        xbins=dict(start=0, end=float(df['Km'].max()), size=float(df['Km'].max()) / 50)
    ), row=1, col=k)
    fig12.update_xaxes(title_text='Quilometragem (km)', row=1, col=k)
fig12.update_yaxes(title_text='Quantidade', row=1, col=1)
fig12.update_layout(
    title=f'<b>Distribuição de Acidentes por Kilometragem ({ROT})</b>',
    template='plotly_white', font=dict(size=11), height=550, bargap=0.05
)
salvar_grafico_acessivel(fig12, '12_distribuicao_km.html', 'Distribuição por Quilometragem')
print("✓ Gráfico 12 salvo")

# ===== GRÁFICO 13: HEATMAP - ACIDENTES POR RODOVIA E MÊS =====
df['Mes_Nome'] = df['Mes'].map(dict(zip(range(1, 13), meses_nomes)))

# Top 15 rodovias (ordem fixa em todos os anos)
top_rodovias = list(df['Rodovia'].value_counts().head(15).index)
df_heatmap = df[df['Rodovia'].isin(top_rodovias)]


def formatar_rodovia(r):
    try:
        return f"SP-{int(r):03d}"
    except (ValueError, TypeError):
        return f"SP-{r}"


rotulos_rod = [formatar_rodovia(r) for r in top_rodovias]
espaco = 0.08
largura = (1 - espaco * (N - 1)) / N

fig13 = make_subplots(
    rows=1, cols=N, subplot_titles=tuple(str(a) for a in ANOS),
    specs=[[{'type': 'heatmap'}] * N], horizontal_spacing=espaco
)
for k, ano in enumerate(ANOS, start=1):
    h = (df_heatmap[df_heatmap['Ano'] == ano].groupby(['Rodovia', 'Mes_Nome']).size()
         .unstack(fill_value=0).reindex(index=top_rodovias, columns=meses_nomes, fill_value=0))
    x_fim = (k - 1) * (largura + espaco) + largura
    fig13.add_trace(
        go.Heatmap(z=h.values, x=meses_nomes, y=rotulos_rod,
                   colorscale=[[0, '#ffffff'], [1, COR_TOTAL]], name=str(ano),
                   colorbar=dict(x=min(x_fim + 0.005, 1.0), len=0.8, thickness=10)),
        row=1, col=k
    )
    fig13.update_xaxes(title_text='Mês', row=1, col=k, tickfont=dict(size=7), tickangle=-45)
    fig13.update_yaxes(tickfont=dict(size=7), row=1, col=k, **
                       ({'title_text': 'Rodovia'} if k == 1 else {}))
fig13.update_layout(
    title_text=f'<b>Heatmap: Acidentes por Rodovia e Mês (Top 15 Rodovias, {ROT})</b>',
    height=550, font=dict(size=8), margin=dict(l=80, r=30, t=60, b=80)
)
salvar_grafico_acessivel(fig13, '13_heatmap_rodovia_mes.html', 'Heatmap Rodovia x Mês')
print("✓ Gráfico 13 salvo")

print("\n✓ 6 gráficos avançados gerados com sucesso!")
