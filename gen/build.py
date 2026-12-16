"""Gera os SVGs do README do perfil, na linguagem do portfólio.

    python3 gen/build.py

Tudo sai em assets/, em duas versões (-dark e -light), escolhidas no README
por <picture> conforme o tema do GitHub. SVG animado com CSS e SMIL, sem
script (o GitHub não roda JS), com as fontes IBM Plex embutidas e recortadas
só pros caracteres usados.
"""

import base64
import io
import math
import re
import struct
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

from mac import quadros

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
MONO5 = ("mono500.woff2", "Plex Mono", 500)
SANS = ("sans.woff2", "Plex Sans", 400)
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


# ── hero: nome, frase digitando e o Mac girando ─────────────────

FRASES = [
    "explore --everything",
    "rust, gpus, shaders, 3d on the web",
    "computer vision on the edge",
    "esp32 firmware + models on the board",
    "ship it, then make it faster",
]
N_QUADROS = 60
SEG_VOLTA = 10


def hero():
    H = 440
    px, py, pw, ph = 520, 72, 320, 324  # painel do Mac
    tam = 300
    qs, caixas = quadros(str(AQUI / "mac.glb"), n=N_QUADROS, larg=tam, alt=tam, pitch=-0.34)
    ox, oy = px + (pw - tam) / 2, py + (ph - tam) / 2 - 4

    def corpo(t):
        dur = SEG_VOLTA
        # cada quadro é um path; um só aparece por vez (display discreto)
        frames = []
        for i, (linhas, rosto) in enumerate(qs):
            kt = f"0;{i / N_QUADROS:.4f};{(i + 1) / N_QUADROS:.4f}"
            vals = "none;inline;none" if i else "inline;none"
            kt = kt if i else f"0;{1 / N_QUADROS:.4f}"
            anim = f'<animate attributeName="display" values="{vals}" keyTimes="{kt}" dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'
            frames.append(
                f'<g display="{"inline" if i == 0 else "none"}">{anim}'
                f'<path d="{linhas}" transform="scale(.5)" stroke="{t["paper"]}" stroke-opacity=".82" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
                + (f'<path d="{rosto}" fill="{t["signal"]}"/>' if rosto else "")
                + "</g>"
            )
        # a caixa de detecção acompanha o Mac quadro a quadro
        def lista(f):
            return ";".join(f(c) for c in caixas)

        pad = 8
        bx = lista(lambda c: f"{c[0] - pad:.0f}")
        by = lista(lambda c: f"{c[1] - pad:.0f}")
        bw = lista(lambda c: f"{c[2] - c[0] + 2 * pad:.0f}")
        bh = lista(lambda c: f"{c[3] - c[1] + 2 * pad:.0f}")
        ly = lista(lambda c: f"{c[1] - pad - 18:.0f}")
        an = lambda attr, v: f'<animate attributeName="{attr}" values="{v}" dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'
        c0 = caixas[0]
        caixa = (
            f'<g transform="translate({ox} {oy})">'
            f'<rect x="{c0[0] - pad:.0f}" y="{c0[1] - pad:.0f}" width="{c0[2] - c0[0] + 2 * pad:.0f}" height="{c0[3] - c0[1] + 2 * pad:.0f}" fill="none" stroke="{t["signal"]}" stroke-width="1.2" stroke-dasharray="6 4">'
            f"{an('x', bx)}{an('y', by)}{an('width', bw)}{an('height', bh)}</rect>"
            f'<rect x="{c0[0] - pad:.0f}" y="{c0[1] - pad - 18:.0f}" width="116" height="16" fill="{t["signal"]}">{an("x", bx)}{an("y", ly)}</rect>'
            f'<text x="{c0[0] - pad + 6:.0f}" y="{c0[1] - pad - 6:.0f}" class="mono" font-size="10" letter-spacing=".08em" fill="{t["ink"]}">macintosh · 0.98'
            f'{an("x", lista(lambda c: f"{c[0] - pad + 6:.0f}"))}{an("y", lista(lambda c: f"{c[1] - pad - 6:.0f}"))}</text>'
            "</g>"
        )

        # frases digitando: cada uma tem sua janela no ciclo
        por = 4.2
        total = por * len(FRASES)
        fs = 15
        cw = fs * 0.6
        tx0 = 40 + cw * 2
        digita = []
        for i, fr in enumerate(FRASES):
            ini = i * por / total
            n = len(fr)
            # largura em degraus: um caractere a cada 45ms, segura, apaga de uma vez
            kts, vs, cx = ["0"], ["0"], [f"{tx0:.1f}"]
            if ini > 0:
                kts.append(f"{ini:.4f}")
                vs.append("0")
                cx.append(f"{tx0:.1f}")
            for k in range(1, n + 1):
                tk = ini + (k * 0.045) / total
                kts.append(f"{tk:.4f}")
                vs.append(f"{k * cw:.1f}")
                cx.append(f"{tx0 + k * cw:.1f}")
            fim = (i + 1) * por / total - 0.0001
            kts.append(f"{fim:.4f}")
            vs.append("0")
            cx.append(f"{tx0:.1f}")
            if fim < 1:
                kts.append("1")
                vs.append("0")
                cx.append(f"{tx0:.1f}")
            kt = ";".join(kts)
            digita.append(
                f'<clipPath id="c{i}"><rect x="{tx0}" y="316" height="26" width="0">'
                f'<animate attributeName="width" values="{";".join(vs)}" keyTimes="{kt}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>'
                f'<text x="{tx0}" y="334" class="mono p" font-size="{fs}" clip-path="url(#c{i})">{fr}</text>'
            )
            if i == 0:
                cursor_x = (cx, kt)
        # cursor: anda junto com a frase atual (uma animação por frase, em sequência)
        cursores = []
        for i, fr in enumerate(FRASES):
            ini = i * por / total
            fim = (i + 1) * por / total
            n = len(fr)
            kts, xs = [], []
            kts.append("0")
            xs.append(f"{tx0:.1f}")
            for k in range(1, n + 1):
                kts.append(f"{ini + k * 0.045 / total:.4f}")
                xs.append(f"{tx0 + k * cw:.1f}")
            cursores.append((ini, fim, kts, xs))
        # junta tudo num só valor de x ao longo do ciclo
        kt_all, x_all = [], []
        for ini, fim, kts, xs in cursores:
            kt_all.append(f"{ini:.4f}")
            x_all.append(f"{tx0:.1f}")
            for k, x in zip(kts[1:], xs[1:]):
                kt_all.append(k)
                x_all.append(x)
        kt_all[0] = "0"
        cursor = (
            f'<rect x="{tx0}" y="320" width="{cw:.1f}" height="17" class="s blink">'
            f'<animate attributeName="x" values="{";".join(x_all)}" keyTimes="{";".join(kt_all)}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect>'
        )

        css = f"""
.sobe{{animation:sobe 1s cubic-bezier(.2,.7,.1,1) both}}
.sobe2{{animation-delay:.12s}}
.sobe3{{animation-delay:.3s}}
@keyframes sobe{{from{{transform:translateY(105px)}}}}
.aparece{{animation:aparece .8s ease-out .5s both}}
@keyframes aparece{{from{{opacity:0}}}}
.varre{{animation:varre 4.5s cubic-bezier(.45,0,.55,1) infinite}}
@keyframes varre{{0%{{transform:translateY(0);opacity:0}}10%{{opacity:1}}90%{{opacity:1}}100%{{transform:translateY({ph - 4}px);opacity:0}}}}
"""
        corpo = f"""
<defs>{grade(t, "g")}
<linearGradient id="vf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['signal']}" stop-opacity="0"/><stop offset="1" stop-color="{t['signal']}" stop-opacity=".22"/></linearGradient>
<clipPath id="nome"><rect x="0" y="96" width="{px - 20}" height="190"/></clipPath>
<clipPath id="painel"><rect x="{px}" y="{py}" width="{pw}" height="{ph}"/></clipPath>
{''.join(d for d in digita if d.startswith('<clipPath'))}
</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
<rect x="40" y="27" width="7" height="7" class="s"/>
<text x="56" y="35" class="anno p" fill-opacity=".6">~/francisco-borba</text>
<text x="{W - 40}" y="35" class="anno p" fill-opacity=".45" text-anchor="end">porto alegre, br · 30.03°s 51.23°w</text>
<path d="M40 50H{W - 40}" stroke="{t['paper']}" stroke-opacity=".12"/>
<g clip-path="url(#nome)">
<text x="36" y="178" class="cond p sobe" font-size="86" letter-spacing="-.5">FRANCISCO</text>
<text x="36" y="262" class="cond sobe sobe2" font-size="86" letter-spacing="-.5" fill="none" stroke="{t['paper']}" stroke-width="1.3">BORBA</text>
</g>
<text x="40" y="300" class="anno p aparece" fill-opacity=".7">software engineer · computer vision · embedded</text>
<g class="aparece">
<text x="40" y="334" class="mono s" font-size="15">$</text>
{''.join(re.sub(r'<clipPath.*?</clipPath>', '', d) for d in digita)}
{cursor}
</g>
<g class="aparece">
<rect x="40" y="368" width="168" height="28" fill="none" stroke="{t['paper']}" stroke-opacity=".25"/>
<rect x="53" y="378" width="8" height="8" class="s blink"/>
<text x="70" y="386" class="anno p" fill-opacity=".8">open to talk</text>
<text x="226" y="386" class="anno p" fill-opacity=".45">remote · pt / en</text>
</g>
<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="{t['ink']}"/>
<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#g)"/>
<rect x="{px + .5}" y="{py + .5}" width="{pw - 1}" height="{ph - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
{cantos(px, py, pw, ph, t)}
<g clip-path="url(#painel)">
<g transform="translate({ox} {oy})">{''.join(frames)}</g>
{caixa}
<g class="varre"><rect x="{px}" y="{py - 40}" width="{pw}" height="40" fill="url(#vf)"/><path d="M{px} {py}H{px + pw}" stroke="{t['signal']}" stroke-opacity=".7"/></g>
</g>
<text x="{px + 14}" y="{py + 22}" class="anno p" fill-opacity=".45">fig. 01 · mac.dwg</text>
<text x="{px + pw - 14}" y="{py + 22}" class="anno p" fill-opacity=".45" text-anchor="end">1:4</text>
<rect x="{px + 14}" y="{py + ph - 22}" width="7" height="7" class="s blink"/>
<text x="{px + 28}" y="{py + ph - 14}" class="anno p" fill-opacity=".45">live</text>
<text x="{px + pw - 14}" y="{py + ph - 14}" class="anno p" fill-opacity=".45" text-anchor="end">yaw 360°/{SEG_VOLTA}s</text>
"""
        return css, corpo

    svg("hero", W, H, corpo, "Francisco Borba, software engineer: computer vision and embedded", [MONO, COND])


