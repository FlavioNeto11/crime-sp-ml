# crime-sp-ml — Análise espaço-temporal de crimes em São Paulo com ML

Projeto de Machine Learning sobre as ocorrências criminais da **SSP/SP**
(2022–2026, município de São Paulo). A pergunta-guia:

> **Olhar só a localização do crime concentra a leitura em áreas de alta
> circulação (ex.: Av. Paulista) e pode esconder padrões. O tempo (hora/período)
> agrega informação útil a essa leitura?**

O trabalho percorre o ciclo completo: preparação dos dados → análise
exploratória → mapas sem/com tempo → visualização 3D → **clusterização** →
**modelo preditivo supervisionado** aplicado a um caso concreto: **ordenar as
opções de uma URA (Unidade de Resposta Audível) do 190** conforme local e hora.

> ⚠️ A proposta original (apenas coleta/limpeza/visualização) **evoluiu**. Veja
> [`reports/proposta_atualizada.md`](reports/proposta_atualizada.md).

---

## Principais resultados

**Modelo preditivo (melhor: RandomForest)** — entrada `lat, lon, hora`:

| Métrica | RandomForest | Base-rate (`dummy_prior`) |
|---|---|---|
| Accuracy (top-1) | **0,457** | 0,362 |
| Top-2 accuracy | **0,714** | 0,695 |
| Top-3 accuracy | **0,827** | 0,812 |
| Balanced accuracy | 0,071 | 0,050 |
| Macro F1 | 0,065 | 0,027 |

- O **maior ganho** do modelo está no **top-1** (+9,5 pontos sobre a base-rate):
  localização + hora ajudam a escolher o crime **mais** provável.
- O **top-3 é dominado pela base-rate** (Furto/Roubo respondem por ~75% dos
  casos). O valor para a URA é a **reordenação por local/horário** — ex.: de
  manhã na Zona Leste o *furto de veículo* sobe a #1; à noite na região central
  o *roubo* domina. Ver [`reports/ura_examples.md`](reports/ura_examples.md).
- **Desbalanceamento (trade-off explícito):** a variante `class_weight=balanced`
  triplica a *balanced accuracy* (0,163) mas derruba o top-1 para 0,153 —
  imprópria para a URA. Documenta o impacto do desbalanceamento.

**Clusterização (KMeans, k=9):** silhouette ≈ **0,32** (clusters sobrepostos —
*localização sozinha separa pouco*). DBSCAN/HDBSCAN se mostraram instáveis
(colapso a 1 cluster ou 56–80% de ruído, conforme parâmetros). Ainda assim, a
**região central se divide em clusters que diferem essencialmente pelo
horário** — evidência a favor da tese do tempo. Ver
[`reports/cluster_summary.csv`](reports/cluster_summary.csv).

---

## Estrutura do projeto

```
data/
  raw/         SPDadosCriminais_2026.xlsx  (demais anos no Portal da SSP/SP)
  processed/   SPDadosCriminais_Preprocessed.csv.bz2   (dataset limpo — fonte)
src/
  config.py          caminhos, constantes, bounding boxes, mapeamentos
  pipeline.py        limpeza original dos .xlsx -> CSV processado (SSP/SP)
  utils.py           helpers do pipeline
  data_loader.py     carga + limpeza final + subsets (supervisionado/exploratório)
  features.py        features espaço-temporais, scalers, one-hot
  visualization.py   figuras de EDA (PNG)
  maps.py            mapas folium (sem/com tempo, Paulista)
  viz3d.py           visualização 3D (Plotly)
  clustering.py      KMeans/DBSCAN/HDBSCAN + métricas + resumo
  modeling.py        modelos supervisionados + métricas + persistência
  ura_ranking.py     predict_top_crimes / gerar_opcoes_ura
notebooks/           01_ingestao … 06_visualizacoes (chamam src/)
reports/
  figures/           PNGs de EDA, matriz de confusão, 3D (HTML)
  maps/              mapas folium (HTML)
  cluster_summary.csv, clustering_metrics.json, model_metrics.json
  ura_examples.md, proposta_atualizada.md, apresentacao_crime_sp_ml.*
models/              crime_classifier.joblib, label_encoder.joblib, preprocessing_pipeline.joblib
run_all.py           orquestra tudo de ponta a ponta
requirements.txt
```

