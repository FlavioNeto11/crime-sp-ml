# Proposta Atualizada do Trabalho

## Título
**Análise espaço-temporal de ocorrências criminais em São Paulo com clusterização e modelo preditivo para ordenação inteligente de opções em URA de emergência.**

> ⚠️ **Mudança de escopo.** A proposta original limitava-se à coleta, limpeza e
> visualização dos dados criminais da SSP/SP. Este documento registra a
> **evolução** do trabalho: além da preparação dos dados (já concluída), o
> projeto passou a incluir **análise exploratória**, **mapas espaço-temporais**,
> **clusterização não supervisionada** e um **modelo preditivo supervisionado**
> aplicado a um caso de uso concreto — a **ordenação das opções de uma URA
> (Unidade de Resposta Audível) do 190**. O fio condutor é mostrar que **olhar a
> localização do crime sem o tempo concentra a leitura em áreas de alta
> circulação (ex.: Av. Paulista) e esconde padrões que só aparecem quando o
> horário entra na análise**.

---

## Problema
Mapas de criminalidade construídos apenas com latitude e longitude tendem a
"acender" as mesmas regiões de alta circulação — Centro, Av. Paulista,
corredores comerciais — independentemente do tipo de crime ou do horário. Essa
visão, embora intuitiva, é **insuficiente para decisão**: ela mistura
ocorrências de naturezas e horários muito diferentes num único calor visual e
pode sugerir conclusões equivocadas (ex.: "a Paulista é a região mais
perigosa"), quando na verdade reflete fluxo de pessoas. A pergunta do trabalho
é: **o componente temporal (hora/período) acrescenta informação útil à leitura
espacial das ocorrências?**

## Motivação
- **Acadêmica:** exercitar o ciclo completo de um projeto de ciência de dados —
  preparação, EDA, aprendizado não supervisionado e supervisionado — com
  honestidade metodológica (testar hipóteses, comparar métricas, **rejeitar**
  hipóteses fracas e declarar limitações).
- **Aplicada:** demonstrar um uso plausível e socialmente sensível — **priorizar
  as opções de um menu de URA do 190** conforme local e horário, reduzindo o
  tempo até o cidadão chegar à opção certa — **sem** substituir o atendente
  humano e **sem** automatizar decisão policial.

## Objetivo geral
Investigar, de forma reprodutível, se e como a **dimensão temporal** melhora a
leitura espacial das ocorrências criminais em São Paulo, entregando análises,
visualizações e um protótipo de modelo que **ordena os tipos de crime mais
prováveis** para um dado (latitude, longitude, hora).

## Objetivos específicos
1. Padronizar e validar o dataset já limpo (coordenadas, hora, período, tipo).
2. Caracterizar o **desbalanceamento** das classes e as **limitações** dos dados.
3. Produzir **mapas sem tempo** (e o contraponto com foco/exclusão da Paulista)
   e **mapas com tempo** (por período e por hora) para comparação.
4. Construir uma **visualização 3D** (longitude × latitude × hora, colorida por
   tipo) para enxergar as três dimensões simultaneamente.
5. Aplicar **clusterização** (KMeans, DBSCAN, HDBSCAN) sobre features
   espaço-temporais e avaliar com métricas internas.
6. Treinar e comparar **modelos supervisionados** que estimam a probabilidade de
   cada tipo de crime e ordenam os mais prováveis.
7. Entregar funções de aplicação: `predict_top_crimes(...)` e
   `gerar_opcoes_ura(...)`.

## Base de dados
- **Fonte:** Portal da Transparência da **SSP/SP** (Secretaria da Segurança
  Pública de São Paulo), arquivos `SPDadosCriminais_<ano>.xlsx`, anos **2022 a
  2026** (2026 até a data de corte 2026-04-29).
- **Escopo:** município de São Paulo (COD IBGE 3550308).
- **Volume:** **2.084.529** ocorrências após a limpeza inicial (pipeline em
  `src/pipeline.py`).
- **Campos centrais:** `NATUREZA_APURADA` (tipo de crime — **alvo**),
  `LATITUDE`/`LONGITUDE`, `HORA_OCORRENCIA_BO` (hora exata) e `DESCR_PERIODO`
  (período textual: manhã/tarde/noite/madrugada/"hora incerta").

## Metodologia

### 1. Preparação dos dados
- Padronização de colunas e tipos; remoção da coluna de índice serializada.
- **Coordenadas:** conversão para float e **filtro pelo bounding box do
  município**; descarte de ~195 mil linhas com `lat/long = 0` ou fora da cidade.
- **Hora:** parsing de `HORA_OCORRENCIA_BO` para hora inteira [0,23].
- **Período:** normalização de `DESCR_PERIODO` (caixa mista + *mojibake*) para
  rótulos canônicos {madrugada, manhã, tarde, noite, indeterminado}.
- **Alvo:** correção de *mojibake* que duplicava uma classe de
  `NATUREZA_APURADA` (en-dash vs hífen).
- **Duas trilhas de tempo (decisão metodológica explícita):**
  - **Modelo supervisionado:** usa **apenas hora exata**; descarta período
    textual e "hora incerta" — evita injetar incerteza temporal e **vazamento**.
  - **EDA/clustering:** opcionalmente mapeia período → hora aproximada (pontos
    médios 3/9/15/21h), **claramente sinalizado** como aproximação.
- **Features de tempo:** hora, período, hora normalizada e **codificação
  cíclica** `sin(2πh/24)`, `cos(2πh/24)` (aproxima 23h de 0h).
- **Escalonamento:** `StandardScaler`/`MinMaxScaler` conforme a etapa.

### 2. Técnicas usadas
- **Limpeza e preparação:** pandas; parsing robusto; tratamento de colunas
  ausentes; cache em pickle para reprodutibilidade rápida.
- **One-hot encoding** de `NATUREZA_APURADA` para análises exploratórias e
  clustering (nunca como entrada do modelo supervisionado).
- **Visualização geográfica:** `folium` (mapas de pontos e de densidade,
  animações temporais com `HeatMapWithTime`); `matplotlib`/`seaborn` (figuras
  estáticas); `plotly` (3D interativo).
- **Análise temporal:** distribuição por hora/período e **assinatura temporal
  por tipo de crime** (heatmap hora × crime normalizado por linha).
- **Clusterização:** `KMeans` (MiniBatch, no dataset completo) com **método do
  cotovelo**, **silhouette**, **Davies-Bouldin** e **Calinski-Harabasz** para
  vários *k*; `DBSCAN` e `HDBSCAN` em amostra (custo de memória/tempo), com
  parâmetros documentados (nº de clusters e % de ruído).
- **Classificação supervisionada:** `Pipeline` (StandardScaler + classificador);
  baseline (`DummyClassifier`, `LogisticRegression`), `RandomForestClassifier` e
  `HistGradientBoostingClassifier`; split estratificado, `random_state` fixo,
  `class_weight` balanceado; métricas accuracy, balanced accuracy, macro/weighted
  F1, **top-3 accuracy**, classification report e matriz de confusão.

## Entregáveis
- **Código** modular em `src/` (loader, features, visualização, mapas, 3D,
  clustering, modelagem, URA) + `run_all.py` + 6 notebooks.
- **Figuras** (`reports/figures/`), **mapas** (`reports/maps/`), **métricas**
  (`reports/model_metrics.json`, `reports/clustering_metrics.json`,
  `reports/cluster_summary.csv`), **matriz de confusão**.
- **Modelos** persistidos (`models/*.joblib`).
- **Funções de aplicação** `predict_top_crimes` e `gerar_opcoes_ura` +
  `reports/ura_examples.md`.
- **Esta proposta** e a **apresentação** (`reports/apresentacao_crime_sp_ml.*`).

## Limitações
- **Desbalanceamento severo:** `FURTO - OUTROS` e `ROUBO - OUTROS` somam ~75% das
  ocorrências; classes raras (latrocínio, homicídios) têm poucos exemplos. Isso
  limita a capacidade do modelo de distinguir crimes raros (macro-F1 baixo) e
  domina também a clusterização.
- **Estrutura espacial fraca isolada:** as métricas internas de clustering são
  modestas (silhouette ≈ 0,3), indicando **clusters sobrepostos** — coerente com
  a tese de que *localização sozinha explica pouco*.
- **Dados históricos e de registro:** refletem **subnotificação** e padrões de
  **registro/circulação**, não necessariamente o risco real por morador.
- **Hora "00:00:00" e período textual:** parcela das ocorrências não tem hora
  exata; a aproximação por período é exploratória, não usada no modelo.
- **Sem causalidade:** todo achado é descrito como **hipótese** ("há indícios",
  "sugere"), nunca como relação causal.

## Próximos passos
- Enriquecer com variáveis contextuais (densidade populacional, uso do solo,
  iluminação, transporte) para explicar melhor a variação espacial.
- Tratar o desbalanceamento com reamostragem/calibração e avaliar ganho real.
- Modelos espaço-temporais dedicados (ex.: modelos de intensidade/pontos).
- Validação temporal (treinar no passado, testar no futuro) para uso operacional.

## Considerações éticas
- O protótipo de URA **ordena opções de menu**; **não** decide, **não**
  direciona policiamento e **não** substitui o atendente humano (sempre presente
  como opção).
- **Risco de viés:** modelos treinados em dados históricos podem **reproduzir e
  amplificar** padrões de policiamento/registro. Qualquer uso real exigiria
  auditoria de viés, transparência e governança.
- **Não estigmatizar territórios:** os mapas evitam linguagem que rotule regiões
  como "perigosas"; concentração de registros ≠ risco individual.
- **Privacidade:** o trabalho usa dados agregados/públicos da SSP/SP; nenhum dado
  pessoal identificável é versionado.
