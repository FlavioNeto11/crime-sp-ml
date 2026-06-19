#!/usr/bin/python3
#
# build_presentation.py: Gera a apresentação (.pptx) e um espelho em Markdown.
#
#   Os números vêm dos artefatos (reports/model_metrics.json,
#   reports/clustering_metrics.json) — nada de valor cravado no código. Se uma
#   figura esperada não existir, o slide recebe um aviso em vez de quebrar.
#
#   Saídas:
#     reports/apresentacao_crime_sp_ml.pptx
#     reports/apresentacao_crime_sp_ml.md

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

from config import REPORTS_DIR, FIGURES_DIR

NAVY = RGBColor(0x1A, 0x36, 0x5D)
GRAY = RGBColor(0x44, 0x44, 0x44)

# Quantas naturezas a base tem após a limpeza (alvo bruto). O modelo usa um
# subconjunto menor (n_classes no model_metrics.json) por causa dos filtros.
N_CLASSES_BASE = 24


def _load_context() -> dict:
    model = json.load(open(REPORTS_DIR / "model_metrics.json", encoding="utf-8"))
    clu = json.load(open(REPORTS_DIR / "clustering_metrics.json", encoding="utf-8"))
    best = model["melhor_modelo"]
    return {
        "model": model,
        "best": best,
        "m": model["modelos"][best],
        "base": model["modelos"]["dummy_prior"],
        "bal": model["modelos"].get("hist_gradient_boosting_balanced", {}),
        "clu": clu,
        "n_classes_modelo": model["n_classes"],
    }


# ---------------------------------------------------------------------------
# Helpers pptx
# ---------------------------------------------------------------------------
def _slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])  # blank


def _title(slide, text, top=0.4, size=30):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(top), Inches(12.3), Inches(1.0))
    p = box.text_frame.paragraphs[0]
    box.text_frame.word_wrap = True
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = NAVY


def _bullets(slide, items, left=0.6, top=1.5, width=12.0, height=5.5, size=18):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        txt, lvl = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ("• " if lvl == 0 else "– ") + txt
        p.level = lvl
        p.font.size = Pt(size - 2 * lvl)
        p.font.color.rgb = GRAY
        p.space_after = Pt(6)


