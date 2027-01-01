import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .curva import PIXEL
from .fontes import SemAcesso, perguntar

ARQUIVO = Path("dados/vizinhas.json.gz")
RAIO = 63.0
ESPALHA = 1.0
CAMPOS = ("leste", "norte", "brilho", "ruwe", "velocidade", "dupla", "frequencia", "paralaxe", "cor")


def _numero(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def buscar(ra, dec):
    linhas = perguntar(
        "gaia",
        f"""SELECT source_id, ra, dec, phot_rp_mean_mag, phot_g_mean_mag, ruwe, rv_amplitude_robust, non_single_star, parallax, bp_rp
        FROM gaiadr3.gaia_source WHERE CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra}, {dec}, {RAIO / 3600})) = 1""",
    )
    saida = []
    for x in linhas:
        brilho = _numero(x["phot_rp_mean_mag"]) or _numero(x["phot_g_mean_mag"])
        if brilho is None:
            continue
        leste = (_numero(x["ra"]) - ra) * np.cos(np.radians(dec)) * 3600 / PIXEL
        norte = (_numero(x["dec"]) - dec) * 3600 / PIXEL
        ruwe, velocidade, dupla, paralaxe, cor = (_numero(x[c]) for c in ("ruwe", "rv_amplitude_robust", "non_single_star", "parallax", "bp_rp"))
        numeros = [None if v is None else round(v, 5) for v in (leste, norte, brilho, ruwe, velocidade, dupla, None, paralaxe, cor)]
        saida.append([x["source_id"], numeros])
    return saida


def ritmos(codigos, quantos=400):
    saida = {}
    for i in range(0, len(codigos), quantos):
        lista = ",".join(codigos[i : i + quantos])
        for x in perguntar("gaia", f"SELECT source_id, frequency FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN ({lista})", corpo=True):
            saida[x["source_id"]] = _numero(x["frequency"])
    return saida


def ler(caminho=ARQUIVO):
    if not Path(caminho).exists():
        return {}
    with gzip.open(caminho, "rt", encoding="utf-8") as arquivo:
        return {int(k): v for k, v in json.load(arquivo).items()}


def guardar(estrelas, caminho=ARQUIVO, trabalhadores=6):
    tudo = ler(caminho)
    faltam = [e for e in estrelas if e["tic"] not in tudo and e.get("ra") is not None and np.isfinite(e["ra"])]

    def uma(e):
        try:
            return e["tic"], buscar(e["ra"], e["dec"])
        except (SemAcesso, UnicodeDecodeError) as erro:
            print(e["tic"], "sem resposta do Gaia:", str(erro)[:120], flush=True)
            return e["tic"], None

    novas = {}
    for quantos in (trabalhadores, 3, 2):
        faltam = [e for e in faltam if e["tic"] not in novas]
        with ThreadPoolExecutor(quantos) as grupo:
            for n, (tic, achadas) in enumerate(grupo.map(uma, faltam), 1):
                if achadas is not None:
                    novas[tic] = achadas
                if n % 200 == 0:
                    print(n, "de", len(faltam), flush=True)
    duplas = ritmos(sorted({codigo for estrela in novas.values() for codigo, _ in estrela}))
    for tic, achadas in novas.items():
        tudo[tic] = [[*v[:6], duplas.get(codigo), *v[7:]] for codigo, v in achadas]
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(caminho, "wb", mtime=0) as saida:
        saida.write(json.dumps(tudo, separators=(",", ":")).encode())
    return tudo


def alvo(vizinhas, magnitude):
    if not vizinhas:
        return None
    brilho = magnitude if magnitude is not None and np.isfinite(magnitude) else min(v[2] for v in vizinhas)
    return min(range(len(vizinhas)), key=lambda i: np.hypot(vizinhas[i][0], vizinhas[i][1]) * PIXEL / 4 + abs(vizinhas[i][2] - brilho) / 0.4)


def _mesma_frequencia(frequencia, periodo):
    return any(abs(frequencia * periodo / k - 1) < 0.003 for k in (0.5, 1, 2))


def comparar(item, vizinhas):

    i = alvo(vizinhas, item.get("magnitude"))
    if i is None:
        return [np.nan] * 10
    a = dict(zip(CAMPOS, vizinhas[i], strict=True))
    sinal, fonte = item["sinal"], [np.nan if v is None else float(v) for v in item.get("fonte") or [np.nan] * 5]
    fluxos = np.array([10 ** (-0.4 * (v[2] - a["brilho"])) for v in vizinhas])
    lugar = np.array([[v[0], v[1]] for v in vizinhas])
    longe = np.hypot(*(lugar - lugar[i]).T)
    peso = np.exp(-0.5 * (longe / ESPALHA) ** 2)
    chega = fluxos * peso
    centro = (chega[:, None] * lugar).sum(axis=0) / chega.sum()
    capaz = [j for j in range(len(vizinhas)) if j != i and chega[j] / chega.sum() > sinal["profundidade"]]
    explica = np.nan
    if capaz and np.isfinite(fonte[:4]).all():
        origem = centro + np.array(fonte[:2])
        erro = np.hypot(np.array(fonte[2:4]), 0.1)
        desta = np.hypot(*((origem - lugar[i]) / erro))
        outra = min(np.hypot(*((origem - lugar[j]) / erro)) for j in capaz)
        explica = float(desta - outra)
    outras = [chega[j] for j in range(len(vizinhas)) if j != i]
    binaria = any(v[6] is not None and _mesma_frequencia(v[6], sinal["periodo"]) for v in vizinhas)
    real = a["brilho"] + 5 * np.log10(a["paralaxe"] / 100) if a["paralaxe"] and a["paralaxe"] > 0 else np.nan
    simples = [np.nan if a[c] is None else a[c] for c in ("ruwe", "velocidade", "dupla", "cor")]
    return [
        explica, float(np.log10(max(outras, default=0) / chega.sum() / max(sinal["profundidade"], 1e-7) + 1e-6)), float(len(capaz)), float(sum(outras) / chega.sum()),
        simples[0], simples[1], simples[2], float(binaria), float(real), simples[3],
    ]  # fmt: skip


def outra_estrela(valores, explica=3.0):
    motivos = []
    if np.isfinite(valores[0]) and valores[0] > explica:
        motivos.append("uma vizinha explica melhor")
    if valores[7] == 1:
        motivos.append("há uma dupla de estrelas com o mesmo ritmo")
    if np.isfinite(valores[6]) and valores[6] > 0:
        motivos.append("o Gaia diz que ela é dupla")
    return motivos