## Instalação

```bash
python -m venv .venv && . .venv/Scripts/activate   # Windows (PowerShell: .\.venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```

Requer **Python 3.12+**. Dependências principais: pandas, scikit-learn,
matplotlib/seaborn, plotly, folium, joblib, python-pptx. (geopandas/xgboost/
lightgbm/hdbscan **não** são necessários — usamos folium e o `sklearn`.)

## Como executar

**Tudo de uma vez** (gera todos os artefatos em `reports/` e `models/`):

```bash
python run_all.py            # pipeline completo
python run_all.py --rapido   # só dados + modelo (pula mapas/3D/clustering)
```

**Módulos individualmente** (a partir de `src/`):

```bash
cd src
python data_loader.py     # constrói o cache limpo e imprime o resumo
python visualization.py   # figuras de EDA -> reports/figures
python maps.py            # mapas folium -> reports/maps
python viz3d.py           # 3D -> reports/figures
python clustering.py      # clustering -> figuras/mapas/cluster_summary.csv
python modeling.py        # treina e salva o modelo + métricas
python ura_ranking.py     # exemplos de URA + reports/ura_examples.md
```

**Notebooks** (exploração guiada; reaproveitam `src/`):

```bash
jupyter lab    # abra notebooks/01_ingestao.ipynb … 06_visualizacoes.ipynb
```

**Usar o modelo no código:**

```python
import sys; sys.path.insert(0, "src")
from ura_ranking import predict_top_crimes, gerar_opcoes_ura
predict_top_crimes(-23.5613, -46.6558, "19:00", top_k=3)
gerar_opcoes_ura(-23.5487, -46.4583, 8)
```

## Entregáveis

- **Código** modular (`src/`) + `run_all.py` + 6 notebooks executáveis.
- **Figuras** de EDA, **matriz de confusão** e **3D** em `reports/figures/`.
- **Mapas** interativos (sem/com tempo, Paulista, clusters) em `reports/maps/`.
- **Métricas**: `model_metrics.json`, `clustering_metrics.json`,
  `cluster_summary.csv`.
- **Modelos** persistidos em `models/`.
- **Exemplo de URA** (`reports/ura_examples.md`), **proposta atualizada** e
  **apresentação** (`reports/apresentacao_crime_sp_ml.pptx`/`.md`).

## Como gerar os mapas e a apresentação

- Mapas/figuras: `python run_all.py` (ou os módulos individuais acima).
- Apresentação: `python src/build_presentation.py` (gera o `.pptx`); um
  espelho em Markdown fica em `reports/apresentacao_crime_sp_ml.md`.

## Limitações

- **Desbalanceamento severo** (Furto/Roubo ≈ 75%): o modelo acerta os crimes
  comuns, mas tem **macro-F1 baixo** (não distingue bem crimes raros).
- **Estrutura espacial fraca isolada** (silhouette ≈ 0,3): clusters sobrepostos.
- **Dados de registro**: refletem subnotificação e circulação, **não** risco por
  morador; sem causalidade (achados descritos como **hipótese**).
- Parcela das ocorrências não tem hora exata; a aproximação por período é
  **exploratória** e não entra no modelo supervisionado.

## Ética

Protótipo **acadêmico** de **ordenação** de opções de menu — **não** decide,
**não** direciona policiamento e **não** substitui o atendente humano (sempre
oferecido). Modelos sobre dados históricos podem reproduzir vieses; uso real
exigiria auditoria, transparência e governança. Detalhes em
[`reports/proposta_atualizada.md`](reports/proposta_atualizada.md).

## Dados

Fonte: [Portal da Transparência da SSP/SP](https://www.ssp.sp.gov.br/estatistica/consultas).
Apenas o arquivo de 2026 é versionado (`data/raw/`); os demais anos podem ser
baixados do Portal. O CSV processado (`data/processed/`) é a fonte de verdade.
```