def _image(slide, path, left, top, width=None, height=None):
    """Insere a figura; se não existir, escreve um aviso no lugar (não quebra)."""
    path = Path(path)
    if not path.exists():
        box = slide.shapes.add_textbox(Inches(left), Inches(top),
                                       Inches(width or 5), Inches(0.8))
        p = box.text_frame.paragraphs[0]
        p.text = f"[figura ausente: {path.name} — rode run_all.py]"
        p.font.size = Pt(12)
        p.font.color.rgb = GRAY
        return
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
    m, base, bal, clu = ctx["m"], ctx["base"], ctx["bal"], ctx["clu"]
    ncm = ctx["n_classes_modelo"]

    def pc(x):
        return f"{x*100:.1f}%"
    ganho = (m["accuracy"] - base["accuracy"]) * 100

    # 1 — Título
    s = _slide(prs)
    _title(s, "Análise espaço-temporal de crimes em São Paulo", top=2.3, size=34)
    box = s.shapes.add_textbox(Inches(0.5), Inches(3.6), Inches(12.3), Inches(2))
    tf = box.text_frame; tf.word_wrap = True
    tf.paragraphs[0].text = ("Localização e horário ajudam a ordenar os tipos de "
                             "ocorrência? Mapas, clusterização e um protótipo de URA do 190.")
    tf.paragraphs[0].font.size = Pt(20); tf.paragraphs[0].font.color.rgb = GRAY
    p = tf.add_paragraph(); p.text = "Dados SSP/SP · município de São Paulo · 2022–2026"
    p.font.size = Pt(14); p.font.color.rgb = GRAY

    # 2 — Pergunta do trabalho
    s = _slide(prs); _title(s, "Pergunta do trabalho")
    _bullets(s, [
        "Um mapa só com latitude/longitude destaca as áreas de maior circulação "
        "(Centro, Av. Paulista) para quase todo tipo de crime.",
        "Isso mede onde há mais registro e movimento — não o risco de quem mora ali.",
        "Pergunta: incluir o horário ajuda a separar melhor os tipos de ocorrência "
        "e a ordenar opções de um atendimento?",
    ])

    # 3 — Dados e filtros
    s = _slide(prs); _title(s, "Dados e filtros")
    _bullets(s, [
        "SSP/SP, município de São Paulo, 2022–2026 (corte em 29/04/2026).",
        "2,08 milhões de ocorrências; 24 naturezas após a limpeza.",
        "Coordenadas inválidas (lat/long = 0 ou fora da cidade) descartadas (~195 mil).",
        f"Modelo usa só registros com hora exata e {ncm} classes (ver slide de "
        "resultados).",
        "Desbalanceamento forte: Furto + Roubo somam ~75% das ocorrências.",
    ])

    # 4 — Preparação das variáveis
    s = _slide(prs); _title(s, "Preparação das variáveis")
    _bullets(s, [
        "Entrada do modelo: latitude, longitude e hora.",
        "Hora vira seno e cosseno, para 23h e 0h ficarem próximas.",
        "O tipo de crime é o alvo — nunca entra como entrada (seria vazamento).",
        "Período textual (manhã/tarde/noite) só é usado na exploração, não no modelo.",
    ])

    # 5 — Mapa sem tempo
    s = _slide(prs); _title(s, "Mapa sem o horário")
    _image(s, FIGURES_DIR / "eda_densidade_hexbin.png", left=0.6, top=1.5, height=5.4)
    _bullets(s, [
        "Concentração no Centro e na região da Paulista.",
        "Tirando a Paulista, outras manchas continuam (corredores, terminais).",
        "Lê concentração de registros e circulação — não risco por morador.",
    ], left=7.0, top=1.9, width=6.0, size=16)

    # 6 — Mapa com tempo
    s = _slide(prs); _title(s, "Mapa com o horário")
    _image(s, FIGURES_DIR / "eda_heatmap_hora_x_crime.png", left=0.6, top=1.6, width=7.6)
    _bullets(s, [
        "Cada tipo tem um horário típico:",
        ("roubo de carga concentra de dia; roubo de veículo, à noite.", 1),
        "Observado nos dados. Não afirma causa — só descreve o padrão.",
    ], left=8.4, top=1.9, width=4.6, size=15)

    # 7 — Visualização 3D
    s = _slide(prs); _title(s, "Visualização 3D")
    _bullets(s, [
        "Eixos: longitude, latitude e hora; cor = tipo de crime.",
        "Serve para olhar espaço e tempo ao mesmo tempo.",
        "É apoio visual para gerar hipóteses, não uma métrica.",
        "Arquivo: reports/figures/crimes_3d_long_lat_tempo.html",
    ])

    # 8 — Clusterização
    s = _slide(prs); _title(s, "Clusterização")
    _image(s, FIGURES_DIR / "silhouette_kmeans.png", left=0.6, top=1.6, width=7.3)
    _bullets(s, [
        "KMeans sobre latitude, longitude e hora (seno/cosseno).",
        f"k = {clu['k_escolhido']}; silhouette ≈ {clu['silhouette_k']:.2f}.",
        "Silhouette baixo: grupos pouco separados.",
        "DBSCAN/HDBSCAN muito sensíveis ao parâmetro; sem partição estável.",
    ], left=8.2, top=1.9, width=4.8, size=15)

    # 9 — O que os clusters sugerem
    s = _slide(prs); _title(s, "O que os clusters sugerem (hipótese)")
    _bullets(s, [
        "Tratamos os clusters como exploração, não prova.",
        "A região central aparece dividida em grupos que mudam pelo horário.",
        "Furto e Roubo dominam todos os grupos — efeito do desbalanceamento.",
        "Sinaliza que o horário separa pontos que a localização sozinha junta.",
    ])

    # 10 — Modelo preditivo
    s = _slide(prs); _title(s, "Modelo preditivo")
    _bullets(s, [
        "Entrada: latitude, longitude, hora → probabilidade de cada tipo.",
        f"{ncm} classes (após os filtros de modelagem); split estratificado.",
        f"Comparados: Dummy (base-rate), LogReg, RandomForest, HistGB. Vencedor: {ctx['best']}.",
        "Escolha pelo acerto da 1ª opção (top-1), não pelo top-3 (ver resultados).",
    ])

    # 11 — Exemplo da URA
    from ura_ranking import predict_top_crimes
    casos = [("Av. Paulista, 19h", -23.5613, -46.6558, 19),
             ("Zona Leste, 8h", -23.5487, -46.4583, 8)]
    bs = ["Menu curto: até 2 tipos prováveis + falar com atendente (sempre presente)."]
    for nome, lat, lon, h in casos:
        top = predict_top_crimes(lat, lon, h, top_k=2)
        bs.append((f"{nome}: " + ", ".join(f"{r['crime']} ({pc(r['probabilidade'])})"
                                            for r in top), 1))
    bs.append("Ordena opções de menu. Não classifica a ocorrência nem decide o despacho.")
    s = _slide(prs); _title(s, "Exemplo da URA do 190")
    _bullets(s, bs)

    # 12 — Resultados do modelo
    s = _slide(prs); _title(s, "Resultados do modelo")
    _image(s, FIGURES_DIR / "confusion_matrix.png", left=0.6, top=1.5, height=5.6)
    _bullets(s, [
        f"Top-1: {pc(m['accuracy'])} (base-rate {pc(base['accuracy'])}; +{ganho:.1f} pp).",
        f"Top-3: {pc(m['top3_accuracy'])}, quase igual ao baseline ({pc(base['top3_accuracy'])}) "
        "— mérito da distribuição, não do modelo.",
        f"Balanced accuracy {m['balanced_accuracy']:.3f} e macro-F1 {m['f1_macro']:.3f}: baixos.",
        "Melhora o top-1 sobre a base-rate, mas concentra as previsões nas classes "
        "mais frequentes — pouca leitura para crimes raros.",
    ], left=7.0, top=1.8, width=6.0, size=14)

    # 13 — Limitações e ética
    s = _slide(prs); _title(s, "Limitações e ética")
    _bullets(s, [
        "Não distingue bem crimes raros (macro-F1 baixo).",
        "Mapas refletem registro e circulação, não risco individual.",
        "Dados históricos podem carregar viés de notificação e de policiamento.",
        "Protótipo de ordenação de menu: não decide policiamento; atendente sempre disponível.",
    ])

    # 14 — Conclusão
    s = _slide(prs); _title(s, "Conclusão")
    _bullets(s, [
        f"O horário ajuda: clusters mudam por hora e o top-1 sobe +{ganho:.1f} pp sobre a base-rate.",
        "Clustering serviu para levantar hipóteses, não para provar separação.",
        "O ganho real é modesto e está no top-1; o top-3 vem da distribuição.",
        "Próximos passos: variáveis de contexto, tratar desbalanceamento, validação temporal.",
    ])

    out = REPORTS_DIR / "apresentacao_crime_sp_ml.pptx"
    prs.save(str(out))
    return str(out)