# ── whoami: a ficha técnica ─────────────────────────────────────

FICHA = [
    ("name", "Francisco Borba"),
    ("role", "Software engineer. Computer vision, embedded, GPU."),
    ("now", "Running vision models on tiny boards: ESP32 firmware, edge ML."),
    ("before", "2 years shipping X-ray and port inspection software. Intern → partner."),
    ("into", "Rust, GPUs, shaders, 3D on the web, ML, weird hardware."),
    ("study", "Computer Science @ PUCRS. Thesis: switching off neurons in LLMs."),
    ("based", "Porto Alegre, Brazil · remote · PT / EN"),
]


def whoami():
    lh = 44
    topo = 74
    H = topo + lh * len(FICHA) + 30

    def corpo(t):
        linhas = []
        for i, (k, v) in enumerate(FICHA):
            y = topo + i * lh
            d = 0.25 + i * 0.09
            linhas.append(
                f'<g class="linha" style="animation-delay:{d:.2f}s">'
                f'<path d="M40 {y + lh - 14}H{W - 40}" stroke="{t["paper"]}" stroke-opacity=".1"/>'
                f'<text x="40" y="{y + 12}" class="anno s">{i + 1:02d}</text>'
                f'<text x="80" y="{y + 12}" class="anno p" fill-opacity=".5">{k}</text>'
                f'<text x="200" y="{y + 13}" class="sans p" font-size="16" fill-opacity=".9">{v}</text>'
                "</g>"
            )
        css = """
.linha{animation:linha .7s cubic-bezier(.2,.7,.1,1) both}
@keyframes linha{from{opacity:0;transform:translateX(-14px)}}
"""
        corpo = f"""
<defs>{grade(t, "g")}</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
{cantos(14, 14, W - 28, H - 28, t)}
<text x="40" y="44" class="anno p" fill-opacity=".85">// whoami</text>
<text x="{W - 40}" y="44" class="anno p" fill-opacity=".4" text-anchor="end">rev. 2026.12 · sheet 1 of 1</text>
<path d="M40 56H{W - 40}" stroke="{t['paper']}" stroke-opacity=".25"/>
{''.join(linhas)}
"""
        return css, corpo

    svg("whoami", W, H, corpo, "whoami: Francisco Borba, software engineer in Porto Alegre", [MONO, SANS])


