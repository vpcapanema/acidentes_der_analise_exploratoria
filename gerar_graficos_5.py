import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from comum_graficos import (carregar, rotulo_anos, salvar_grafico_acessivel,
                            COR_TOTAL, COR_LEVE, COR_GRAVE, COR_FATAL)

# Dados e anos vêm do BI (comum_graficos): nenhum ano fixo neste script
df, ANOS, _ = carregar()  # a cor não distingue ano: ver CLASSES/GRAVID
ROT = rotulo_anos(ANOS)
NA = len(ANOS)
# Data do sinistro: 'Nova data' existe em todos os anos ('Data Abertura' falta a partir de 2025)
df['Mes'] = df['Nova data'].dt.month

print("Gerando análises de tendências regionais...")


# Classificação (Ocorrencia) -> cor de gravidade (o CSV vem com 'Com'/'Sem' capitalizado)
CLASSES = [('Acidente Sem Vítima', 'Sem vítima', COR_LEVE),
           ('Acidente Com Vítima', 'Com vítima', COR_GRAVE),
           ('Acidente Com Vítima Fatal', 'Fatal', COR_FATAL)]
GRAVID = [('Leve', 'Leves', COR_LEVE), ('Grave', 'Graves',
                                        COR_GRAVE), ('Fatal', 'Fatais', COR_FATAL)]
df['Periodo'] = df['Nova data'].dt.to_period('M')
ultimo_ano = ANOS[-1]
mes_parcial = int(df[df['Ano'] == ultimo_ano]['Mes'].max())
NOMES_MES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']


def rampa(cor):
    """Escala sequencial de um matiz só (branco -> cor do dado)."""
    return [[0, '#ffffff'], [1, cor]]


ULTIMA_DATA = df[df['Ano'] == ultimo_ano]['Nova data'].max()
NOTA_PARCIAL = (f'{NOMES_MES[mes_parcial - 1]}/{ultimo_ano} parcial '
                f'(até {ULTIMA_DATA:%d/%m})')
FONTE = dict(size=11)


def titulo(texto, sub):
    """Título curto à esquerda com subtítulo em <sup>."""
    return dict(text=f'<b>{texto}</b><br><sup>{sub}</sup>', x=0, xanchor='left',
                y=1, yanchor='top', yref='container', pad=dict(t=12),
                font=dict(size=14))


def legenda():
    """Legenda única, horizontal, acima do gráfico."""
    return dict(orientation='h', yanchor='bottom', y=1.0, xanchor='left', x=0,
                font=dict(size=11), tracegroupgap=0)


# Regional: 'Sem Informação' e 'Sem.informação' viram um só grupo
df['Reg'] = df['Regional'].where(df['Regional'].str.startswith('CR.'), 'S/ info')
REGIONAIS = sorted(df['Reg'].unique(), key=lambda r: (r == 'S/ info', r))

# ===== GRÁFICO 24: ONDE SE CONCENTRAM ACIDENTES E ÓBITOS? =====
# Duas matrizes regional x ano (valores anotados): acidentes (azul-marinho) e óbitos (vermelho)
fig24 = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.03)
for c, (col, cor) in enumerate([('Evento', COR_TOTAL), ('Fatal', COR_FATAL)]):
    agg = df.groupby(['Reg', 'Ano']).agg(v=(col, 'count' if col == 'Evento' else 'sum'))
    z = agg['v'].unstack().reindex(index=REGIONAIS, columns=ANOS).fillna(0).astype(int)
    fig24.add_trace(
        go.Heatmap(z=z.values, x=[str(a) for a in ANOS], y=REGIONAIS, colorscale=rampa(cor),
                   showscale=False, text=z.values, texttemplate='%{text}',
                   textfont=dict(size=10), xgap=2, ygap=2,
                   hovertemplate='%{y} em %{x}: %{z}<extra></extra>'), row=1, col=c + 1)
fig24.update_xaxes(type='category', side='top')
fig24.update_xaxes(title_text='<b>Acidentes</b>', row=1, col=1)
fig24.update_xaxes(title_text='<b>Óbitos</b>', row=1, col=2)
fig24.update_yaxes(autorange='reversed', automargin=True, tickfont=dict(size=10),
                   type='category')
fig24.update_layout(
    title=titulo('Onde se concentram acidentes e óbitos?',
                 f'Por regional e ano; {NOTA_PARCIAL}'),
    template='plotly_white', font=FONTE, showlegend=False)
