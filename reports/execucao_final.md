# Execução final — log da revisão

Registro do que foi rodado na revisão final, com resultados reais.

## Comandos executados

| Comando | Resultado |
|---|---|
| `pip install -r requirements.txt` | OK — dependências já satisfeitas (só aviso de nova versão do pip) |
| `python src/clustering.py` | OK — regenerou figuras, `cluster_summary.csv` e `clustering_metrics.json` (caminhos relativos, flag `hdbscan_disponivel`) |
| `python src/modeling.py` | OK — retreinou e regenerou `model_metrics.json` (caminhos relativos, seleção por top-1) |
| `python src/ura_ranking.py` | OK — regenerou `ura_examples.md` |
| `python src/build_presentation.py` | OK — regenerou `apresentacao_crime_sp_ml.pptx` e `.md` |
| `python run_all.py --rapido` | OK — concluído em 148s; melhor modelo por `accuracy`: random_forest |

## Resultado do modelo (run_all --rapido)

```
Treino: 930.909 | Teste: 310.303 | classes: 20
  dummy_prior            acc=0.362  top2=0.695  top3=0.812
  logistic_regression    acc=0.404  top2=0.695  top3=0.813
  random_forest          acc=0.457  top2=0.714  top3=0.827   <- escolhido (top-1)
  hist_gradient_boosting acc=0.443  top2=0.704  top3=0.819
  hist_gb_balanced       acc=0.153  bal_acc=0.163  top3=0.370
```

## Erros encontrados e correções feitas (nesta revisão)

- **Inconsistência 24 vs 20 classes.** A base tem 24 naturezas; o modelo usa 20
  após filtrar hora exata/coordenada válida e remover classes raras. Texto
  corrigido em README, proposta e apresentação para explicar isso.
- **Caminhos absolutos nos JSONs.** `model_metrics.json` e
  `clustering_metrics.json` gravavam `C:\GIT\...`. Adicionado `config.rel_to_root`
  e os módulos passaram a gravar caminhos relativos. JSONs regenerados.
- **Seleção do modelo por top-3.** Trocada para top-1 (`accuracy`), porque o
  top-3 é dominado pela base-rate. Justificativa no código e no README.
- **HDBSCAN sem fallback.** Import protegido por try/except; se indisponível, o
  pipeline avisa e segue com KMeans + DBSCAN.
- **`build_presentation` quebrava se faltasse figura.** Agora insere um aviso no
  slide em vez de abortar.
- **Tom dos textos.** README, proposta, slides e exemplos da URA reescritos em
  linguagem mais direta e acadêmica, sem frases promocionais.

## Comandos não executados nesta revisão (e por quê)

- `python run_all.py` (completo, com mapas/3D/clustering): rodamos o `--rapido`
  (dados + modelo) e regeramos clustering à parte. O caminho completo já tinha
  sido validado na entrega anterior (333s) e não houve mudança no código de
  mapas/3D, então não regeramos os HTMLs para não trocar os IDs de render sem
  necessidade.
- Re-execução dos notebooks: não foi preciso. O modelo é determinístico (mesma
  semente), os números não mudaram, e o que mudou em `model_metrics.json`
  (caminhos e critério de seleção) não aparece nas saídas dos notebooks.

## Ambiente
- Python 3.12, Windows. scikit-learn 1.8.0 (mesma versão dos `.joblib`).
