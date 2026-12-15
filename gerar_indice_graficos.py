#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Documentação de Gráficos
Gerado a partir de dados_completos.csv (BI DER/SP, 2023-2026)
"""

graficos = {
    "VISÃO GERAL": {
        "01_total_acidentes_por_ano.html": {
            "titulo": "Quantos acidentes ocorrem por ano?",
            "descricao": ("Acidentes por ano, com o total no topo e a divisão por classificação "
                          "(sem vítima, com vítima, fatal)"),
            "tipo": "Stacked Bar Chart",
            "variaveis": ["Ano", "Classificação", "Acidentes"]
        },
        "03_total_vitimas_por_ano.html": {
            "titulo": "Quantas vítimas por ano?",
            "descricao": ("Vítimas por ano, com o total no topo e a divisão por gravidade (leve, "
                          "grave, fatal)"),
            "tipo": "Stacked Bar Chart",
            "variaveis": ["Ano", "Gravidade", "Vítimas"]
        },
        "04_tipos_acidentes.html": {
            "titulo": "Quais tipos de acidente mais pesam?",
            "descricao": ("Os 10 tipos de acidente mais frequentes no período, divididos por "
                          "classificação"),
            "tipo": "Horizontal Stacked Bar Chart",
            "variaveis": ["Tipo", "Classificação", "Acidentes"]
        },
        "07_tipos_ocorrencias.html": {
            "titulo": "Qual a gravidade dos acidentes?",
            "descricao": "Proporção (%) de cada classificação de acidente em cada ano",
            "tipo": "100% Stacked Bar Chart",
            "variaveis": ["Ano", "Classificação", "% dos acidentes"]
        },
        "11_acidentes_por_sentido.html": {
            "titulo": "Em que sentido da via ocorrem os acidentes?",
            "descricao": ("Proporção (%) de acidentes por sentido em cada ano (registro mudou de "
                          "crescente/decrescente para pontos cardeais)"),
            "tipo": "100% Horizontal Stacked Bar Chart",
            "variaveis": ["Ano", "Sentido", "% dos acidentes"]
        },
        "29_resumo_estatistico.html": {
            "titulo": "Resumo por ano: acidentes e vítimas",
            "descricao": ("Dois painéis lado a lado com acidentes e vítimas por ano, coloridos "
                          "por gravidade"),
            "tipo": "Stacked Bar Chart (2 painéis)",
            "variaveis": ["Ano", "Gravidade", "Acidentes", "Vítimas"]
        }
    },

    "ANÁLISE DE VÍTIMAS": {
        "02_vitimas_por_gravidade.html": {
            "titulo": "Qual a gravidade das vítimas?",
            "descricao": "Peso (%) de vítimas leves, graves e fatais em cada ano",
            "tipo": "100% Horizontal Stacked Bar Chart",
            "variaveis": ["Ano", "Gravidade", "% das vítimas"]
        },
        "14_comparacao_vitimas.html": {
            "titulo": "Quantas vítimas por ano e qual a gravidade?",
            "descricao": "Vítimas por ano divididas em leves, graves e fatais, com o total no topo",
            "tipo": "Stacked Bar Chart",
            "variaveis": ["Ano", "Gravidade", "Vítimas"]
        },
        "23_media_vitimas_tipo_acidente.html": {
            "titulo": "Quantas vítimas cada tipo de acidente causa, em média?",
            "descricao": ("Média de vítimas por acidente nos 10 tipos com maior média (mínimo de "
                          "100 casos), decomposta em leves, graves e fatais"),
            "tipo": "Horizontal Stacked Bar Chart",
            "variaveis": ["Tipo", "Gravidade", "Vítimas por acidente"]
        },
        "10_severidade_acidentes.html": {
            "titulo": "A gravidade dos acidentes mudou de um ano para o outro?",
            "descricao": "Proporção (%) de acidentes sem vítima, com vítima e fatais em cada ano",
            "tipo": "100% Stacked Bar Chart",
            "variaveis": ["Ano", "Classificação", "% dos acidentes"]
        },
        "25_boxplot_vitimas_regional.html": {
            "titulo": "Quais regionais têm acidentes mais graves?",
            "descricao": ("Classificação dos acidentes (%) em cada regional, ordenada pela "
                          "parcela de acidentes fatais"),
            "tipo": "100% Horizontal Stacked Bar Chart",
            "variaveis": ["Regional", "Classificação", "% dos acidentes"]
        }
    },

    "SÉRIES TEMPORAIS": {
        "08_serie_temporal_acidentes.html": {
            "titulo": "Os acidentes por mês estão subindo ou caindo?",
            "descricao": ("Acidentes por mês e classificação, de 2023 a 2026 (2026 até 15/12; "
                          "último mês parcial marcado com círculo)"),
            "tipo": "Line Chart",
            "variaveis": ["Mês", "Classificação", "Acidentes"]
        },
        "09_serie_temporal_vitimas.html": {
            "titulo": "Quantas vítimas por mês, e quão graves?",
            "descricao": ("Vítimas por mês e gravidade (leve, grave, fatal); o registro de "
                          "vítimas mudou em 2025"),
            "tipo": "Line Chart",
            "variaveis": ["Mês", "Gravidade", "Vítimas"]
        },
        "16_acidentes_dia_semana.html": {
            "titulo": "Quais dias da semana têm mais acidentes?",
            "descricao": ("Acidentes por ano e dia da semana, com intensidade de cor "
                          "proporcional ao volume"),
            "tipo": "Heatmap",
            "variaveis": ["Ano", "Dia da semana", "Acidentes"]
        },
        "22_analise_sazonal.html": {
            "titulo": "Como os acidentes variam mês a mês?",
            "descricao": ("Acidentes por mês (barras empilhadas por classificação) e óbitos "
                          "(linha, eixo à direita)"),
            "tipo": "Stacked Bar + Line Chart (duplo eixo)",
            "variaveis": ["Mês", "Classificação", "Acidentes", "Óbitos"]
        },
        "26_tendencia_variacao_mensal.html": {
            "titulo": "Os acidentes estão subindo ou caindo?",
            "descricao": ("Variação % do total de acidentes de cada mês em relação ao mesmo mês "
                          "do ano anterior (mês parcial fora)"),
            "tipo": "Bar Chart",
            "variaveis": ["Mês", "Variação %"]
        },
        "27_analise_percentis.html": {
            "titulo": "Em que meses acontecem mais acidentes?",
            "descricao": ("Acidentes por mês e ano, com valores anotados (sazonalidade; * mês "
                          "parcial)"),
            "tipo": "Heatmap",
            "variaveis": ["Ano", "Mês", "Acidentes"]
        }
    },

    "ANÁLISE GEOGRÁFICA": {
        "05_rodovias_mais_acidentes.html": {
            "titulo": "Quais rodovias concentram acidentes?",
            "descricao": "As 12 rodovias com mais acidentes, em acidentes por ano",
            "tipo": "Heatmap",
            "variaveis": ["Rodovia", "Ano", "Acidentes"]
        },
        "06_acidentes_por_regional.html": {
            "titulo": "Quais regionais têm mais acidentes?",
            "descricao": "Acidentes por regional no período, divididos por classificação",
            "tipo": "Horizontal Stacked Bar Chart",
            "variaveis": ["Regional", "Classificação", "Acidentes"]
        },
        "13_heatmap_rodovia_mes.html": {
            "titulo": "Quais as 10 rodovias mais críticas e em que meses?",
            "descricao": ("Acidentes por rodovia e mês, somados no período, para as 10 rodovias "
                          "com mais acidentes"),
            "tipo": "Heatmap",
            "variaveis": ["Rodovia", "Mês", "Acidentes"]
        },
        "24_heatmap_regional.html": {
            "titulo": "Onde se concentram acidentes e óbitos?",
            "descricao": ("Dois mapas de calor lado a lado, de acidentes e de óbitos, por "
                          "regional e ano"),
            "tipo": "Heatmap (2 painéis)",
            "variaveis": ["Regional", "Ano", "Acidentes", "Óbitos"]
        },
        "12_distribuicao_km.html": {
            "titulo": "Em que trechos (km) das rodovias há mais acidentes?",
            "descricao": "Acidentes por faixa de 100 km, com o percentual do total",
            "tipo": "Bar Chart",
            "variaveis": ["Faixa de km", "Acidentes"]
        },
        "15_densidade_km.html": {
            "titulo": "Em quais trechos (km) se concentram os acidentes?",
            "descricao": "Acidentes por faixa de 50 km, divididos por classificação",
            "tipo": "Stacked Bar Chart",
            "variaveis": ["Faixa de km", "Classificação", "Acidentes"]
        }
    },

    "PADRÕES E RELAÇÕES": {
        "19_matriz_correlacao.html": {
            "titulo": "Em que dia da semana e mês há mais acidentes?",
            "descricao": "Acidentes por dia da semana e mês, somados no período",
            "tipo": "Heatmap",
            "variaveis": ["Dia da semana", "Mês", "Acidentes"]
        },
        "17_scatter_km_vitimas.html": {
            "titulo": "Em quais trechos o acidente é mais grave?",
            "descricao": ("% de acidentes fatais por faixa de 50 km (faixas com 300 ou mais "
                          "acidentes), com a média como referência"),
            "tipo": "Bar Chart",
            "variaveis": ["Faixa de km", "% fatais"]
        },
        "18_tipos_acidentes_gravidade.html": {
            "titulo": "Quais tipos de acidente pesam mais e matam mais?",
            "descricao": ("Os 8 tipos mais frequentes: acidentes por classificação e % de "
                          "fatais, em dois painéis"),
            "tipo": "Horizontal Stacked Bar Chart (2 painéis)",
            "variaveis": ["Tipo", "Classificação", "Acidentes", "% fatais"]
        },
        "28_matriz_rodovia_tipo.html": {
            "titulo": "Que tipo de acidente predomina em cada rodovia?",
            "descricao": "Acidentes por tipo (8 mais frequentes) e rodovia (8 com mais acidentes)",
            "tipo": "Heatmap",
            "variaveis": ["Tipo", "Rodovia", "Acidentes"]
        }
    },

    "ANÁLISE DE RISCO": {
        "20_top_rodovias_perigosas.html": {
            "titulo": "Quais as 12 rodovias mais perigosas?",
            "descricao": ("Índice de periculosidade (acidentes + 5 x graves + 20 x fatais) das "
                          "12 rodovias de maior índice, por classificação"),
            "tipo": "Horizontal Stacked Bar Chart",
            "variaveis": ["Rodovia", "Classificação", "Índice"]
        },
        "21_taxa_mortalidade_rodovia.html": {
            "titulo": "Em quais rodovias o acidente mais mata?",
            "descricao": ("Óbitos por 100 acidentes nas 12 rodovias de maior taxa (mínimo de 100 "
                          "acidentes)"),
            "tipo": "Horizontal Bar Chart",
            "variaveis": ["Rodovia", "Óbitos por 100 acidentes"]
        }
    }
}

# Calcular totais
total_graficos = sum(len(v) for v in graficos.values())
categorias = list(graficos.keys())

print(f"\n{'=' * 80}")
print("ÍNDICE COMPLETO DE GRÁFICOS - ANÁLISE ACIDENTES DER")
print(f"{'=' * 80}\n")

print(f"TOTAL: {total_graficos} Gráficos em {len(categorias)} Categorias\n")

for categoria, items in graficos.items():
    print(f"\n{'─' * 80}")
    print(f"📊 {categoria} ({len(items)} gráficos)")
    print(f"{'─' * 80}")

    for idx, (arquivo, info) in enumerate(items.items(), 1):
        print(f"\n  {idx}. {info['titulo']}")
        print(f"     Arquivo: {arquivo}")
        print(f"     Tipo: {info['tipo']}")
        print(f"     Descrição: {info['descricao']}")
        print(f"     Variáveis: {', '.join(info['variaveis'])}")

print(f"\n{'=' * 80}")
print("Documentação gerada a partir de dados_completos.csv (2023-2026)")
print(f"{'=' * 80}\n")

# Salvar como arquivo de referência
with open('INDICE_GRAFICOS.txt', 'w', encoding='utf-8') as f:
    f.write("ÍNDICE COMPLETO DE GRÁFICOS - ANÁLISE ACIDENTES DER\n")
    f.write(f"{'=' * 80}\n\n")
    f.write(f"TOTAL: {total_graficos} Gráficos em {len(categorias)} Categorias\n\n")

    for categoria, items in graficos.items():
        f.write(f"\n{'─' * 80}\n")
        f.write(f"📊 {categoria} ({len(items)} gráficos)\n")
        f.write(f"{'─' * 80}\n")

        for idx, (arquivo, info) in enumerate(items.items(), 1):
            f.write(f"\n  {idx}. {info['titulo']}\n")
            f.write(f"     Arquivo: {arquivo}\n")
            f.write(f"     Tipo: {info['tipo']}\n")
            f.write(f"     Descrição: {info['descricao']}\n")
            f.write(f"     Variáveis: {', '.join(info['variaveis'])}\n")

print("✓ Índice de gráficos salvo em: INDICE_GRAFICOS.txt")
