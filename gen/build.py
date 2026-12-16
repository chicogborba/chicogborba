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


# ── hero: nome e uma frase digitando ───────────────────────────

FRASES = [
    "explore --everything",
    "rust, gpus, shaders, 3d on the web",
    "computer vision on the edge",
    "esp32 firmware + models on the board",
]
POR = 4.2  # segundos por frase


def digitacao(t, x0, y, fs):
    """Frases que se digitam e se apagam em ciclo (SMIL discreto)."""
    cw = fs * 0.6  # Plex Mono: 600/1000 por caractere
    total = POR * len(FRASES)
    defs, textos = [], []
    kt_c, x_c = [], []
    for i, fr in enumerate(FRASES):
        ini = i * POR / total
        fim = (i + 1) * POR / total - 0.0001
        kts, vs = (["0"], ["0"]) if ini == 0 else (["0", f"{ini:.4f}"], ["0", "0"])
        kt_c.append(f"{ini:.4f}")
        x_c.append(f"{x0:.1f}")
        for k in range(1, len(fr) + 1):
            tk = f"{ini + k * 0.045 / total:.4f}"
            kts.append(tk)
            vs.append(f"{k * cw:.1f}")
            kt_c.append(tk)
            x_c.append(f"{x0 + k * cw:.1f}")
        kts.append(f"{fim:.4f}")
        vs.append("0")
        if fim < 1:
            kts.append("1")
            vs.append("0")
        defs.append(
            f'<clipPath id="c{i}"><rect x="{x0}" y="{y - fs - 2}" height="{fs + 8}" width="0">'
            f'<animate attributeName="width" values="{";".join(vs)}" keyTimes="{";".join(kts)}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>'
        )
        textos.append(f'<text x="{x0}" y="{y}" class="mono p" font-size="{fs}" clip-path="url(#c{i})">{fr}</text>')
    kt_c[0] = "0"
    cursor = (
        f'<rect x="{x0}" y="{y - fs + 1}" width="{cw:.1f}" height="{fs + 2}" class="s blink">'
        f'<animate attributeName="x" values="{";".join(x_c)}" keyTimes="{";".join(kt_c)}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect>'
    )
    return "".join(defs), "".join(textos) + cursor


def hero():
    H = 300

    def corpo(t):
        fs = 15
        defs, linha = digitacao(t, 40 + fs * 0.6 * 2, 228, fs)
        css = """
.sobe{animation:sobe 1s cubic-bezier(.2,.7,.1,1) both}
.sobe2{animation-delay:.12s}
@keyframes sobe{from{transform:translateY(100px)}}
.aparece{animation:aparece .8s ease-out .5s both}
@keyframes aparece{from{opacity:0}}
.risca{stroke-dasharray:800;animation:risca 1.4s cubic-bezier(.65,0,.2,1) .2s both}
@keyframes risca{from{stroke-dashoffset:800}}
"""
        corpo = f"""
<defs>{grade(t, "g")}<clipPath id="nome"><rect x="0" y="70" width="{W}" height="110"/></clipPath>{defs}</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
{cantos(14, 14, W - 28, H - 28, t)}
<rect x="40" y="37" width="7" height="7" class="s"/>
<text x="56" y="45" class="anno p" fill-opacity=".6">~/francisco-borba</text>
<text x="{W - 40}" y="45" class="anno p" fill-opacity=".45" text-anchor="end">porto alegre, br · remote</text>
<g clip-path="url(#nome)">
<text x="37" y="166" class="cond p sobe" font-size="92" letter-spacing="-.5">FRANCISCO <tspan fill="none" stroke="{t['paper']}" stroke-width="1.3">BORBA</tspan></text>
</g>
<path d="M40 186H{W - 40}" stroke="{t['signal']}" stroke-opacity=".8" class="risca"/>
<g class="aparece">
<text x="40" y="228" class="mono s" font-size="{fs}">$</text>
{linha}
<rect x="40" y="250" width="8" height="8" class="s blink"/>
<text x="56" y="258" class="anno p" fill-opacity=".75">open to talk</text>
<text x="{W - 40}" y="258" class="anno p" fill-opacity=".45" text-anchor="end">software engineer · computer vision · embedded</text>
</g>
"""
        return css, corpo

    svg("hero", W, H, corpo, "Francisco Borba, software engineer: computer vision and embedded", [MONO, COND])


# ── o convite: um botão só, largo ──────────────────────────────


def convite():
    H = 76

    def corpo(t):
        css = """
.seta{animation:seta 2.4s ease-in-out infinite}
@keyframes seta{50%{transform:translate(4px,-4px)}}
.brilho{animation:brilho 3.6s ease-in-out infinite}
@keyframes brilho{0%{transform:translateX(-200px)}60%,100%{transform:translateX(1100px)}}
"""
        corpo = f"""
<defs><linearGradient id="b" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="k"><rect width="{W}" height="{H}"/></clipPath></defs>
<rect width="{W}" height="{H}" fill="{t['signal']}"/>
<g clip-path="url(#k)"><rect class="brilho" x="0" y="0" width="160" height="{H}" fill="url(#b)" transform="skewX(-20)"/></g>
<text x="32" y="{H / 2 + 5}" class="anno" font-size="14" fill="{t['ink']}">open the portfolio</text>
<text x="{W - 74}" y="{H / 2 + 4}" class="anno" font-size="11" fill="{t['ink']}" fill-opacity=".6" text-anchor="end">projects · timeline · contact</text>
<text x="{W - 32}" y="{H / 2 + 8}" class="mono seta" font-size="22" fill="{t['ink']}" text-anchor="end">↗</text>
"""
        return css, corpo

    svg("cta", W, H, corpo, "Open the portfolio", [MONO])


if __name__ == "__main__":
    for velho in SAIDA.glob("*.svg"):
        velho.unlink()
    hero()
    convite()
