from dataclasses import replace

import numpy as np

from .busca import procurar
from .transito import RAIO_TERRA_EM_SOL, curva_modelo


def plantar(curva, periodo, t0, razao, impacto=0.2):
    e = curva.estrela
    queda = curva_modelo(curva.tempo, periodo, t0, razao, impacto, e.raio_ou_padrao, e.massa_aproximada, exposicao=2 / 1440, passos=3)
    return replace(curva, fluxo=curva.fluxo * queda)


def combina(periodo, t0, sinal, tolerancia=0.01):
    if abs(sinal.periodo / periodo - 1) > tolerancia:
        return False
    fase = (sinal.t0 - t0 + periodo / 2) % periodo - periodo / 2
    return abs(fase) < max(sinal.duracao, 0.05)


def campanha(curvas, quantos, semente=0, periodos=(0.6, 12.0), raios=(0.8, 16.0), limiar=7.0):
    sorte = np.random.default_rng(semente)
    linhas = []
    for i in range(quantos):
        curva = curvas[i % len(curvas)]
        periodo = float(np.exp(sorte.uniform(*np.log(periodos))))
        raio = float(np.exp(sorte.uniform(*np.log(raios))))
        t0 = float(curva.tempo[0] + sorte.uniform(0, periodo))
        impacto = float(sorte.uniform(0, 0.9))
        razao = raio * RAIO_TERRA_EM_SOL / curva.estrela.raio_ou_padrao
        achados = procurar(plantar(curva, periodo, t0, razao, impacto), limiar=limiar)
        linhas.append(
            {
                "tic": curva.estrela.tic, "magnitude": curva.estrela.magnitude, "periodo": periodo, "raio_terras": raio, "impacto": impacto, "t0": t0,
                "achou": bool(achados and combina(periodo, t0, achados[0])),
                "periodo_achado": achados[0].periodo if achados else None, "sinal_ruido": achados[0].sinal_ruido if achados else None,
            }
        )  # fmt: skip
    return linhas


def intervalo(acertos, total, z=1.96):
    if total == 0:
        return None, None
    p = acertos / total
    centro = (p + z**2 / (2 * total)) / (1 + z**2 / total)
    meia = z / (1 + z**2 / total) * np.sqrt(p * (1 - p) / total + z**2 / (4 * total**2))
    return float(max(centro - meia, 0)), float(min(centro + meia, 1))


def mapa(linhas, bordas_periodo=(0.6, 1.5, 3, 6, 12), bordas_raio=(0.8, 1.5, 2.5, 4, 8, 16)):
    celulas = []
    for p0, p1 in zip(bordas_periodo[:-1], bordas_periodo[1:], strict=True):
        for r0, r1 in zip(bordas_raio[:-1], bordas_raio[1:], strict=True):
            dentro = [x for x in linhas if p0 <= x["periodo"] < p1 and r0 <= x["raio_terras"] < r1]
            acertos = sum(x["achou"] for x in dentro)
            baixo, alto = intervalo(acertos, len(dentro))
            celulas.append(
                {"periodo": [p0, p1], "raio": [r0, r1], "plantados": len(dentro), "achados": acertos, "taxa": acertos / len(dentro) if dentro else None, "de": baixo, "ate": alto}
            )
    return celulas
