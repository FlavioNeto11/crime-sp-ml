#!/usr/bin/python3
#
# build_presentation.py: Gera a apresentação do trabalho em .pptx (python-pptx)
#                        e um espelho em Markdown. Os números são lidos dos
#                        artefatos (model_metrics.json, clustering_metrics.json,
#                        cluster_summary.csv) para manter tudo reprodutível.
#
#   Saídas:
#     reports/apresentacao_crime_sp_ml.pptx
#     reports/apresentacao_crime_sp_ml.md

from __future__ import annotations

import json
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from config import REPORTS_DIR, FIGURES_DIR

NAVY = RGBColor(0x1A, 0x36, 0x5D)
GRAY = RGBColor(0x44, 0x44, 0x44)


def _load_context() -> dict:
    model = json.load(open(REPORTS_DIR / "model_metrics.json", encoding="utf-8"))
    clu = json.load(open(REPORTS_DIR / "clustering_metrics.json", encoding="utf-8"))
    summ = pd.read_csv(REPORTS_DIR / "cluster_summary.csv")
    best = model["melhor_modelo"]
    m = model["modelos"][best]
    base = model["modelos"]["dummy_prior"]
    bal = model["modelos"].get("hist_gradient_boosting_balanced", {})
    return {"model": model, "best": best, "m": m, "base": base, "bal": bal,
            "clu": clu, "summ": summ}


# ---------------------------------------------------------------------------
# Helpers pptx
# ---------------------------------------------------------------------------
def _title_only(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    return slide


def _add_title(slide, text, top=0.4, size=30):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(top), Inches(12.3), Inches(1.0))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = NAVY
    return slide


def _add_bullets(slide, bullets, left=0.6, top=1.5, width=12.0, height=5.5, size=18):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, (txt, lvl) in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ("• " if lvl == 0 else "– ") + txt
        p.level = lvl
        p.font.size = Pt(size - 2 * lvl)
        p.font.color.rgb = GRAY
        p.space_after = Pt(6)
    return slide


def _add_image(slide, path, left, top, width=None, height=None):
    kwargs = {}
    if width:
        kwargs["width"] = Inches(width)
    if height:
        kwargs["height"] = Inches(height)
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), **kwargs)


