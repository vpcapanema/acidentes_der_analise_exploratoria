import pandas as pd
import plotly.graph_objects as go
from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL)

df, ANOS, _ = carregar()
ROT = rotulo_anos(ANOS)
N = len(ANOS)
FONTE = dict(size=11)
LEG_TOPO = dict(orientation='h', yanchor='bottom', y=1.0, xanchor='left', x=0,
                font=dict(size=11), tracegroupgap=0)

print("Gerando gráficos avançados...")


def titulo(txt, sub):
    """Título curto à esquerda com subtítulo em <sup>."""
    return dict(text=f'<b>{txt}</b><br><sup>{sub}</sup>', x=0, xanchor='left',
                y=0.96, yanchor='top', font=dict(size=15))


def base(fig, txt, sub, altura=520, legenda=True, **extra):
    """Layout comum: título à esquerda, legenda única horizontal acima do gráfico."""
    fig.update_layout(title=titulo(txt, sub), template='plotly_white', font=FONTE,
                      height=altura, showlegend=legenda, legend=LEG_TOPO, **extra)
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)


# ===== GRÁFICO 8: SÉRIE TEMPORAL DE ACIDENTES MENSAIS =====
df['Mes'] = df['Data Abertura'].dt.month
meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

CLASSES = [('Acidente Sem Vítima', 'Sem vítima', COR_LEVE),
           ('Acidente Com Vítima', 'Com vítima', COR_GRAVE),
           ('Acidente Com Vítima Fatal', 'Fatal', COR_FATAL)]
VITIMAS = [('Leve', 'Leve', COR_LEVE), ('Grave', 'Grave', COR_GRAVE), ('Fatal', 'Fatal', COR_FATAL)]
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
        fig.add_trace(go.Scatter(x=idx, y=s.values, mode='lines', name=nome,
                                 line=dict(width=2.5, color=cor),
                                 hovertemplate='%{x|%m/%Y}: %{y:,.0f}<extra>' + nome + '</extra>'))
        fig.add_trace(go.Scatter(x=[idx[-1]], y=[s.values[-1]], mode='markers', showlegend=False,
                                 marker=dict(size=8, color='white', line=dict(width=2, color=cor)),
                                 hoverinfo='skip'))
    fig.update_xaxes(dtick='M6', tickformat='%m/%y', title_text=None)
    fig.update_yaxes(rangemode='tozero')
    return fig


fig8 = serie_mensal('classe')
base(fig8, 'Os acidentes por mês estão subindo ou caindo?',
     f'Acidentes por mês e classificação · círculo = {AVISO_PARCIAL}',
     yaxis_title='Acidentes por mês', hovermode='x unified')
salvar_grafico_acessivel(fig8, '08_serie_temporal_acidentes.html', 'Série Temporal de Acidentes')
print("✓ Gráfico 8 salvo")

# ===== GRÁFICO 9: SÉRIE TEMPORAL DE VÍTIMAS MENSAIS =====
fig9 = serie_mensal('vitima')
base(fig9, 'Quantas vítimas por mês, e quão graves?',
     f'Vítimas por mês e gravidade · círculo = {AVISO_PARCIAL} · registro de 2025 mudou',
     yaxis_title='Vítimas por mês', hovermode='x unified')
salvar_grafico_acessivel(fig9, '09_serie_temporal_vitimas.html', 'Série Temporal de Vítimas')
print("✓ Gráfico 9 salvo")

# ===== GRÁFICO 10: GRAVIDADE DOS ACIDENTES POR ANO (barras 100%) =====
# Substitui o boxplot do índice de severidade (contagens pequenas, pouco legível).
cont = (df.groupby(['Ano', 'Ocorrencia']).size().unstack(fill_value=0).reindex(ANOS))
fig10 = go.Figure()
for chave, nome, cor in CLASSES:
    pct = cont[chave] / cont.sum(axis=1) * 100
    fig10.add_trace(go.Bar(
        x=[str(a) for a in ANOS], y=pct.values, name=nome, marker_color=cor,
        text=[f'{p:.1f}%' for p in pct.values], textposition='inside',
        insidetextanchor='middle', textfont=dict(color='white', size=11),
        customdata=cont[chave].values,
        hovertemplate='%{x}: %{customdata:,.0f} acidentes (%{y:.1f}%)<extra>' + nome + '</extra>'))
base(fig10, 'A gravidade dos acidentes mudou de um ano para o outro?',
     f'% de acidentes por classificação · {AVISO_PARCIAL} · registro de 2025 mudou',
     barmode='stack', yaxis_title='% dos acidentes do ano', xaxis_title=None,
     yaxis=dict(range=[0, 100], ticksuffix='%'), bargap=0.25)
salvar_grafico_acessivel(fig10, '10_severidade_acidentes.html', 'Gravidade dos Acidentes por Ano')
print("✓ Gráfico 10 salvo")

