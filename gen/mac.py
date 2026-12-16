"""O Mac do portfólio (public/mac.glb) em traço, girando, como quadros de SVG.

Lê o glTF na mão (só POSITION + índices; o modelo não tem transformação nos
nós), acha as arestas de vinco (ângulo entre faces acima do limiar, como o
EdgesGeometry do site) e, pra cada ângulo, desenha só as arestas que encostam
numa face virada pra câmera. Sai uma lista de `d` de path, um por quadro.
"""

import json
import math
import re
import struct
from collections import defaultdict

import numpy as np

LIMIAR = math.radians(24)


def carregar(caminho):
    b = open(caminho, "rb").read()
    n_json = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n_json])
    off = 20 + n_json
    n_bin = struct.unpack("<I", b[off : off + 4])[0]
    binario = b[off + 8 : off + 8 + n_bin]

    def acessor(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        comp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        tipo = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        n = a["count"] * comp
        arr = np.frombuffer(binario, dtype=tipo, count=n, offset=ini)
        return arr.reshape(-1, comp) if comp > 1 else arr

    malhas = {}
    for no in j["nodes"]:
        m = j["meshes"][no["mesh"]]
        for p in m["primitives"]:
            pos = acessor(p["attributes"]["POSITION"]).astype(np.float64)
            idx = acessor(p["indices"]).astype(np.int64).reshape(-1, 3)
            malhas[no["name"]] = (pos, idx)
    return malhas


def arestas(pos, tri):
    # solda vértices repetidos (o export separa por normal/uv)
    chave = np.round(pos * 1e4).astype(np.int64)
    _, unico, inv = np.unique(chave, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    p = pos[unico]
    t = inv[tri]
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    comp = np.linalg.norm(n, axis=1)
    ok = comp > 1e-12
    t, n = t[ok], n[ok] / comp[ok, None]
    faces_da = defaultdict(list)
    for f, (a, b_, c) in enumerate(t):
        for u, v in ((a, b_), (b_, c), (c, a)):
            faces_da[(min(u, v), max(u, v))].append(f)
    lista = []
    for (u, v), fs in faces_da.items():
        if len(fs) == 1:
            lista.append((u, v, fs[0], fs[0]))
        else:
            ang = math.acos(max(-1.0, min(1.0, float(np.dot(n[fs[0]], n[fs[1]])))))
            if ang > LIMIAR:
                lista.append((u, v, fs[0], fs[1]))
    return p, n, t, lista


def quadros(caminho, n=48, larg=300, alt=300, pitch=-0.36, so=None, tela_nome="mac_tela"):
    malhas = carregar(caminho)
    pecas = []
    todos = []
    for nome, (pos, tri) in malhas.items():
        if so and not so(nome):
            continue
        p, nrm, t, ar = arestas(pos, tri)
        if nome.startswith("k_"):
            # tecla: só o contorno do topo (as laterais eram metade do arquivo)
            topo = p[:, 1].max() - 1e-4
            ar = [a for a in ar if p[a[0], 1] >= topo and p[a[1], 1] >= topo]
        cent = p[t].mean(axis=1)
        pecas.append((nome, p, nrm, cent, ar))
        todos.append(p)
    tudo = np.vstack(todos)
    centro = (tudo.max(0) + tudo.min(0)) / 2
    raio = np.linalg.norm(tudo - centro, axis=1).max()
    escala = min(larg, alt) * 0.47 / raio

    # o rosto na tela: retícula de pixels no plano da tela, em sinal
    tela = malhas.get(tela_nome)
    rosto = []
    if tela is not None:
        tp = tela[0]
        mn, mx = tp.min(0), tp.max(0)
        # a tela olha pra +z ou -z? o maior lado plano define o plano
        ext = mx - mn
        eixo_fino = int(np.argmin(ext))
        frente = mx[eixo_fino] + 0.004
        u_eixo, v_eixo = [i for i in range(3) if i != eixo_fino]
        # 12×9 pixels; olhos e sorriso
        CARA = [
            "............",
            "...#....#...",
            "...#....#...",
            "............",
            "............",
            "..#......#..",
            "...######...",
            "............",
        ]
        gu, gv = len(CARA[0]), len(CARA)
        for r, linha in enumerate(CARA):
            for c, ch in enumerate(linha):
                if ch != "#":
                    continue
                q = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    pt = np.zeros(3)
                    pt[eixo_fino] = frente
                    pt[u_eixo] = mn[u_eixo] + ext[u_eixo] * (0.14 + 0.72 * (c + du * 0.86) / gu)
                    pt[v_eixo] = mx[v_eixo] - ext[v_eixo] * (0.16 + 0.68 * (r + dv * 0.86) / gv)
                    q.append(pt)
                rosto.append(np.array(q))
        normal_tela = np.zeros(3)
        normal_tela[eixo_fino] = 1.0

    saida = []
    caixas = []
    for k in range(n):
        yaw = 2 * math.pi * k / n + 0.6
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        P = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
        M = P @ R
        dist = raio * 5.5

        def proj(v):
            q = (v - centro) @ M.T
            f = dist / (dist - q[..., 2])
            return np.stack([larg / 2 + q[..., 0] * escala * f, alt / 2 - q[..., 1] * escala * f], -1), q

        segs = []
        xs, ys = [], []
        for nome, p, nrm, cent, ar in pecas:
            pp, q = proj(p)
            nn = nrm @ M.T
            # visível se a normal aponta pra câmera (perspectiva: usa o raio até o centro da face)
            cq = (cent - centro) @ M.T
            olho = np.array([0, 0, dist]) - cq
            frente = (nn * olho).sum(1) > 0
            for u, v, f1, f2 in ar:
                if frente[f1] or frente[f2]:
                    # em meio pixel (o desenho vai a .5 de escala): inteiros curtos
                    a = (int(round(pp[u][0] * 2)), int(round(pp[u][1] * 2)))
                    b_ = (int(round(pp[v][0] * 2)), int(round(pp[v][1] * 2)))
                    if a != b_:
                        segs.append((a, b_))
            xs.append(pp[:, 0])
            ys.append(pp[:, 1])
        xs = np.concatenate(xs)
        ys = np.concatenate(ys)
        caixas.append((xs.min(), ys.min(), xs.max(), ys.max()))
        sinal = []
        if rosto:
            nt = normal_tela @ M.T
            cq = (np.array([0.0, 0, 0]) - centro) @ M.T
            if (nt * (np.array([0, 0, dist]) - cq)).sum() > 0:
                for quad in rosto:
                    qq, _ = proj(quad)
                    sinal.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in qq) + "Z")
        saida.append((encadear(segs), "".join(sinal)))
    return saida, caixas


def encadear(segs):
    """Segmentos soltos -> um path com cadeias (l relativo), sem repetir M."""
    segs = list(dict.fromkeys(tuple(sorted(s)) for s in segs))
    viz = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        viz[a].append(i)
        viz[b].append(i)
    usado = [False] * len(segs)
    out = []
    # começa pelas pontas (grau ímpar) pra cadeias mais longas
    ordem = sorted(viz, key=lambda p: len(viz[p]) % 2 == 0)
    for ini in ordem:
        while any(not usado[i] for i in viz[ini]):
            cur = ini
            out.append(f"M{cur[0]} {cur[1]}")
            while True:
                prox = next((i for i in viz[cur] if not usado[i]), None)
                if prox is None:
                    break
                usado[prox] = True
                a, b = segs[prox]
                nxt = b if a == cur else a
                out.append(f"l{nxt[0] - cur[0]} {nxt[1] - cur[1]}")
                cur = nxt
    return re.sub(r" -", "-", "".join(out))
