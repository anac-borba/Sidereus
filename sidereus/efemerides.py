from dataclasses import replace

import numpy as np

from .busca import ajustar, efemeride, procurar, tempos_de_transito
from .curva import agrupar, dentro, limpar


class CicloPerdido(ValueError):
    pass


def _tempos(curva, periodo, t0, duracao):
    mascara = dentro(curva.tempo, periodo, t0, duracao, 2.5)
    return [(m, e) for _, m, e in tempos_de_transito(agrupar(limpar(curva, 1.0, mascara), 5.0), periodo, t0, duracao)]


def ligar(curvas, semente=None, folga=0.2):
    curvas = sorted(curvas, key=lambda c: c.tempo[0])
    achados = [(i, s[0]) for i, c in enumerate(curvas) if (s := procurar(c)) and np.isfinite(s[0].erro_periodo)]
    if not achados:
        raise CicloPerdido("nenhum setor tem um sinal com erro medido")
    alvo = semente or float(np.median([s.periodo for _, s in achados]))
    bons = [(i, s) for i, s in achados if abs(s.periodo / alvo - 1) < 0.01]
    if not bons:
        raise CicloPerdido("os setores não concordam no período")
    base_i, base = max(bons, key=lambda x: x[1].sinal_ruido)
    tempos = _tempos(curvas[base_i], base.periodo, base.t0, base.duracao)
    periodo, t0, ep, et = base.periodo, base.t0, base.erro_periodo, base.erro_t0
    usados = [base_i]
    for i in sorted((i for i in range(len(curvas)) if i != base_i), key=lambda i: abs(curvas[i].tempo[0] - curvas[base_i].tempo[0])):
        meio = float(np.mean(curvas[i].tempo[[0, -1]]))
        n = np.round((meio - t0) / periodo)
        erro = np.hypot(et, n * ep)
        if 3 * erro > folga * periodo:
            raise CicloPerdido(f"no setor {curvas[i].setor[0]} o erro já é de {3 * erro / periodo:.2f} volta")
        chute = t0 + n * periodo
        perto = next((s for j, s in bons if j == i), None)
        if perto is not None:
            chute = perto.t0 + np.round((chute - perto.t0) / periodo) * periodo
        elif erro > 0.3 * base.duracao:
            continue
        novos = _tempos(curvas[i], periodo, chute, base.duracao)
        if len(novos) < 2:
            continue
        tempos += novos
        usados.append(i)
        numerados = [(int(np.round((t - t0) / periodo)), t, e) for t, e in tempos]
        periodo, t0, ep, et = efemeride(numerados)
    sinal = ajustar(curvas[base_i], base.periodo, base.t0, base.duracao)
    return replace(sinal, destaque=base.destaque, periodo=periodo, t0=t0, erro_periodo=ep, erro_t0=et), sorted(int(curvas[i].setor[0]) for i in usados), len(tempos)


def prever_o_ultimo(curvas, semente=None):
    curvas = sorted(curvas, key=lambda c: c.tempo[0])
    if len(curvas) < 3:
        return None
    sinal, _, _ = ligar(curvas[:-1], semente)
    visto = procurar(curvas[-1])
    if not visto:
        return None
    visto = visto[0]
    n = np.round((visto.t0 - sinal.t0) / sinal.periodo)
    previsto, erro = sinal.t0 + n * sinal.periodo, float(np.hypot(np.hypot(sinal.erro_t0, n * sinal.erro_periodo), visto.erro_t0))
    return {
        "setor": int(curvas[-1].setor[0]), "dias_depois": float(curvas[-1].tempo[0] - curvas[-2].tempo[-1]), "diferenca_minutos": float((visto.t0 - previsto) * 1440),
        "erro_minutos": erro * 1440, "sigmas": float(abs(visto.t0 - previsto) / erro),
    }  # fmt: skip