def build_pptx(ctx: dict) -> str:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    m, base, bal = ctx["m"], ctx["base"], ctx["bal"]
    clu, summ = ctx["clu"], ctx["summ"]

    def pct(x):
        return f"{x*100:.1f}%"

    # 1 — Título
    s = _title_only(prs)
    _add_title(s, "Análise espaço-temporal de crimes em São Paulo com ML", top=2.4, size=34)
    box = s.shapes.add_textbox(Inches(0.5), Inches(3.7), Inches(12.3), Inches(2.0))
    tf = box.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = ("Clusterização e modelo preditivo para ordenação inteligente de "
              "opções em URA de emergência (190)")
    p.font.size = Pt(20); p.font.color.rgb = GRAY
    p2 = tf.add_paragraph(); p2.text = "Dados SSP/SP · município de São Paulo · 2022–2026"
    p2.font.size = Pt(14); p2.font.color.rgb = GRAY

    # 2 — Problema
    s = _title_only(prs); _add_title(s, "Problema")
    _add_bullets(s, [
        ("Mapas só com latitude/longitude 'acendem' as mesmas áreas de alta "
         "circulação (Centro, Av. Paulista) — independentemente de tipo e hora.", 0),
        ("Essa visão mistura naturezas e horários muito diferentes num único calor "
         "visual e pode sugerir conclusões equivocadas.", 0),
        ("Pergunta-guia: o componente temporal (hora/período) acrescenta "
         "informação útil à leitura espacial das ocorrências?", 0),
    ])

    # 3 — Dados
    s = _title_only(prs); _add_title(s, "Dados")
    _add_bullets(s, [
        ("Fonte: Portal da Transparência da SSP/SP (2022–2026), município de SP.", 0),
        ("2.084.529 ocorrências após limpeza inicial (pipeline próprio).", 0),
        ("Campos centrais: NATUREZA_APURADA (alvo), LATITUDE/LONGITUDE, "
         "HORA_OCORRENCIA_BO, DESCR_PERIODO.", 0),
        ("Alvo com 24 classes — fortemente desbalanceado (Furto/Roubo ≈ 75%).", 0),
    ])
    _add_image(s, FIGURES_DIR / "eda_top15_crimes.png", left=7.6, top=1.6, width=5.4)

    # 4 — Preparação
    s = _title_only(prs); _add_title(s, "Preparação dos dados")
    _add_bullets(s, [
        ("Coordenadas: filtro por bounding box do município (descarte de ~195k "
         "lat/long inválidas = 0 ou fora da cidade).", 0),
        ("Hora: parsing para hora inteira; período textual normalizado (mojibake + "
         "caixa mista) para {madrugada, manhã, tarde, noite, indeterminado}.", 0),
        ("Features de tempo: período, hora normalizada e codificação cíclica "
         "sin/cos (aproxima 23h de 0h).", 0),
        ("Duas trilhas: modelo usa só HORA EXATA (sem vazamento); EDA/clustering "
         "podem usar hora aproximada por período (sinalizada).", 0),
    ])

    # 5 — Mapa sem tempo
    s = _title_only(prs); _add_title(s, "Mapa sem critério de tempo")
    _add_image(s, FIGURES_DIR / "eda_densidade_hexbin.png", left=0.6, top=1.5, height=5.4)
    _add_bullets(s, [
        ("A densidade se concentra no Centro/Paulista — efeito de alta circulação.", 0),
        ("Sozinho, não basta para decisão: excluindo a Paulista, outras manchas "
         "(corredores, terminais) seguem visíveis.", 0),
        ("Mapas interativos: reports/maps/mapa_crimes_*sem_tempo*.html", 0),
    ], left=7.0, top=1.8, width=6.0, size=16)

    # 6 — Mapa com tempo
    s = _title_only(prs); _add_title(s, "Mapa com critério de tempo")
    _add_image(s, FIGURES_DIR / "eda_heatmap_hora_x_crime.png", left=0.6, top=1.6, width=7.6)
    _add_bullets(s, [
        ("Cada tipo de crime tem sua própria assinatura horária:", 0),
        ("Roubo de carga ~9–12h; roubo de veículo ~19–22h; drogas no período "
         "diurno.", 1),
        ("Mapas por período/hora (HeatMapWithTime) mostram as manchas se "
         "deslocando — linguagem de hipótese.", 0),
    ], left=8.4, top=1.8, width=4.6, size=15)

    # 7 — 3D
    s = _title_only(prs); _add_title(s, "Visualização 3D")
    _add_bullets(s, [
        ("Eixos: X = longitude, Y = latitude, Z = hora (normalizados); cor = tipo "
         "de crime.", 0),
        ("Permite enxergar simultaneamente espaço, tempo e tipo.", 0),
        ("É ferramenta de intuição — não substitui métricas.", 0),
        ("Arquivo: reports/figures/crimes_3d_long_lat_tempo.html", 0),
    ])

    # 8 — Clusterização
    s = _title_only(prs); _add_title(s, "Clusterização")
    _add_image(s, FIGURES_DIR / "silhouette_kmeans.png", left=0.6, top=1.6, width=7.3)
    _add_bullets(s, [
        (f"Features: lat, lon, hora_sin, hora_cos. KMeans k={clu['k_escolhido']}.", 0),
        (f"Silhouette ≈ {clu['silhouette_k']:.2f} (clusters sobrepostos).", 0),
        ("DBSCAN/HDBSCAN instáveis (1 cluster ou 56–80% ruído).", 0),
        ("Localização sozinha separa pouco.", 0),
    ], left=8.2, top=1.8, width=4.8, size=15)

    # 9 — Hipóteses
    central = summ[summ["lon_centro"] < -46.6].sort_values("n", ascending=False).head(4)
    s = _title_only(prs); _add_title(s, "Hipóteses encontradas (com cautela)")
    _add_bullets(s, [
        ("A região central se divide em clusters que diferem essencialmente pelo "
         "HORÁRIO (madrugada/manhã/tarde/noite) — indício de que o tempo carrega "
         "informação além da localização.", 0),
        ("Furto/Roubo dominam todos os clusters: classes muito frequentes dominam "
         "a análise não supervisionada sem balanceamento.", 0),
        ("Certos crimes têm assinatura mais diurna (roubo de carga) ou noturna "
         "(roubo de veículo) — há indícios, não causalidade.", 0),
    ])

    # 10 — Modelo
    s = _title_only(prs); _add_title(s, "Modelo preditivo para a URA")
    _add_bullets(s, [
        ("Entrada: latitude, longitude, hora → probabilidade de cada tipo de crime.", 0),
        (f"Melhor modelo: {ctx['best']} (Pipeline scaler + classificador).", 0),
        ("Comparados: baseline (Dummy/LogReg), RandomForest, HistGradientBoosting.", 0),
        ("Split estratificado, random_state fixo; alvo nunca entra como feature.", 0),
        (f"Top-1 {pct(m['accuracy'])} vs base-rate {pct(base['accuracy'])} "
         f"(+{(m['accuracy']-base['accuracy'])*100:.1f} pp).", 0),
    ])

    # 11 — URA 190
    from ura_ranking import predict_top_crimes, gerar_opcoes_ura
    casos = [("Av. Paulista, 19h", -23.5613, -46.6558, 19),
             ("Zona Leste, 8h", -23.5487, -46.4583, 8)]
    bullets = [("Saída prática: menu curto (no máx. 2 crimes) + falar com atendente.", 0)]
    for nome, lat, lon, h in casos:
        top = predict_top_crimes(lat, lon, h, top_k=2)
        cr = ", ".join(f"{r['crime']} ({pct(r['probabilidade'])})" for r in top)
        bullets.append((f"{nome}: {cr}", 1))
    bullets.append(("Ex.: \"190. Selecione: 1. Roubo. 2. Furto. 3. Falar com "
                    "atendente.\"", 0))
    s = _title_only(prs); _add_title(s, "Exemplo: URA do 190")
    _add_bullets(s, bullets)

    # 12 — Resultados
    s = _title_only(prs); _add_title(s, "Resultados")
    _add_image(s, FIGURES_DIR / "confusion_matrix.png", left=0.6, top=1.5, height=5.6)
    _add_bullets(s, [
        (f"Top-1: {pct(m['accuracy'])} | Top-2: {pct(m['top2_accuracy'])} | "
         f"Top-3: {pct(m['top3_accuracy'])}", 0),
        (f"Balanced acc: {m['balanced_accuracy']:.3f} | Macro-F1: {m['f1_macro']:.3f}", 0),
        ("Matriz de confusão: previsões colapsam em Furto/Roubo — efeito do "
         "desbalanceamento.", 0),
        (f"Variante balanceada: bal-acc {bal.get('balanced_accuracy',0):.3f} mas "
         f"top-1 cai p/ {pct(bal.get('accuracy',0))} (trade-off).", 0),
    ], left=7.0, top=1.8, width=6.0, size=15)

    # 13 — Ética e limitações
    s = _title_only(prs); _add_title(s, "Ética e limitações")
    _add_bullets(s, [
        ("Protótipo acadêmico de ORDENAÇÃO de opções — não decide, não direciona "
         "policiamento, não substitui o atendente humano.", 0),
        ("Risco de viés: dados históricos refletem subnotificação e padrões de "
         "registro/policiamento.", 0),
        ("Macro-F1 baixo: o modelo não distingue bem crimes raros.", 0),
        ("Sem causalidade: achados são hipóteses ('há indícios', 'sugere').", 0),
    ])

    # 14 — Conclusão
    s = _title_only(prs); _add_title(s, "Conclusão")
    _add_bullets(s, [
        ("O tempo melhora a leitura espacial: clusters centrais se separam por "
         f"horário e o top-1 do modelo sobe +{(m['accuracy']-base['accuracy'])*100:.1f} pp "
         "sobre a base-rate.", 0),
        ("Clustering ajuda a gerar hipóteses, mas localização sozinha separa pouco "
         "(silhouette ≈ 0,3).", 0),
        ("A classificação pode ordenar as opções da URA por local/horário — com "
         "ressalvas éticas e de desbalanceamento.", 0),
        ("Próximos passos: variáveis contextuais, tratamento de desbalanceamento, "
         "validação temporal.", 0),
    ])

    out = REPORTS_DIR / "apresentacao_crime_sp_ml.pptx"
    prs.save(str(out))
    return str(out)


