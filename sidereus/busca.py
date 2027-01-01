from dataclasses import asdict, dataclass

import numpy as np
from astropy.timeseries import BoxLeastSquares

from .curva import agrupar, dentro, limpar, ruido, sem_ilhas
from .transito import G_M_SOL
from .transito import duracao as duracao_central

DURACOES_H = np.array([1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0])


@dataclass(frozen=True)
class Sinal:
    tic: int
    periodo: float
    t0: float
    duracao: float
    profundidade: float
    sinal_ruido: float
    destaque: float
    transitos: int
    erro_periodo: float = np.nan
    erro_t0: float = np.nan

    def como_dict(self):
        return asdict(self)


def grade_de_periodos(intervalo, menor=0.5, maior=None, raio=1.0, massa=1.0, finura=3.0, limite=400_000):
    maior = maior or intervalo / 2
    if maior <= menor:
        raise ValueError("intervalo curto demais para procurar")
    a = (2 * np.pi) ** (2 / 3) / np.pi * raio / (G_M_SOL * massa) ** (1 / 3) / (intervalo * finura)
    inicio, fim = maior ** (-1 / 3), menor ** (-1 / 3)
    quantos = int(np.ceil((fim - inicio) * 3 / a))
    if quantos > limite:
        raise ValueError(f"grade com {quantos} períodos passa do limite de {limite}")
    return 1 / np.linspace(inicio, fim, quantos) ** 3


def maior_duracao(periodo, estrela):
    return min(1.5 * duracao_central(periodo, 0.1, 0.0, estrela.raio_ou_padrao, estrela.massa_aproximada), 0.3 * periodo)


def _espectro(curva, periodos):
    bls = BoxLeastSquares(curva.tempo, curva.fluxo, curva.erro)
    potencia = np.full(len(periodos), -np.inf)
    guardado = np.zeros((len(periodos), 4))
    faixas = np.array_split(np.argsort(periodos), max(1, int(np.ceil(np.log2(periodos.max() / periodos.min())))))
    for faixa in faixas:
        p = periodos[faixa]
        d = DURACOES_H / 24
        d = d[(d < 0.25 * p.min()) & (d <= maior_duracao(p.max(), curva.estrela))]
        if d.size == 0:
            d = np.array([0.12 * p.min()])
        r = bls.power(p, d, objective="snr", oversample=5)
        potencia[faixa] = r.power
        guardado[faixa] = np.column_stack([r.transit_time, r.duration, r.depth, r.depth_snr])
    return potencia, guardado


