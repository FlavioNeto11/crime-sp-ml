# Análise espaço-temporal de crimes em São Paulo com ML
_Clusterização e modelo preditivo para ordenação inteligente de opções em URA do 190 · SSP/SP 2022–2026_

---
## 2. Problema
- Mapas só com lat/long concentram a leitura em áreas de alta circulação (Paulista/Centro).
- Misturam tipos e horários; podem sugerir conclusões equivocadas.
- **O tempo (hora/período) agrega informação útil à leitura espacial?**

---
## 3. Dados
- SSP/SP, município de SP, 2022–2026. **2.084.529** ocorrências.
- Campos: NATUREZA_APURADA (alvo), LATITUDE/LONGITUDE, HORA_OCORRENCIA_BO, DESCR_PERIODO.
- 24 classes, **desbalanceadas** (Furto/Roubo ≈ 75%).

---
## 4. Preparação
- Filtro geográfico (bbox SP), descarte de ~195k coordenadas inválidas.
- Normalização de período (mojibake/caixa) e da hora; **codificação cíclica** sin/cos.
- Modelo usa só **hora exata** (sem vazamento); EDA/clustering podem usar hora aproximada por período.

---
## 5. Mapa sem tempo
- Densidade concentra no Centro/Paulista (alta circulação).
- Excluindo a Paulista, outras manchas persistem — não é uma região única.
- `reports/maps/mapa_crimes_heatmap_sem_tempo.html`

---
## 6. Mapa com tempo
- Cada crime tem assinatura horária (roubo de carga ~9–12h; roubo de veículo ~19–22h).
- `HeatMapWithTime` por período/hora mostra as manchas se deslocando (hipótese).

---
## 7. Visualização 3D
- X=longitude, Y=latitude, Z=hora (norm.), cor=tipo de crime.
- Espaço + tempo + tipo simultaneamente; intuição, não substitui métricas.

---
## 8. Clusterização
- KMeans k=9, silhouette ≈ 0.32 (clusters sobrepostos).
- DBSCAN/HDBSCAN instáveis (1 cluster ou 56–80% ruído).
- Localização sozinha separa pouco.

---
## 9. Hipóteses (com cautela)
- A região central se divide em clusters que diferem essencialmente pelo **horário**.
- Furto/Roubo dominam todos os clusters (desbalanceamento).
- Assinaturas diurnas/noturnas por tipo — indícios, não causalidade.

---
## 10. Modelo preditivo
- Entrada lat/long/hora → probabilidade por crime; melhor: **random_forest**.
- Baseline (Dummy/LogReg) vs RandomForest vs HistGB; split estratificado.
- Top-1 **45.7%** vs base-rate 36.2% (+9.5 pp).

---
## 11. Exemplo URA 190
- Menu curto: no máx. 2 crimes + falar com atendente.
- "190. Selecione: 1. Roubo. 2. Furto. 3. Falar com atendente."
- O ranking muda por local/horário (ver `reports/ura_examples.md`).

---
## 12. Resultados
- Top-1 45.7% | Top-2 71.4% | Top-3 82.7%.
- Balanced acc 0.071 | Macro-F1 0.065.
- Matriz de confusão colapsa em Furto/Roubo (desbalanceamento). Variante balanceada: bal-acc 0.163, top-1 15.3%.

---
## 13. Ética e limitações
- Ordena opções; não decide, não substitui o atendente.
- Viés de dados históricos; macro-F1 baixo (crimes raros); sem causalidade.

---
## 14. Conclusão
- O tempo melhora a leitura espacial (clusters por horário; +9.5 pp no top-1).
- Clustering gera hipóteses, mas localização sozinha separa pouco.
- Classificação ordena opções da URA por local/horário — com ressalvas.
