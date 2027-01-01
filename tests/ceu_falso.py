import numpy as np
from astropy.io import fits

from sidereus.curva import Curva, Estrela
from sidereus.transito import curva_modelo


def tempo_de_setor(inicio=1325.3, dias=27.0, passo=2 / 1440):
    t = np.arange(inicio, inicio + dias, passo)
    return t[np.abs(t - (inicio + dias / 2)) > 0.6]


def curva_falsa(periodo=3.7, t0=1326.9, razao=0.03, impacto=0.2, ruido=8e-4, semente=1, inicio=1325.3, dias=27.0, raio=1.0, variacao=2e-3, setor=1, tic=100):
    sorte = np.random.default_rng(semente)
    t = tempo_de_setor(inicio, dias)
    estrela = Estrela(tic=tic, magnitude=10.0, temperatura=5700.0, raio=raio)
    f = curva_modelo(t, periodo, t0, razao, impacto, raio, estrela.massa_aproximada) if razao else np.ones_like(t)
    f = f * (1 + variacao * np.sin(2 * np.pi * t / 5.3)) + sorte.normal(0, ruido, len(t))
    vazio = sorte.normal(0, 1e-3, (2, len(t)))
    return Curva(estrela, t, f, np.full_like(t, ruido), np.full(len(t), setor), vazio[0], vazio[1], ("simulada",))


def gravar_fits(caminho, curva, nivel=15000.0, ruins=()):
    n = len(curva)
    qualidade = np.zeros(n, dtype=np.int32)
    qualidade[list(ruins)] = 128
    zeros = np.zeros(n, dtype=np.float32)
    colunas = [
        ("TIME", "D", curva.tempo), ("PDCSAP_FLUX", "E", curva.fluxo * nivel), ("PDCSAP_FLUX_ERR", "E", curva.erro * nivel),
        ("QUALITY", "J", qualidade), ("MOM_CENTR1", "D", curva.centro_x + 500), ("MOM_CENTR2", "D", curva.centro_y + 700),
        ("POS_CORR1", "E", zeros), ("POS_CORR2", "E", zeros),
    ]  # fmt: skip
    topo = fits.PrimaryHDU()
    for chave, valor in (
        ("TICID", curva.estrela.tic),
        ("SECTOR", int(curva.setor[0])),
        ("TESSMAG", 10.0),
        ("TEFF", 5700.0),
        ("RADIUS", curva.estrela.raio),
        ("RA_OBJ", 84.3),
        ("DEC_OBJ", -80.5),
    ):
        topo.header[chave] = valor
    fits.HDUList([topo, fits.BinTableHDU.from_columns([fits.Column(n_, f_, array=v) for n_, f_, v in colunas])]).writeto(caminho, overwrite=True)