def _destaque(potencia, periodos):
    ordem = np.argsort(periodos)
    p = potencia[ordem]
    largura = max(len(p) // 60, 5)
    blocos = np.array_split(np.arange(len(p)), max(len(p) // largura, 1))
    centro = np.array([b.mean() for b in blocos])
    fundo = np.interp(np.arange(len(p)), centro, [np.median(p[b]) for b in blocos])
    resto = p - fundo
    final = np.empty_like(resto)
    final[ordem] = resto / (1.4826 * np.median(np.abs(resto - np.median(resto))) + 1e-12)
    return final


def contar_transitos(tempo, periodo, t0, duracao, minimo=0.5):
    numero = np.round((tempo - t0) / periodo).astype(int)
    perto = dentro(tempo, periodo, t0, duracao)
    if not perto.any():
        return np.array([], dtype=int)
    passo = np.median(np.diff(tempo))
    eventos, conta = np.unique(numero[perto], return_counts=True)
    return eventos[conta * passo >= minimo * duracao]


def ruido_no_tempo(tempo, fluxo, duracao):
    passo = np.median(np.diff(tempo))
    por_caixa = max(int(round(duracao / passo)), 1)
    branco = ruido(fluxo) / np.sqrt(por_caixa)
    caixa = np.floor((tempo - tempo[0]) / duracao).astype(int)
    _, inverso, conta = np.unique(caixa, return_inverse=True, return_counts=True)
    medias = (np.bincount(inverso, weights=fluxo) / conta)[conta >= 0.6 * por_caixa]
    return max(branco, ruido(medias)) if len(medias) >= 10 else branco


def medir(curva, periodo, t0, duracao):
    no = dentro(curva.tempo, periodo, t0, duracao, 0.9)
    fora = ~dentro(curva.tempo, periodo, t0, duracao, 1.5)
    if no.sum() < 3 or fora.sum() < 20:
        return 0.0, 0.0
    profundidade = np.mean(curva.fluxo[fora]) - np.mean(curva.fluxo[no])
    passo = np.median(np.diff(curva.tempo))
    eventos = max(no.sum() * passo / (0.9 * duracao), 1)
    return float(profundidade), float(profundidade / (ruido_no_tempo(curva.tempo[fora], curva.fluxo[fora], duracao) / np.sqrt(eventos)))


def procurar(bruta, menor=0.5, maior=None, quantos=1, limiar=7.0, janela=1.0):
    achados = []
    bruta = sem_ilhas(bruta)
    estrela = bruta.estrela
    ocupado = np.zeros(len(bruta), dtype=bool)
    for _ in range(quantos):
        limpa = agrupar(limpar(bruta.filtrar(~ocupado), janela))
        intervalo = limpa.tempo[-1] - limpa.tempo[0]
        periodos = grade_de_periodos(intervalo, menor, maior, estrela.raio_ou_padrao, estrela.massa_aproximada)
        potencia, guardado = _espectro(limpa, periodos)
        realce = _destaque(potencia, periodos)
        escolhido = None
        for i in np.argsort(potencia)[::-1][:400]:
            t0, dur, _, _ = guardado[i]
            if len(contar_transitos(limpa.tempo, periodos[i], t0, dur)) >= 2:
                escolhido = i
                break
        if escolhido is None:
            break
        sinal = ajustar(bruta.filtrar(~ocupado), periodos[escolhido], *guardado[escolhido][:2], float(realce[escolhido]), janela)
        if sinal is None or sinal.sinal_ruido < limiar:
            break
        sinal = desdobrar(bruta.filtrar(~ocupado), sinal, menor, janela)
        achados.append(sinal)
        ocupado |= dentro(bruta.tempo, sinal.periodo, sinal.t0, sinal.duracao, 2.0)
    return achados


def desdobrar(bruta, sinal, menor=0.5, janela=1.0):
    melhor = sinal
    for divisor in (2, 3):
        if sinal.periodo / divisor < menor:
            continue
        outro = ajustar(bruta, sinal.periodo / divisor, sinal.t0, sinal.duracao, sinal.destaque, janela)
        if outro and outro.transitos > sinal.transitos and outro.sinal_ruido > 1.1 * melhor.sinal_ruido:
            melhor = outro
    return melhor


def ajustar(bruta, periodo, t0, duracao, destaque=np.nan, janela=1.0):
    for _ in range(2):
        mascara = dentro(bruta.tempo, periodo, t0, duracao, 1.6)
        limpa = agrupar(limpar(bruta, janela, mascara), 5.0)
        intervalo = limpa.tempo[-1] - limpa.tempo[0]
        folga = 0.5 * duracao / max(intervalo / periodo, 1)
        finos = np.linspace(periodo - folga, periodo + folga, 101)
        larguras = duracao * np.array([0.6, 0.75, 0.9, 1.0, 1.15, 1.35, 1.6])
        larguras = np.unique(np.minimum(larguras, maior_duracao(periodo, bruta.estrela)))
        r = BoxLeastSquares(limpa.tempo, limpa.fluxo, limpa.erro).power(finos, larguras, objective="snr", oversample=12)
        i = int(np.argmax(r.power))
        periodo, t0, duracao = float(r.period[i]), float(r.transit_time[i]), float(r.duration[i])
    eventos = contar_transitos(limpa.tempo, periodo, t0, duracao)
    if len(eventos) < 2:
        return None
    tempos = tempos_de_transito(limpa, periodo, t0, duracao)
    erro_p = erro_t = np.nan
    if len(tempos) >= 2:
        periodo, t0, erro_p, erro_t = efemeride(tempos)
    profundidade, sn = medir(limpa, periodo, t0, duracao)
    return Sinal(bruta.estrela.tic, periodo, t0, duracao, profundidade, sn, destaque, len(eventos), erro_p, erro_t)


def _caixa_suave(x, meia, rampa):
    return np.clip((meia + rampa / 2 - np.abs(x)) / rampa, 0, 1)


def tempos_de_transito(limpa, periodo, t0, duracao):
    desvio = ruido(limpa.fluxo)
    saida = []
    rampa = max(0.2 * duracao, 10 / 1440)
    for n in contar_transitos(limpa.tempo, periodo, t0, duracao, 0.7):
        meio = t0 + n * periodo
        perto = np.abs(limpa.tempo - meio) < 1.5 * duracao
        t, f = limpa.tempo[perto], limpa.fluxo[perto]
        if perto.sum() < 8:
            continue
        passos = np.linspace(-0.5, 0.5, 201) * duracao
        forma = _caixa_suave(t[None, :] - meio - passos[:, None], duracao / 2, rampa)
        fc, fm = f - f.mean(), forma - forma.mean(axis=1, keepdims=True)
        quadrado = (fm**2).sum(axis=1)
        prof = -(fm @ fc) / np.maximum(quadrado, 1e-12)
        ganho = np.where(prof > 0, prof**2 * quadrado, 0) / desvio**2
        i = int(np.argmax(ganho))
        if ganho[i] < 4 or i in (0, len(passos) - 1):
            continue
        aceitos = passos[ganho > ganho[i] - 1]
        meia = max((aceitos.max() - aceitos.min()) / 2, passos[1] - passos[0])
        saida.append((n, meio + passos[i], meia))
    return saida


def efemeride(tempos):
    n, t, s = (np.array(v, dtype=float) for v in zip(*tempos, strict=True))
    w = 1 / s**2
    centro = np.round(np.average(n, weights=w))
    m = n - centro
    a = np.column_stack([np.ones_like(m), m])
    cov = np.linalg.inv((a * w[:, None]).T @ a)
    t0, periodo = cov @ (a.T @ (w * t))
    resto = t - t0 - periodo * m
    graus = len(n) - 2
    escala = max(1.0, np.sqrt((w * resto**2).sum() / graus)) if graus > 0 else 1.0
    return float(periodo), float(t0), float(np.sqrt(cov[1, 1]) * escala), float(np.sqrt(cov[0, 0]) * escala)