salvar_grafico_acessivel(fig24, '24_heatmap_regional.html', 'Heatmap Regional')
print("✓ Gráfico 24 salvo")

# ===== GRÁFICO 25: QUAIS REGIONAIS TÊM ACIDENTES MAIS GRAVES? =====
# Barras 100% empilhadas: classificação do acidente por regional, ordenadas pela parcela fatal
comp = pd.crosstab(df['Reg'], df['Ocorrencia'])
comp = comp[[c for c, _, _ in CLASSES]]
pct = comp.div(comp.sum(axis=1), axis=0) * 100
ordem = pct[CLASSES[2][0]].sort_values().index   # menor fatal embaixo, maior no topo
fig25 = go.Figure()
for chave, rot, cor in CLASSES:
    fig25.add_trace(go.Bar(
        y=list(ordem), x=pct.loc[ordem, chave], orientation='h', name=rot, marker_color=cor,
        customdata=comp.loc[ordem, chave],
        hovertemplate='%{y}: %{x:.1f}% (%{customdata} acidentes)<extra>' + rot + '</extra>'))
fig25.update_layout(
    title=titulo('Quais regionais têm acidentes mais graves?',
                 f'Classificação dos acidentes (%), {ROT}; ordenado pela parcela fatal'),
    barmode='stack', template='plotly_white', font=FONTE, legend=legenda(),
    xaxis=dict(range=[0, 100], ticksuffix='%'),
    yaxis=dict(type='category', automargin=True, tickfont=dict(size=10)))
salvar_grafico_acessivel(fig25, '25_boxplot_vitimas_regional.html', 'Gravidade por Regional')
print("✓ Gráfico 25 salvo")

# ===== GRÁFICO 26: OS ACIDENTES ESTÃO SUBINDO OU CAINDO? =====
# Variação % mensal do total de acidentes contra o mesmo mês do ano anterior (série única)
mensal = df.groupby('Periodo').size()
mensal = mensal.reindex(pd.period_range(mensal.index.min(), mensal.index.max(), freq='M'),
                        fill_value=0)
parcial = pd.Period(year=ultimo_ano, month=mes_parcial, freq='M')
var = ((mensal / mensal.shift(12) - 1) * 100).dropna()
var = var[var.index != parcial]
fig26 = go.Figure(go.Bar(
    x=[p.to_timestamp() for p in var.index], y=var.values, marker_color=COR_TOTAL,
    hovertemplate='%{x|%m/%Y}: %{y:+.1f}%<extra></extra>', name='Variação'))
fig26.add_hline(y=0, line_color='gray', line_width=1)
fig26.update_layout(
    title=titulo('Os acidentes estão subindo ou caindo?',
                 f'Variação % do mês vs. mesmo mês do ano anterior; '
                 f'{NOTA_PARCIAL.split(" (")[0]} fora'),
    template='plotly_white', font=FONTE, showlegend=False, bargap=0.25,
    xaxis=dict(tickformat='%m/%y', dtick='M3', tickangle=-45, automargin=True),
    yaxis=dict(ticksuffix='%', automargin=True, zeroline=False))
salvar_grafico_acessivel(fig26, '26_tendencia_variacao_mensal.html', 'Tendência Variação Mensal')
print("✓ Gráfico 26 salvo")

# ===== GRÁFICO 27: EM QUE MESES ACONTECEM MAIS ACIDENTES? =====
# Mapa de calor ano x mês com valores anotados (sazonalidade)
cont = df.groupby(['Ano', 'Mes']).size().unstack().reindex(index=ANOS, columns=range(1, 13))
texto = cont.fillna(0).astype(int).astype(str).values
for k, a in enumerate(ANOS):
    if a == ultimo_ano:
        texto[k, mes_parcial - 1] += '*'
        texto[k, mes_parcial:] = ''
fig27 = go.Figure(go.Heatmap(
    z=cont.values, x=NOMES_MES, y=[str(a) for a in ANOS], colorscale=rampa(COR_TOTAL),
    showscale=False, text=texto, texttemplate='%{text}', textfont=dict(size=10),
    xgap=2, ygap=2, hovertemplate='%{y} %{x}: %{z} acidentes<extra></extra>'))
fig27.update_layout(
    title=titulo('Em que meses acontecem mais acidentes?',
                 f'Acidentes por mês e ano; * {NOTA_PARCIAL}'),
    template='plotly_white', font=FONTE, showlegend=False,
    xaxis=dict(side='top', automargin=True, tickfont=dict(size=10)),
    yaxis=dict(type='category', autorange='reversed', automargin=True))
