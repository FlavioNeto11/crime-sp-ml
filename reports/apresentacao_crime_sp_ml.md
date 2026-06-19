# Análise espaço-temporal de crimes em São Paulo
_Localização e horário ajudam a ordenar os tipos de ocorrência? · SSP/SP 2022–2026_

---
## 2. Pergunta do trabalho
- Mapa só com lat/long destaca áreas de maior circulação (Centro, Paulista) para quase todo tipo de crime.
- Isso mede registro e movimento, não risco de quem mora ali.
- Incluir o horário ajuda a separar melhor os tipos e a ordenar opções de atendimento?

---
## 3. Dados e filtros
- SSP/SP, município de SP, 2022–2026 (corte 29/04/2026). 2,08 mi de ocorrências.
- 24 naturezas após a limpeza; coordenadas inválidas descartadas (~195 mil).
- Modelo usa só hora exata e 20 classes (ver resultados).
- Forte desbalanceamento: Furto + Roubo ≈ 75%.

---
## 4. Preparação das variáveis
- Entrada do modelo: latitude, longitude, hora.
- Hora em seno/cosseno (23h e 0h ficam próximas).
- Tipo de crime é o alvo — nunca entra como entrada (vazamento).
- Período textual só na exploração, não no modelo.

---
## 5. Mapa sem o horário
- Concentração no Centro/Paulista.
- Tirando a Paulista, outras manchas continuam.
- Lê concentração de registros e circulação, não risco por morador.

---
## 6. Mapa com o horário
- Cada tipo tem horário típico (roubo de carga de dia; roubo de veículo à noite).
- Observado nos dados; não afirma causa.

---
## 7. Visualização 3D
- lon × lat × hora, cor = tipo de crime.
- Apoio visual para hipóteses, não substitui métrica.

---
## 8. Clusterização
- KMeans sobre lat, lon e hora (seno/cosseno); k = 9.
- Silhouette ≈ 0.32: grupos pouco separados.
- DBSCAN/HDBSCAN sensíveis ao parâmetro; sem partição estável.

---
## 9. O que os clusters sugerem (hipótese)
- Exploração, não prova.
- A região central se divide em grupos que mudam pelo horário.
- Furto/Roubo dominam todos os grupos (desbalanceamento).

---
## 10. Modelo preditivo
- Entrada lat/long/hora → probabilidade por tipo; 20 classes; split estratificado.
- Comparados Dummy/LogReg/RF/HistGB; vencedor: **random_forest**.
- Escolha pelo top-1 (acerto da 1ª opção), não pelo top-3.

---
## 11. Exemplo da URA
- Menu curto: até 2 tipos + falar com atendente (sempre presente).
- Ordena opções; não classifica a ocorrência nem decide despacho.
- Ranking muda com local/horário (ver `reports/ura_examples.md`).

---
## 12. Resultados do modelo
- Top-1 **45.7%** vs base-rate 36.2% (**+9.5 pp**).
- Top-3 82.7% ≈ baseline 81.2% → mérito da distribuição.
- Balanced acc 0.071 e macro-F1 0.065: **baixos**.
- Melhora o top-1, mas concentra previsões nas classes frequentes; pouca leitura para crimes raros.

---
## 13. Limitações e ética
- Não distingue bem crimes raros.
- Mapas refletem registro/circulação, não risco real.
- Protótipo de ordenação; não decide policiamento; atendente sempre disponível.
- Possível viés histórico de notificação/policiamento.

---
## 14. Conclusão
- O horário ajuda: clusters mudam por hora; top-1 sobe +9.5 pp sobre a base-rate.
- Clustering gera hipóteses, não prova.
- Ganho real é modesto e está no top-1; o top-3 vem da distribuição.
- Próximos: variáveis de contexto, desbalanceamento, validação temporal.
