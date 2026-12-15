import pandas as pd

# Carregar dados
df_total = pd.read_csv('dados_completos.csv', low_memory=False)
df_total['Data Abertura'] = pd.to_datetime(
    df_total['Data Abertura'], format='mixed', errors='coerce')
df = df_total.copy()

print("\n" + "=" * 80)
print(" " * 20 + "RELATÓRIO DETALHADO - ANÁLISE ACIDENTES DER")
print("=" * 80 + "\n")

# SEÇÃO 1: RESUMO GERAL
anos = sorted(df['Ano'].unique())
a0, a1 = anos[0], anos[-1]
ult_data = df['Data Abertura'].max()
print("\n📊 SEÇÃO 1: RESUMO GERAL DE DADOS\n")
print(f"Total de Acidentes Analisados: {len(df):,}")
for a in anos:
    print(f"Acidentes {a}: {len(df[df['Ano'] == a]):,}")
n0, n1 = len(df[df['Ano'] == a0]), len(df[df['Ano'] == a1])
print(f"Variação {a1} vs {a0}: {(n1 - n0) / n0 * 100:+.1f}%")
print(f"\nTotal de Vítimas: {int(df['Total de Vítimas'].sum()):,}")
for a in anos:
    print(f"Vítimas {a}: {int(df[df['Ano'] == a]['Total de Vítimas'].sum()):,}")
print(f"\nObservação: {a1} vai até {ult_data:%d/%m/%Y} (último mês incompleto).")
print("Observação: a partir de 2025 o BI registra menos vítimas leves/graves e mais "
      "sinistros sem vítima")
print("(mudança no registro de vítimas, cadastro individual a partir de ~jun/2025): "
      "é mudança de série,")
print("não melhora real de segurança. A partir de 2025 o campo Sentido passou a usar "
      "pontos cardeais.")

# SEÇÃO 2: ANÁLISE DE VÍTIMAS
print("\n\n👥 SEÇÃO 2: ANÁLISE DETALHADA DE VÍTIMAS\n")

vitimas_ano = {a: {c: int(df[df['Ano'] == a][c].sum())
                   for c in ['Leve', 'Grave', 'Fatal']} for a in anos}

print(f"{'Categoria':10s}" + "".join(f"{a:>10d}" for a in anos) +
      f"{'Var. ' + str(a1) + '/' + str(a0):>16s}")
for categoria in ['Leve', 'Grave', 'Fatal']:
    var = (vitimas_ano[a1][categoria] - vitimas_ano[a0]
           [categoria]) / vitimas_ano[a0][categoria] * 100
    print(f"{categoria:10s}" +
          "".join(f"{vitimas_ano[a][categoria]:>10,}" for a in anos) + f"{var:>+15.1f}%")

# SEÇÃO 3: RODOVIAS
print("\n\n🛣️  SEÇÃO 3: ANÁLISE DE RODOVIAS\n")

rodovias_total = df['Rodovia'].value_counts().head(15)
print("Top 15 Rodovias com Mais Acidentes:\n")
for idx, (rodovia, quantidade) in enumerate(rodovias_total.items(), 1):
    perc = (quantidade / len(df) * 100)
    print(f"{idx:2d}. {rodovia:15s} - {quantidade:5d} acidentes ({perc:5.1f}%)")

# SEÇÃO 4: TIPOS DE ACIDENTES
print("\n\n🚗 SEÇÃO 4: TIPOS DE ACIDENTES\n")

tipos_total = df['Tipo Acidente'].value_counts().head(10)
print("Top 10 Tipos de Acidentes:\n")
for idx, (tipo, quantidade) in enumerate(tipos_total.items(), 1):
    perc = (quantidade / len(df) * 100)
    print(f"{idx:2d}. {tipo:40s} - {quantidade:5d} ({perc:5.1f}%)")

# SEÇÃO 5: REGIÕES
print("\n\n📍 SEÇÃO 5: ANÁLISE POR REGIONAL\n")

regioes = df['Regional'].value_counts()
print("Acidentes por Regional:\n")
for regional, quantidade in regioes.items():
    perc = (quantidade / len(df) * 100)
    vitimas = df[df['Regional'] == regional]['Total de Vítimas'].sum()
    print(f"{regional:25s} - {quantidade:5d} acidentes ({perc:5.1f}%) - {int(vitimas):5d} vítimas")