def build_md(ctx: dict) -> str:
    """Espelho da apresentação em Markdown (slides separados por ---)."""
    m, base, bal, clu = ctx["m"], ctx["base"], ctx["bal"], ctx["clu"]
    def pct(x): return f"{x*100:.1f}%"
    md = f"""# Análise espaço-temporal de crimes em São Paulo com ML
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
- KMeans k={clu['k_escolhido']}, silhouette ≈ {clu['silhouette_k']:.2f} (clusters sobrepostos).
- DBSCAN/HDBSCAN instáveis (1 cluster ou 56–80% ruído).
- Localização sozinha separa pouco.

---
## 9. Hipóteses (com cautela)
- A região central se divide em clusters que diferem essencialmente pelo **horário**.
- Furto/Roubo dominam todos os clusters (desbalanceamento).
- Assinaturas diurnas/noturnas por tipo — indícios, não causalidade.

---
## 10. Modelo preditivo
- Entrada lat/long/hora → probabilidade por crime; melhor: **{ctx['best']}**.
- Baseline (Dummy/LogReg) vs RandomForest vs HistGB; split estratificado.
- Top-1 **{pct(m['accuracy'])}** vs base-rate {pct(base['accuracy'])} (+{(m['accuracy']-base['accuracy'])*100:.1f} pp).

---
## 11. Exemplo URA 190
- Menu curto: no máx. 2 crimes + falar com atendente.
- "190. Selecione: 1. Roubo. 2. Furto. 3. Falar com atendente."
- O ranking muda por local/horário (ver `reports/ura_examples.md`).

---
## 12. Resultados
- Top-1 {pct(m['accuracy'])} | Top-2 {pct(m['top2_accuracy'])} | Top-3 {pct(m['top3_accuracy'])}.
- Balanced acc {m['balanced_accuracy']:.3f} | Macro-F1 {m['f1_macro']:.3f}.
- Matriz de confusão colapsa em Furto/Roubo (desbalanceamento). Variante balanceada: bal-acc {bal.get('balanced_accuracy',0):.3f}, top-1 {pct(bal.get('accuracy',0))}.

---
## 13. Ética e limitações
- Ordena opções; não decide, não substitui o atendente.
- Viés de dados históricos; macro-F1 baixo (crimes raros); sem causalidade.

---
## 14. Conclusão
- O tempo melhora a leitura espacial (clusters por horário; +{(m['accuracy']-base['accuracy'])*100:.1f} pp no top-1).
- Clustering gera hipóteses, mas localização sozinha separa pouco.
- Classificação ordena opções da URA por local/horário — com ressalvas.
"""
    out = REPORTS_DIR / "apresentacao_crime_sp_ml.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    return str(out)


def main():
    ctx = _load_context()
    pptx = build_pptx(ctx)
    md = build_md(ctx)
    print("pptx ->", pptx)
    print("md   ->", md)


if __name__ == "__main__":
    main()
