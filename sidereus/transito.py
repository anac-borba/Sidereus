import numpy as np

G_M_SOL = 2942.2062175044193
RAIO_TERRA_EM_SOL = 0.0091577


def eixo_em_raios(periodo, raio=1.0, massa=1.0):
    return (G_M_SOL * massa * periodo**2 / (4 * np.pi**2)) ** (1 / 3) / raio


def distancia_projetada(tempo, periodo, t0, eixo, impacto):
    fase = 2 * np.pi * (np.asarray(tempo, dtype=float) - t0) / periodo
    cos_i = impacto / eixo
    z = eixo * np.sqrt(np.sin(fase) ** 2 + (cos_i * np.cos(fase)) ** 2)
    return np.where(np.cos(fase) > 0, z, np.inf)


def brilho(z, razao, u1=0.3, u2=0.2, aneis=400):
    z = np.atleast_1d(np.asarray(z, dtype=float))
    saida = np.ones_like(z)
    perto = np.flatnonzero(z < 1 + razao)
    if perto.size == 0:
        return saida
    borda = np.linspace(0, 1, aneis + 1) ** 0.5
    raio = np.sqrt((borda[1:] ** 2 + borda[:-1] ** 2) / 2)
    area = np.pi * (borda[1:] ** 2 - borda[:-1] ** 2)
    mu = np.sqrt(1 - raio**2)
    intensidade = 1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2
    d = np.maximum(z[perto], 1e-9)[:, None]
    cosseno = (raio**2 + d**2 - razao**2) / (2 * raio * d)
    coberto = np.arccos(np.clip(cosseno, -1, 1)) / np.pi
    saida[perto] = 1 - (coberto * intensidade * area).sum(axis=1) / (intensidade * area).sum()
    return saida


def curva_modelo(tempo, periodo, t0, razao, impacto=0.0, raio=1.0, massa=1.0, u1=0.3, u2=0.2, exposicao=0.0, passos=1):
    eixo = eixo_em_raios(periodo, raio, massa)
    tempo = np.asarray(tempo, dtype=float)
    if passos <= 1 or exposicao <= 0:
        return brilho(distancia_projetada(tempo, periodo, t0, eixo, impacto), razao, u1, u2)
    desvios = (np.arange(passos) + 0.5) / passos * exposicao - exposicao / 2
    return np.mean([brilho(distancia_projetada(tempo + d, periodo, t0, eixo, impacto), razao, u1, u2) for d in desvios], axis=0)


def duracao(periodo, razao, impacto=0.0, raio=1.0, massa=1.0):
    eixo = eixo_em_raios(periodo, raio, massa)
    corda = np.sqrt(max((1 + razao) ** 2 - impacto**2, 0))
    seno_i = np.sqrt(1 - min(impacto / eixo, 1) ** 2)
    return periodo / np.pi * np.arcsin(min(corda / (eixo * max(seno_i, 1e-9)), 1))