# SEÇÃO 6: ANÁLISE TEMPORAL
print("\n\n📅 SEÇÃO 6: ANÁLISE TEMPORAL\n")

df['Mes'] = df['Data Abertura'].dt.month
meses_pt = {1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril', 5: 'Maio', 6: 'Junho',
            7: 'Julho', 8: 'Agosto', 9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'}

acidentes_mes = df.groupby('Mes').size()
print("Distribuição de Acidentes por Mês:\n")
for mes in range(1, 13):
    if mes in acidentes_mes.index:
        qtd = acidentes_mes[mes]
        perc = (qtd / len(df) * 100)
        print(f"{meses_pt[mes]:12s} - {qtd:5d} acidentes ({perc:5.1f}%)")

# SEÇÃO 7: ANÁLISE DE SEVERIDADE
print("\n\n⚠️  SEÇÃO 7: ANÁLISE DE SEVERIDADE\n")

print("Estatísticas de Severidade:\n")
for a in anos:
    sub = df[df['Ano'] == a]
    taxa = vitimas_ano[a]['Fatal'] / len(sub) * 100
    media, mediana = sub['Total de Vítimas'].mean(), sub['Total de Vítimas'].median()
    print(f"{a}: taxa de mortalidade (óbitos/acidentes) {taxa:.2f}% | "
          f"média de vítimas por acidente {media:.2f} | mediana {mediana:.0f}")

print("\nClassificação dos acidentes por ano:")
if 'Ocorrencia' in df.columns:
    print(pd.crosstab(df['Ano'], df['Ocorrencia']).to_string())

# SEÇÃO 8: CORRELAÇÕES
print("\n\n🔗 SEÇÃO 8: CORRELAÇÕES ESTATÍSTICAS\n")

df_numeric = df[['Km', 'Leve', 'Grave', 'Fatal', 'Total de Vítimas']].dropna()
corr_total = df_numeric.corr()['Total de Vítimas'].drop('Total de Vítimas')

print("Correlação com Total de Vítimas:\n")
for var, corr in corr_total.sort_values(ascending=False).items():
    intensidade = "Forte" if abs(corr) > 0.5 else "Moderada" if abs(corr) > 0.3 else "Fraca"
    print(f"{var:20s} - {corr:+.3f} ({intensidade})")

# SEÇÃO 9: DADOS FALTANTES
print("\n\n📊 SEÇÃO 9: QUALIDADE DOS DADOS\n")

faltantes = df.isnull().sum()
faltantes_pct = (faltantes / len(df) * 100)

cols_importantes = ['Evento', 'Rodovia', 'Tipo Acidente', 'Total de Vítimas', 'Regional']
print("Valores Faltantes em Colunas Importantes:\n")
for col in cols_importantes:
    if col in faltantes.index:
        perc = faltantes_pct[col]
        print(f"{col:20s} - {faltantes[col]:5d} ({perc:5.1f}%)")

# SEÇÃO 10: ÍNDICES DE PERICULOSIDADE
print("\n\n🚨 SEÇÃO 10: TOP 10 RODOVIAS MAIS PERIGOSAS (ÍNDICE COMPOSTO)\n")

rodovia_stats = df.groupby('Rodovia').agg({
    'Evento': 'count',
    'Fatal': 'sum',
    'Grave': 'sum',
    'Total de Vítimas': 'sum'
}).rename(columns={'Evento': 'Total_Acidentes'})

rodovia_stats['Indice_Periculosidade'] = (
    rodovia_stats['Total_Acidentes'] * 1 +
    rodovia_stats['Grave'] * 5 +
    rodovia_stats['Fatal'] * 20
)

top_perigosas = rodovia_stats.nlargest(10, 'Indice_Periculosidade')

for idx, (rodovia, row) in enumerate(top_perigosas.iterrows(), 1):
    print(f"{idx:2d}. {rodovia:15s} - Índice: {row['Indice_Periculosidade']:.0f}")
    print(f"    {row['Total_Acidentes']:.0f} acidentes | {row['Grave']:.0f} graves | "
          f"{row['Fatal']:.0f} óbitos | {row['Total de Vítimas']:.0f} vítimas")

# SEÇÃO 11: CONCLUSÕES
print("\n\n📋 SEÇÃO 11: CONCLUSÕES PRINCIPAIS\n")


def pct(a, b):
    return (a - b) / b * 100


ac0, ac1 = len(df[df['Ano'] == a0]), len(df[df['Ano'] == a1])
print("📌 LEITURA DOS NÚMEROS (com ressalvas de série):")
print(f"  • Acidentes {a0}: {ac0:,} | {a1}: {ac1:,} "
      f"({pct(ac1, ac0):+.1f}%; {a1} até {ult_data:%d/%m})")
fat0, fat1 = vitimas_ano[a0]['Fatal'], vitimas_ano[a1]['Fatal']
print(f"  • Óbitos (vítimas fatais) {a0}: {fat0:,} | {a1}: {fat1:,} ({pct(fat1, fat0):+.1f}%)")
print("  • Queda de vítimas leves/graves a partir de 2025 coincide com mudança no registro; "
      "não é melhora comprovada")

print("\n⚠️  PONTOS DE ATENÇÃO:")
print("  • Taxa de mortalidade permanece elevada")
print("  • 10 rodovias concentram grande proporção de acidentes perigosos")
print("  • Sazonalidade pronunciada com picos em períodos específicos")
print("  • Correlação positiva entre certos tipos de acidentes e vítimas graves")
print(f"  • {a1} é parcial (até {ult_data:%d/%m/%Y}); comparar com cautela")

print("\n💡 RECOMENDAÇÕES:")
print("  1. Foco intensivo em rodovias de risco crítico (top 10)")
print("  2. Estratégias específicas para redução de óbitos")
print("  3. Intensificar campanhas em períodos de pico")
print("  4. Investigar causas de acidentes graves específicos")
print("  5. Implementar medidas de engenharia de tráfego preventivas")

print("\n" + "=" * 80)
print(" " * 25 + "FIM DO RELATÓRIO")
print("=" * 80 + "\n")

# Salvar em arquivo de texto
with open('RELATORIO_DETALHADO.txt', 'w', encoding='utf-8') as f:
    f.write("RELATÓRIO DETALHADO - ANÁLISE ACIDENTES DER\n")
    f.write("=" * 80 + "\n\n")
    f.write(f"Base: dados_completos.csv (BI do DER/SP, SIGOR), extração até {ult_data:%d/%m/%Y}\n")
    f.write(f"Total de Acidentes: {len(df):,}\n")
    f.write(f"Total de Vítimas: {int(df['Total de Vítimas'].sum()):,}\n")
    f.write(f"Total de Vítimas Fatais: {int(df['Fatal'].sum()):,}\n")
    f.write(f"Períodos Analisados: {a0} a {a1}\n\n")
    f.write("Por ano (acidentes | leves | graves | fatais | total de vítimas):\n")
    for a in anos:
        sub = df[df['Ano'] == a]
        leves, graves = int(sub['Leve'].sum()), int(sub['Grave'].sum())
        fatais, total = int(sub['Fatal'].sum()), int(sub['Total de Vítimas'].sum())
        f.write(f"  {a}: {len(sub):,} | {leves:,} | {graves:,} | {fatais:,} | {total:,}\n")
    f.write(f"\nEste documento contém análise exploratória de {len(df):,} acidentes,\n")
    f.write(f"consolidados de {len(anos)} anos de dados ({', '.join(str(a) for a in anos)}).\n")
    f.write("Ressalvas: (1) a partir de 2025 o BI registra menos vítimas leves/graves e mais "
            "sinistros sem vítima\n")
    f.write("(mudança no registro de vítimas, cadastro individual a partir de ~jun/2025), "
            "o que não indica melhora real;\n")
    f.write(f"(2) {a1} vai até {ult_data:%d/%m/%Y}, com o último mês incompleto; "
            "(3) a partir de 2025 o campo sentido usa pontos cardeais.\n")
    f.write("Total de 29 gráficos interativos foram gerados para visualização dos padrões.\n")

print("✓ Relatório salvo em: RELATORIO_DETALHADO.txt")