def build_md(ctx: dict) -> str:
    m, base, bal, clu = ctx["m"], ctx["base"], ctx["bal"], ctx["clu"]
    ncm = ctx["n_classes_modelo"]
    def pc(x): return f"{x*100:.1f}%"
    ganho = (m["accuracy"] - base["accuracy"]) * 100
    md = f"""# Análise espaço-temporal de crimes em São Paulo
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
- Modelo usa só hora exata e {ncm} classes (ver resultados).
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
- KMeans sobre lat, lon e hora (seno/cosseno); k = {clu['k_escolhido']}.
- Silhouette ≈ {clu['silhouette_k']:.2f}: grupos pouco separados.
- DBSCAN/HDBSCAN sensíveis ao parâmetro; sem partição estável.

---
## 9. O que os clusters sugerem (hipótese)
- Exploração, não prova.
- A região central se divide em grupos que mudam pelo horário.
- Furto/Roubo dominam todos os grupos (desbalanceamento).

---
## 10. Modelo preditivo
- Entrada lat/long/hora → probabilidade por tipo; {ncm} classes; split estratificado.
- Comparados Dummy/LogReg/RF/HistGB; vencedor: **{ctx['best']}**.
- Escolha pelo top-1 (acerto da 1ª opção), não pelo top-3.

---
## 11. Exemplo da URA
- Menu curto: até 2 tipos + falar com atendente (sempre presente).
- Ordena opções; não classifica a ocorrência nem decide despacho.
- Ranking muda com local/horário (ver `reports/ura_examples.md`).

---
## 12. Resultados do modelo
- Top-1 **{pc(m['accuracy'])}** vs base-rate {pc(base['accuracy'])} (**+{ganho:.1f} pp**).
- Top-3 {pc(m['top3_accuracy'])} ≈ baseline {pc(base['top3_accuracy'])} → mérito da distribuição.
- Balanced acc {m['balanced_accuracy']:.3f} e macro-F1 {m['f1_macro']:.3f}: **baixos**.
- Melhora o top-1, mas concentra previsões nas classes frequentes; pouca leitura para crimes raros.

---
## 13. Limitações e ética
- Não distingue bem crimes raros.
- Mapas refletem registro/circulação, não risco real.
- Protótipo de ordenação; não decide policiamento; atendente sempre disponível.
- Possível viés histórico de notificação/policiamento.

---
## 14. Conclusão
- O horário ajuda: clusters mudam por hora; top-1 sobe +{ganho:.1f} pp sobre a base-rate.
- Clustering gera hipóteses, não prova.
- Ganho real é modesto e está no top-1; o top-3 vem da distribuição.
- Próximos: variáveis de contexto, desbalanceamento, validação temporal.
"""
    out = REPORTS_DIR / "apresentacao_crime_sp_ml.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    return str(out)


def main():
    ctx = _load_context()
    print("pptx ->", build_pptx(ctx))
    print("md   ->", build_md(ctx))


if __name__ == "__main__":
    main()