# ── caixa de ferramentas ────────────────────────────────────────

FERRAMENTAS = [
    ("rust", "Rust"), ("cplusplus", "C / C++"), ("python", "Python"), ("typescript", "TypeScript"), ("go", "Go"),
    ("opencv", "OpenCV"), ("onnx", "ONNX"), ("pytorch", "PyTorch"), ("esp32", "ESP32"), ("linux", "Linux"),
    ("webgpu", "wgpu / WGSL"), ("webgl", "WebGL2"), ("threejs", "three.js"), ("react", "React"), ("docker", "Docker"),
]


def icones():
    src = (Path.home() / "Projects/portfolio/src/data/marcasTec.js").read_text()
    d = dict(re.findall(r'^\s*(\w+):\s*"([^"]+)"', src, re.M))
    for f in (AQUI / "icons").glob("*.svg"):
        d[f.stem] = re.search(r' d="([^"]+)"', f.read_text()).group(1)
    return d


def caixa_ferramentas():
    ic = icones()
    cols, cw, ch, gap = 5, 152, 48, 8
    x0, y0 = 40, 74
    H = y0 + 3 * (ch + gap) + 30

    def corpo(t):
        chips = []
        for i, (k, nome) in enumerate(FERRAMENTAS):
            c, r = i % cols, i // cols
            x, y = x0 + c * (cw + gap), y0 + r * (ch + gap)
            # a onda acende em diagonal
            d = (c + r) * 0.22
            chips.append(
                f'<g transform="translate({x} {y})">'
                f'<rect width="{cw}" height="{ch}" fill="{t["ink"]}" stroke="{t["paper"]}" stroke-opacity=".14"/>'
                f'<rect width="{cw}" height="{ch}" fill="none" stroke="{t["signal"]}" class="onda" style="animation-delay:{d:.2f}s"/>'
                f'<g transform="translate(16 {ch / 2 - 9}) scale(.75)" class="p" fill-opacity=".85"><path d="{ic[k]}"/></g>'
                f'<text x="46" y="{ch / 2 + 4.5}" class="mono p" font-size="13" fill-opacity=".85">{nome}</text>'
                "</g>"
            )
        css = """
.onda{opacity:0;animation:onda 6s ease-in-out infinite}
@keyframes onda{0%,100%{opacity:0}6%{opacity:1}22%{opacity:0}}
"""
        corpo = f"""
<defs>{grade(t, "g")}</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
<text x="40" y="44" class="anno p" fill-opacity=".85">// toolbox</text>
<text x="{W - 40}" y="44" class="anno p" fill-opacity=".4" text-anchor="end">what i reach for</text>
<path d="M40 56H{W - 40}" stroke="{t['paper']}" stroke-opacity=".25"/>
{''.join(chips)}
"""
        return css, corpo

    svg("toolbox", W, H, corpo, "Toolbox: Rust, C/C++, Python, TypeScript, Go, OpenCV, ONNX, PyTorch, ESP32, Linux, wgpu, WebGL2, three.js, React, Docker", [MONO])


