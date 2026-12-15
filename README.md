# Análise de Acidentes DER - São Paulo (2023-2024-2025)

📊 **Dashboard Interativo de Análise Exploratória de Acidentes nas Rodovias Estaduais de São Paulo**

## 🌐 Acesse o Site

**[👉 Acessar Dashboard Online](https://56.125.163.194/sigma-apps/acidentes-der)**

## 🗺️ Painel Integrado (novo)

**`painel.html`** reúne num só lugar toda a informação do
[Painel de Sinistros e Vítimas do DER/SP](https://app.powerbi.com/view?r=eyJrIjoiYmIxZjkyM2EtNjczZC00NGI0LTk2OWItNTlmNTMxOTQwOTM3IiwidCI6ImE0OTJiODBhLTQ0MDktNDY4Yy1hZjgwLWVlMzlkMGNhZjkwMCJ9)
(Power BI, base SIGOR) e acrescenta o que o BI não oferece: mapa de pontos, de calor e por município ligado a
todos os indicadores, gráficos e registros; trechos críticos; dia da semana × hora; município de cada sinistro;
tabela com exportação; malha rodoviária estadual do DER com cada subtrecho colorido por sinistros/km e ligado aos filtros.

Atualização dos dados:

```bash
python raspar_powerbi_der.py      # extrai do BI publicado -> dados/powerbi/*.csv
python gerar_malha_rodoviaria.py  # Sistema Rodoviário Estadual (shapefile DER) -> dados/painel/malha_rodoviaria.geojson
python gerar_dados_painel.py      # gera dados/painel/painel_dados.json (liga sinistros a municípios e subtrechos)
```

## 📈 Estatísticas Gerais (BI DER/SP, extração de 15/12/2026)

| Métrica | Valor |
|---------|-------|
| **Total de Sinistros** | 55.111 |
| **Total de Vítimas** | 44.705 |
| **Vítimas Fatais** | 2.788 |
| **Anos Analisados** | 2023 a 2026 |

## 📊 Dados por Ano

| Ano | Sinistros | Vítimas | Vítimas fatais |
|-----|-----------|---------|----------------|
| 2023 | 14.389 | 13.076 | 744 |
| 2024 | 13.882 | 13.426 | 769 |
| 2025 | 13.599 | 9.321 | 671 |
| 2026 (até 15/12) | 13.241 | 8.882 | 604 |

> Os 29 gráficos `01-29_*.html` e os dashboards antigos usam a base histórica das planilhas 2023–2025.

## 🗂️ Estrutura do Projeto

```
📁 acidentes-der-analise-exploratoria/
├── 📄 portal.html          # Página inicial do portal
├── 📄 index.html           # Portal
├── 📄 painel.html          # Painel Integrado (BI DER + mapa, 2023-2026)
├── 🐍 raspar_powerbi_der.py / gerar_dados_painel.py
├── 📁 dados/               # powerbi (bruto), ibge (malha), painel (dados do painel)
├── 📄 dashboard.html       # Dashboard compacto
├── 📄 RELATORIO_EXECUTIVO.html  # Relatório executivo
├── 📄 GUIA_ACESSO.html     # Guia de navegação
├── 📊 01-29_*.html         # 29 gráficos interativos
├── 🐍 gerar_graficos_*.py  # Scripts Python
├── 📁 dados_completos.csv  # Base de dados consolidada
└── 📁 *.xlsx               # Arquivos Excel originais
```

## 🎨 Visualizações Incluídas

### 📈 Visão Geral (5 gráficos)
- Total de acidentes por ano
- Total de vítimas por ano
- Tipos de acidentes
- Acidentes por sentido da via
- Resumo estatístico comparativo

### 👥 Análise de Vítimas (6 gráficos)
- Vítimas por gravidade
- Comparação de vítimas entre anos
- Média de vítimas por tipo de acidente
- Análise de percentis
- Índice de severidade
- Distribuição por regional

### ⏱️ Séries Temporais (5 gráficos)
- Série temporal de acidentes
- Série temporal de vítimas
- Acidentes por dia da semana
- Análise sazonal
- Taxa de variação mensal

### 🗺️ Análise Geográfica (6 gráficos)
- Top rodovias com mais acidentes
- Acidentes por regional
- Heatmaps (rodovia x mês, regional)
- Distribuição por quilometragem
- Densidade por faixa de KM

### 🔍 Padrões e Correlações (5 gráficos)
- Matriz de correlação
- Scatter KM vs Vítimas
- Tipos de acidentes por gravidade
- Matriz rodovia x tipo de acidente
- Tipos de ocorrências

### ⚠️ Análise de Risco (2 gráficos)
- Top 20 rodovias mais perigosas
- Taxa de mortalidade por rodovia

## 🛠️ Tecnologias Utilizadas

- **Python** - Processamento de dados
- **Pandas** - Manipulação de dados
- **Plotly** - Gráficos interativos
- **HTML/CSS** - Interface web responsiva

## 📝 Como Executar Localmente

```bash
# Clone o repositório
git clone https://github.com/vpcapanema/acidentes-der-analise-exploratoria.git

# Entre na pasta
cd acidentes-der-analise-exploratoria

# Abra o portal no navegador
start portal.html  # Windows
open portal.html   # macOS
xdg-open portal.html  # Linux
```

## 📄 Licença

Este projeto é de uso público para fins educacionais e de análise.

---

**Desenvolvido com 💚 usando dados do DER-SP**
