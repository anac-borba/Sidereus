import dataclasses

import numpy as np

from .busca import medir, procurar
from .curva import agrupar, dentro, juntar, ler, limpar
from .fontes import baixar_estrela
from .triagem import triar

LIMITE, MESES, SO_NA_BUSCA = 5.0, 12, {"deslocamento"}


def _quieta(curva, periodo, t0, duracao):
    return agrupar(limpar(curva, 1.0, dentro(curva.tempo, periodo, t0, duracao, 1.6)), 5.0)


def acertar_relogio(curvas, na_busca, sinal):
    periodo, t0, duracao, erro_p, erro_t = sinal.periodo, sinal.t0, sinal.duracao, sinal.erro_periodo, sinal.erro_t0
    pontos, passos = [(0, t0, erro_t)], []
    de_fora = [s for s in curvas if s not in na_busca]
    for setor in sorted(de_fora, key=lambda s: min(abs(s - v) for v in na_busca)):
        curva = curvas[setor]
        volta = round((float(np.mean(curva.tempo[[0, -1]])) - t0) / periodo)
        erro = min(float(np.hypot(erro_t, volta * erro_p)), periodo / 6)
        limpa, lado = _quieta(curva, periodo, t0, duracao + 6 * erro), np.ceil(12 * erro / duracao)
        atrasos = np.arange(-lado, lado + 1) * duracao / 4 if erro > 0.1 * duracao else np.zeros(1)
        _, forca, atraso = max(((*medir(limpa, periodo, t0 + d, duracao), d) for d in atrasos), key=lambda m: m[1])
        passos.append({"setor": setor, "atraso_horas": float(atraso * 24), "sinal_ruido": float(forca), "tentativas": len(atrasos)})
        if forca > 4:
            pontos.append((volta, t0 + volta * periodo + atraso, max(duracao / forca, 0.004)))
            x, y, s = np.array(pontos).T
            firme = 1 / (erro_p**2 + 1e-16)
            base, peso = np.column_stack([np.ones_like(x), x]), 1 / s**2
            inversa = np.linalg.inv((base * peso[:, None]).T @ base + np.diag([0, firme]))
            t0, periodo = map(float, inversa @ ((base * peso[:, None]).T @ y + np.array([0, periodo * firme])))
            erro_t, erro_p = map(float, np.sqrt(np.diag(inversa)))
    return dataclasses.replace(sinal, periodo=periodo, t0=t0, erro_periodo=erro_p, erro_t0=erro_t), passos


def _forca_junta(limpas, periodo, t0, duracao):
    medidas = np.array([(q, q / f) for q, f in (medir(c, periodo, t0, duracao) for c in limpas) if f])
    if not len(medidas):
        return 0.0
    peso = 1 / medidas[:, 1] ** 2
    return float((peso * medidas[:, 0]).sum() / np.sqrt(peso.sum()))


def contra_o_ruido(limpas, sinal):
    fases = np.linspace(2 * sinal.duracao, sinal.periodo - 2 * sinal.duracao, int(np.clip(sinal.periodo / sinal.duracao * 1.5, 20, 160)))
    nulo = np.array([_forca_junta(limpas, sinal.periodo, sinal.t0 + f, sinal.duracao) for f in fases])
    return float((_forca_junta(limpas, sinal.periodo, sinal.t0, sinal.duracao) - nulo.mean()) / nulo.std())


def conferir_de_novo(linha, pasta, origem):
    perto = sorted(linha["outros"], key=lambda s: min(abs(s - v) for v in linha["setores"]))[:MESES]
    curvas = {s: ler(baixar_estrela(linha["tic"], [s], pasta, origem)[0]) for s in sorted({*linha["setores"], *perto})}
    sinal = next(iter(procurar(juntar([curvas[s] for s in linha["setores"]]), maior=13.5)), None)
    if sinal is None:
        return {"resistiu": False, "motivo": "o sinal não se repetiu na conferência"}
    sinal, passos = acertar_relogio(curvas, linha["setores"], sinal)
    z = contra_o_ruido([_quieta(curvas[s], sinal.periodo, sinal.t0, sinal.duracao) for s in perto], sinal)
    testes, _, _ = triar(juntar(list(curvas.values())), sinal)
    reprovou = [t.nome for t in testes if t.passou is False and t.nome not in SO_NA_BUSCA]
    return {
        "z": z,
        "periodo": sinal.periodo,
        "t0": sinal.t0,
        "erro_periodo": sinal.erro_periodo,
        "meses": len(curvas),
        "passos": passos,
        "reprovou": reprovou,
        "resistiu": bool(z > LIMITE and not reprovou),
    }