salvar_grafico_acessivel(fig27, '27_analise_percentis.html', 'Acidentes por Mês')
print("✓ Gráfico 27 salvo")

# ===== GRÁFICO 28: QUE TIPO DE ACIDENTE PREDOMINA EM CADA RODOVIA? =====
# Tipos (rótulos longos) nas linhas, rodovias nas colunas; contagem total de sinistros
N_TOP = 8
top_rodovias = df['Rodovia'].value_counts().head(N_TOP).index
top_tipos = df['Tipo Acidente'].value_counts().head(N_TOP).index
df_freq = df[df['Rodovia'].isin(top_rodovias) & df['Tipo Acidente'].isin(top_tipos)]
matriz = pd.crosstab(df_freq['Tipo Acidente'], df_freq['Rodovia'])
matriz = matriz.reindex(index=top_tipos, columns=top_rodovias)


def formatar_rodovia(r):
    """Prefixo SP- e 3 dígitos (ex: 8 => SP-008)."""
    try:
        return f"SP-{int(r):03d}"
    except (TypeError, ValueError):
        return f"SP-{r}"


fig28 = go.Figure(go.Heatmap(
    z=matriz.values, x=[formatar_rodovia(r) for r in matriz.columns], y=list(matriz.index),
    colorscale=rampa(COR_TOTAL), showscale=False, text=matriz.values, texttemplate='%{text}',
    textfont=dict(size=10), xgap=2, ygap=2,
    hovertemplate='%{y} em %{x}: %{z} acidentes<extra></extra>'))
fig28.update_layout(
    title=titulo('Que tipo de acidente predomina em cada rodovia?',
                 f'{N_TOP} rodovias e {N_TOP} tipos mais frequentes, {ROT}'),
    template='plotly_white', font=FONTE, showlegend=False,
    xaxis=dict(type='category', side='top', automargin=True, tickfont=dict(size=10)),
    yaxis=dict(type='category', autorange='reversed', automargin=True, tickfont=dict(size=10)))
salvar_grafico_acessivel(fig28, '28_matriz_rodovia_tipo.html', 'Matriz Rodovia x Tipo')
print("✓ Gráfico 28 salvo")

# ===== GRÁFICO 29: RESUMO POR ANO: ACIDENTES E VÍTIMAS =====
# Duas barras empilhadas lado a lado (ano no eixo x); legenda única (mesma cor = mesma gravidade)
fig29 = make_subplots(rows=1, cols=2, horizontal_spacing=0.14)
xs = [str(a) for a in ANOS]
nomes = ['Sem vítima / Leve', 'Com vítima / Grave', 'Fatal']
for k, ((chave, rot, cor), (col, rot_v, _)) in enumerate(zip(CLASSES, GRAVID)):
    y = [int((df[df['Ano'] == a]['Ocorrencia'] == chave).sum()) for a in ANOS]
    fig29.add_trace(go.Bar(name=nomes[k], x=xs, y=y, marker_color=cor, text=y,
                           textposition='inside', textfont=dict(size=10),
                           hovertemplate='%{x}: %{y} acidentes<extra>' + rot + '</extra>'),
                    row=1, col=1)
    yv = [int(df[df['Ano'] == a][col].sum()) for a in ANOS]
    fig29.add_trace(go.Bar(name=nomes[k], x=xs, y=yv, marker_color=cor, showlegend=False,
                           text=yv, textposition='inside', textfont=dict(size=10),
                           hovertemplate='%{x}: %{y} vítimas<extra>' + rot_v + '</extra>'),
                    row=1, col=2)
fig29.update_layout(
    title=titulo('Resumo por ano: acidentes e vítimas',
                 f'Cor = gravidade; {NOTA_PARCIAL}; registro de vítimas mudou em 2025'),
    barmode='stack', template='plotly_white', font=FONTE, legend=legenda())
fig29.update_xaxes(type='category', automargin=True)
fig29.update_yaxes(automargin=True)
fig29.update_yaxes(title_text='Acidentes', row=1, col=1)
fig29.update_yaxes(title_text='Vítimas', row=1, col=2)
salvar_grafico_acessivel(fig29, '29_resumo_estatistico.html', 'Resumo por Ano')
print("✓ Gráfico 29 salvo")

print("\n✓ 6 gráficos de tendências regionais gerados com sucesso!")