# ── onde meu código roda ────────────────────────────────────────

LAT_N, LAT_S = 78, -56
LOCAIS = [
    ("Porto Alegre", -30.03, -51.23, True), ("Rio Grande", -32.03, -52.1, False), ("Uruguaiana", -29.75, -57.09, False),
    ("Foz do Iguaçu", -25.52, -54.59, False), ("Paranaguá", -25.52, -48.51, False), ("Navegantes", -26.9, -48.66, False),
    ("Santos", -23.96, -46.33, False), ("Rio de Janeiro", -22.9, -43.2, False), ("Vitória", -20.32, -40.29, False),
    ("Bahia", -12.97, -38.5, False), ("Piauí", -5.09, -42.8, False), ("Manaus", -3.1, -60, False),
    ("Ecuador", -2.19, -79.89, False), ("Egypt", 31.2, 29.9, False), ("Afghanistan", 34.5, 69.2, False),
]


def mapa():
    mw = W - 80
    mh = mw * (LAT_N - LAT_S) / 360
    x0, y0 = 40, 92
    H = int(y0 + mh + 64)
    b = (AQUI / "terra.bin").read_bytes()
    v = struct.unpack(f"<{len(b) // 2}h", b)
    pontos = [(v[i] / 100, v[i + 1] / 100) for i in range(0, len(v), 2)]
    X = lambda lon: x0 + (lon + 180) / 360 * mw
    Y = lambda lat: y0 + (LAT_N - lat) / (LAT_N - LAT_S) * mh
    lado = 2.0
    d = "".join(
        f"M{X(lon) - 1:.0f} {Y(lat) - 1:.0f}h2v2h-2z" for lat, lon in pontos if LAT_S <= lat <= LAT_N
    )

    def corpo(t):
        casa = next(l for l in LOCAIS if l[3])
        hx, hy = X(casa[2]), Y(casa[1])
        arcos, marcas = [], []
        for i, (nome, lat, lon, eh) in enumerate(LOCAIS):
            x, y = X(lon), Y(lat)
            atraso = (i * 0.37) % 2.4
            marcas.append(
                f'<rect x="{x - 2.5:.1f}" y="{y - 2.5:.1f}" width="5" height="5" class="s"/>'
                f'<rect x="{x - 2.5:.1f}" y="{y - 2.5:.1f}" width="5" height="5" fill="none" stroke="{t["signal"]}" class="anel" style="transform-origin:{x:.1f}px {y:.1f}px;animation-delay:{atraso:.2f}s"/>'
            )
            if not eh and nome in ("Ecuador", "Egypt", "Afghanistan"):
                mx, my = (hx + x) / 2, min(hy, y) - abs(x - hx) * 0.22
                arcos.append(
                    f'<path d="M{hx:.1f} {hy:.1f}Q{mx:.1f} {my:.1f} {x:.1f} {y:.1f}" fill="none" stroke="{t["signal"]}" stroke-opacity=".75" stroke-width="1.1" stroke-dasharray="4 5" class="arco"/>'
                )
                marcas.append(f'<text x="{x + 8:.1f}" y="{y - 6:.1f}" class="anno s" font-size="10">{nome}</text>')
        marcas.append(f'<rect x="{hx - 4.5:.1f}" y="{hy - 4.5:.1f}" width="9" height="9" class="s"/>')
        marcas.append(f'<text x="{hx + 10:.1f}" y="{hy + 16:.1f}" class="anno p" font-size="10" fill-opacity=".8">home · porto alegre</text>')
        css = """
.anel{animation:anel 2.4s cubic-bezier(.2,.7,.1,1) infinite}
@keyframes anel{from{transform:scale(1);opacity:.9}to{transform:scale(4.4);opacity:0}}
.arco{animation:arco 1.6s linear infinite}
@keyframes arco{to{stroke-dashoffset:-18}}
"""
        corpo = f"""
<defs>{grade(t, "g")}</defs>
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{t['paper']}" stroke-opacity=".12"/>
<text x="40" y="44" class="anno p" fill-opacity=".85">// where my code runs</text>
<text x="{W - 40}" y="44" class="anno p" fill-opacity=".4" text-anchor="end">x-ray &amp; port inspection · 24/7 · offline</text>
<path d="M40 56H{W - 40}" stroke="{t['paper']}" stroke-opacity=".25"/>
<path d="{d}" fill="{t['paper']}" fill-opacity=".3"/>
{''.join(arcos)}
{''.join(marcas)}
<path d="M40 {H - 44}H{W - 40}" stroke="{t['paper']}" stroke-opacity=".12"/>
<text x="40" y="{H - 20}" class="cond p" font-size="22">04 <tspan class="anno" font-size="11" fill-opacity=".5">countries</tspan></text>
<text x="200" y="{H - 20}" class="cond p" font-size="22">15 <tspan class="anno" font-size="11" fill-opacity=".5">sites</tspan></text>
<text x="330" y="{H - 20}" class="cond p" font-size="22">24/7 <tspan class="anno" font-size="11" fill-opacity=".5">no downtime</tspan></text>
<text x="{W - 40}" y="{H - 20}" class="anno p" fill-opacity=".35" text-anchor="end">fig. 02 · world.dwg</text>
"""
        return css, corpo

    svg("world", W, H, corpo, "Where my code runs: Brazil, Ecuador, Egypt and Afghanistan", [MONO, COND])