# ===== GRÁFICO 11: DISTRIBUIÇÃO POR SENTIDO =====
# O padrão de registro mudou: Crescente/Decrescente -> pontos cardeais.
CRESC = ['Crescente', 'Decrescente']
CARD = ['Norte', 'Sul', 'Leste', 'Oeste']
# Crescente/Decrescente em verde-azulado; pontos cardeais em cinzas; nunca cores de gravidade/ano
TOM_SENT = {
    'Crescente': '#1f5f5b', 'Decrescente': '#7bb8b1',
    'Norte': '#3d4a55', 'Sul': '#6b7884', 'Leste': '#98a4ae', 'Oeste': '#c9d1d8',
    'Outros': '#eef1f4',
}
COR_TEXTO_CLARO = {'Decrescente', 'Leste', 'Oeste', 'Outros'}
ORDEM_SENT = CRESC + CARD + ['Outros']
sent = df.groupby(['Ano', df['Sentido'].where(df['Sentido'].isin(ORDEM_SENT), 'Outros')]
                  ).size().unstack(fill_value=0).reindex(index=ANOS, columns=ORDEM_SENT,
                                                         fill_value=0)
pct_sent = sent.div(sent.sum(axis=1), axis=0) * 100
fig11 = go.Figure()
for cat in ORDEM_SENT:
    if sent[cat].sum() == 0:
        continue
    fig11.add_trace(go.Bar(
        y=[str(a) for a in ANOS], x=pct_sent[cat].values, name=cat, orientation='h',
        marker=dict(color=TOM_SENT[cat], line=dict(width=0.5, color='white')),
        text=[f'{p:.0f}%' if p >= 6 else '' for p in pct_sent[cat].values],
        textposition='inside', insidetextanchor='middle',
        textfont=dict(color='#1b2530' if cat in COR_TEXTO_CLARO else 'white', size=11),
        customdata=sent[cat].values,
        hovertemplate='%{y}: %{customdata:,.0f} acidentes (%{x:.1f}%)<extra>' + cat + '</extra>'))
base(fig11, 'Em que sentido da via ocorrem os acidentes?',
     '% de acidentes por sentido · registro mudou de Cresc./Decresc. para pontos cardeais',
     barmode='stack', xaxis=dict(range=[0, 100], ticksuffix='%'), yaxis=dict(autorange='reversed'),
     xaxis_title=None, bargap=0.3)
fig11.update_layout(legend=dict(LEG_TOPO, entrywidth=0, traceorder='normal'))
salvar_grafico_acessivel(fig11, '11_acidentes_por_sentido.html', 'Acidentes por Sentido')
print("✓ Gráfico 11 salvo")

# ===== GRÁFICO 12: ONDE NA RODOVIA (KM) =====
# Um único gráfico por faixa de 100 km, em vez de histogramas repetidos por ano.
PASSO = 100
km = df['Km'].dropna()
topo = int(km.max() // PASSO) * PASSO
faixas = list(range(0, topo + PASSO, PASSO))
rot_faixas = [f'{a}-{a + PASSO}' for a in faixas]
cnt_km = pd.cut(km, bins=faixas + [faixas[-1] + PASSO], right=False, labels=rot_faixas
                ).value_counts().reindex(rot_faixas)
pct_km = cnt_km / cnt_km.sum() * 100
fig12 = go.Figure(go.Bar(
    x=rot_faixas, y=cnt_km.values, marker_color=COR_TOTAL,
    text=[f'{p:.0f}%' for p in pct_km.values], textposition='outside', cliponaxis=False,
    hovertemplate='km %{x}: %{y:,.0f} acidentes<extra></extra>'))
base(fig12, 'Em que trechos (km) das rodovias há mais acidentes?',
     f'Acidentes por faixa de 100 km e % do total · {ROT} · {AVISO_PARCIAL}',
     legenda=False, xaxis_title='Quilômetro da rodovia', yaxis_title='Acidentes', bargap=0.15)
fig12.update_xaxes(tickangle=-45)
fig12.update_yaxes(range=[0, cnt_km.max() * 1.15])
salvar_grafico_acessivel(fig12, '12_distribuicao_km.html', 'Distribuição por Quilometragem')
print("✓ Gráfico 12 salvo")

# ===== GRÁFICO 13: HEATMAP - ACIDENTES POR RODOVIA E MÊS =====
df['Mes_Nome'] = df['Mes'].map(dict(zip(range(1, 13), meses_nomes)))
TOP = 10
top_rodovias = list(df['Rodovia'].value_counts().head(TOP).index)


def formatar_rodovia(r):
    try:
        return f"SP-{int(r):03d}"
    except (ValueError, TypeError):
        return f"SP-{r}"


h = (df[df['Rodovia'].isin(top_rodovias)].groupby(['Rodovia', 'Mes_Nome']).size()
     .unstack(fill_value=0).reindex(index=top_rodovias, columns=meses_nomes, fill_value=0))
fig13 = go.Figure(go.Heatmap(
    z=h.values, x=meses_nomes, y=[formatar_rodovia(r) for r in top_rodovias],
    colorscale=[[0, '#ffffff'], [1, COR_TOTAL]], showscale=False,
    text=h.values, texttemplate='%{text}', textfont=dict(size=9), xgap=1, ygap=1,
    hovertemplate='%{y} em %{x}: %{z:,.0f} acidentes<extra></extra>'))
base(fig13, f'Quais as {TOP} rodovias mais críticas e em que meses?',
     f'Acidentes por rodovia e mês, soma de {ROT} · {AVISO_PARCIAL}',
     legenda=False, yaxis=dict(autorange='reversed'))
salvar_grafico_acessivel(fig13, '13_heatmap_rodovia_mes.html', 'Heatmap Rodovia x Mês')
print("✓ Gráfico 13 salvo")

print("\n✓ 6 gráficos avançados gerados com sucesso!")
