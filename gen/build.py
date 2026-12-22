"""Gera os SVGs do README do perfil, na linguagem do portfólio.

    python3 gen/build.py

Tudo sai em assets/, em duas versões (-dark e -light), escolhidas no README
por <picture> conforme o tema do GitHub. SVG animado com CSS e SMIL, sem
script (o GitHub não roda JS), com as fontes IBM Plex embutidas e recortadas
só pros caracteres usados.
"""

import base64
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

AQUI = Path(__file__).parent
SAIDA = AQUI.parent / "assets"
SAIDA.mkdir(exist_ok=True)

TEMAS = {
    "dark": {"ink": "#0f1112", "paper": "#fafaf8", "signal": "#02b388", "ink2": "#15181a"},
    "light": {"ink": "#f0eeed", "paper": "#2c3032", "signal": "#00785e", "ink2": "#e6e3e1"},
}
W = 880  # largura de tudo: a coluna do README no desktop

# ── fontes ──────────────────────────────────────────────────────


def fonte(arquivo, texto, familia, peso):
    f = TTFont(AQUI / "fonts" / arquivo)
    op = subset.Options()
    op.flavor = "woff2"
    op.layout_features = ["kern", "liga"]
    s = subset.Subsetter(op)
    s.populate(text=texto)
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'{familia}';font-weight:{peso};src:url(data:font/woff2;base64,{b64}) format('woff2')}}"


def textos_do(svg):
    # o que aparece em <text>/<tspan> (pra recortar a fonte só no necessário)
    # (em maiúscula também: o .anno usa text-transform)
    t = "".join(re.findall(r">([^<>]+)<", svg)) + " 0123456789"
    return t + t.upper()


def css_base(t, fontes):
    return f"""
{fontes}
.ink{{fill:{t['ink']}}}
.mono{{font-family:'Plex Mono',ui-monospace,monospace}}
.sans{{font-family:'Plex Sans',system-ui,sans-serif}}
.cond{{font-family:'Plex Cond','Plex Sans',sans-serif;font-weight:700}}
.anno{{font-family:'Plex Mono',ui-monospace,monospace;font-size:11px;letter-spacing:.14em;text-transform:uppercase}}
.p{{fill:{t['paper']}}}
.s{{fill:{t['signal']}}}
.blink{{animation:blink 1.2s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def svg(nome, w, h, corpo_por_tema, titulo, fontes_usadas):
    """corpo_por_tema(t) -> (defs_css, corpo). Escreve -dark e -light."""
    for tema, t in TEMAS.items():
        css, corpo = corpo_por_tema(t)
        bruto = corpo
        texto = textos_do(bruto)
        fontes = "".join(
            fonte(arq, texto, fam, peso)
            for arq, fam, peso in fontes_usadas
        )
        doc = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{titulo}">'
            f"<title>{titulo}</title><style>{css_base(t, fontes)}{css}</style>{corpo}</svg>"
        )
        (SAIDA / f"{nome}-{tema}.svg").write_text(doc)
        print(f"{nome}-{tema}.svg  {len(doc) / 1024:.0f} KB")


MONO = ("mono400.woff2", "Plex Mono", 400)
COND = ("cond700.woff2", "Plex Cond", 700)


def cantos(x, y, w, h, t, l=9, op=0.45):
    c = f'stroke="{t["paper"]}" stroke-opacity="{op}" fill="none" stroke-width="1"'
    return (
        f'<path {c} d="M{x} {y + l}V{y}H{x + l}M{x + w - l} {y}H{x + w}V{y + l}'
        f'M{x + w} {y + h - l}V{y + h}H{x + w - l}M{x + l} {y + h}H{x}V{y + h - l}"/>'
    )


def grade(t, id_, passo=12, op=0.09):
    return (
        f'<pattern id="{id_}" width="{passo}" height="{passo}" patternUnits="userSpaceOnUse">'
        f'<rect x="{passo / 2 - 0.6}" y="{passo / 2 - 0.6}" width="1.2" height="1.2" fill="{t["paper"]}" fill-opacity="{op}"/></pattern>'
    )


# ── o cartão: uma imagem só, e ela inteira é o link pro site ───
#
# O Mac pisca, o nome, quatro assuntos e o botão. Nada mais: o resto está no
# portfólio.

GOSTO = ["computer vision", "ai", "retro games", "recomps"]


def mac(t, x, y, p):
    """O Mac feliz do boot do site, em pixels de lado p."""
    r = lambda cx, cy, w, h, cor: f'<rect x="{x + cx * p}" y="{y + cy * p}" width="{w * p}" height="{h * p}" fill="{cor}"/>'
    c, i = t["paper"], t["ink"]
    return (
        f'<g shape-rendering="crispEdges">{r(2, 0, 20, 28, c)}{r(1, 2, 22, 24, c)}{r(4, 3, 16, 13, i)}'
        f'<g class="olhos">{r(8, 7, 2, 2, c)}{r(14, 7, 2, 2, c)}</g>'
        f'{r(8, 12, 1, 1, c)}{r(9, 13, 6, 1, c)}{r(15, 12, 1, 1, c)}{r(8, 21, 9, 2, i)}{r(4, 21, 2, 2, t["signal"])}</g>'
    )


def cartao():
    H = 380

    def corpo(t):
        css = """
.olhos{animation:pisca 5s steps(1) infinite}
@keyframes pisca{94%{opacity:0}97%{opacity:1}}
.seta{animation:seta 2.4s ease-in-out infinite}
@keyframes seta{50%{transform:translate(4px,-4px)}}
"""
        fs, x = 17, 48
        gosto = ""
        for g in GOSTO:
            gosto += f'<rect x="{x}" y="233" width="7" height="7" class="s"/><text x="{x + 16}" y="243" class="mono p" font-size="{fs}">{g}</text>'
            x += 16 + len(g) * fs * 0.6 + 28
        corpo = f"""
<defs>{grade(t, "g")}</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".14"/>
<text x="45" y="116" class="cond p" font-size="88" letter-spacing="-.5">FRANCISCO</text>
<text x="45" y="192" class="cond" font-size="88" letter-spacing="-.5" fill="none" stroke="{t['paper']}" stroke-width="1.4">BORBA</text>
{mac(t, 676, 48, 6)}
{gosto}
<rect x="48" y="284" width="{W - 96}" height="56" class="s"/>
<text x="70" y="318" class="mono" font-size="18" fill="{t['ink']}">see what I build</text>
<text x="{W - 70}" y="319" class="mono seta" font-size="22" fill="{t['ink']}" text-anchor="end">↗</text>
"""
        return css, corpo

    svg("card", W, H, corpo, "Francisco Borba, developer. Computer vision, AI, retro games and recomps. Open the portfolio.", [MONO, COND])


if __name__ == "__main__":
    for velho in SAIDA.glob("*.svg"):
        velho.unlink()
    cartao()