# ── botões e faixa ──────────────────────────────────────────────


def botao(nome, rotulo, largura, cheio=False):
    H = 52

    def corpo(t):
        fundo = t["signal"] if cheio else t["ink"]
        cor = t["ink"] if cheio else t["paper"]
        corpo = f"""
<rect width="{largura}" height="{H}" fill="{fundo}"/>
<rect x=".5" y=".5" width="{largura - 1}" height="{H - 1}" fill="none" stroke="{t['paper'] if not cheio else t['signal']}" stroke-opacity="{'.35' if not cheio else '1'}"/>
<text x="22" y="{H / 2 + 4}" class="anno" fill="{cor}" font-size="12">{rotulo}</text>
<text x="{largura - 22}" y="{H / 2 + 5}" class="mono seta" fill="{cor}" font-size="15" text-anchor="end">↗</text>
"""
        css = ".seta{animation:seta 2.4s ease-in-out infinite}@keyframes seta{50%{transform:translate(2px,-2px)}}"
        return css, corpo

    svg(nome, largura, H, corpo, rotulo, [MONO])


FAIXA = "computer vision ◆ embedded ◆ rust ◆ gpu ◆ shaders ◆ 3d on the web ◆ edge ml ◆ esp32 ◆ x-ray ◆ "


def faixa():
    H = 48
    fs = 13
    cw = fs * 0.6 + fs * 0.18  # mono + letter-spacing
    larg = len(FAIXA) * cw

    def corpo(t):
        txt = FAIXA.upper() * 4
        corpo = f"""
<rect width="{W}" height="{H}" fill="{t['ink']}"/>
<path d="M0 .5H{W}M0 {H - .5}H{W}" stroke="{t['paper']}" stroke-opacity=".14"/>
<g class="corre"><text x="0" y="{H / 2 + 4.5}" class="mono s" font-size="{fs}" letter-spacing="{fs * 0.18:.2f}">{txt}</text></g>
"""
        css = f".corre{{animation:corre 26s linear infinite}}@keyframes corre{{to{{transform:translateX(-{larg:.1f}px)}}}}"
        return css, corpo

    svg("marquee", W, H, corpo, FAIXA.replace(" ◆", ","), [MONO])


if __name__ == "__main__":
    hero()
    whoami()
    caixa_ferramentas()
    mapa()
    botao("btn-portfolio", "open portfolio", 300, cheio=True)
    botao("btn-linkedin", "linkedin", 180)
    botao("btn-email", "email", 180)
    faixa()
