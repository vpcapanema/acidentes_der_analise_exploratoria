import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# Carrega a base consolidada (BI do DER/SP, gerada por consolidar_dados.py).
# Os anos são lidos da própria base, sem lista fixa.
print("Carregando dados...")
df_total = pd.read_csv('dados_completos.csv', low_memory=False)
df_total['Data Abertura'] = pd.to_datetime(
    df_total['Data Abertura'], format='mixed', errors='coerce')
anos = sorted(df_total['Ano'].dropna().astype(int).unique())

# Obter informações gerais
print("\n=== ANÁLISE EXPLORATÓRIA ===\n")
for a in anos:
    print(f"Acidentes {a}: {int((df_total['Ano'] == a).sum()):,}")
print(f"Total: {len(df_total):,}")
print(f"Último registro: {df_total['Data Abertura'].max():%d/%m/%Y}")

print("\n=== COLUNAS DISPONÍVEIS ===")
print(df_total.columns.tolist())

print("\n=== PRIMEIRAS LINHAS ===")
print(df_total.head(10))

print("\n=== TIPOS DE DADOS ===")
print(df_total.dtypes)

print("\n=== ESTATÍSTICAS ===")
print(df_total.describe())

print("\n=== VALORES FALTANTES ===")
print(df_total.isnull().sum())
