from pathlib import Path

import numpy as np
from astropy.io import fits

from .busca import procurar
from .curva import juntar, ler
from .fontes import baixar_estrela
from .triagem import nota_fisica, triar

COLUNAS = ("TIME", "PDCSAP_FLUX", "PDCSAP_FLUX_ERR", "SAP_FLUX", "QUALITY", "MOM_CENTR1", "MOM_CENTR2", "POS_CORR1", "POS_CORR2")
CABECALHO = ("TICID", "TESSMAG", "TEFF", "RADIUS", "RA_OBJ", "DEC_OBJ", "SECTOR")

REENCONTRO = (
    {"nome": "WASP-18 b", "tic": 100100827, "setores": (2, 3), "periodo": 0.94145},
    {"nome": "WASP-121 b", "tic": 22529346, "setores": (7,), "periodo": 1.27493},
    {"nome": "Pi Mensae c", "tic": 261136679, "setores": (1, 4), "periodo": 6.26785},
)


def reencontrar(curva, periodo, tolerancia=0.001):
    achados = procurar(curva)
    if not achados:
        return {"achou": False, "sinal": None, "fisica": None}
    sinal = achados[0]
    testes, extras, _ = triar(curva, sinal)
    return {
        "achou": bool(abs(sinal.periodo / periodo - 1) < tolerancia), "sinal": sinal.como_dict(), "fisica": nota_fisica(testes),
        "testes": [t.como_dict() for t in testes], "raio_terras": extras["raio_terras"],
    }  # fmt: skip


def prova_do_reencontro(pasta, origem):
    saida = []
    for alvo in REENCONTRO:
        arquivos = baixar_estrela(alvo["tic"], alvo["setores"], pasta, origem)
        if not arquivos:
            raise FileNotFoundError(f"nenhuma curva de {alvo['nome']} nos setores {alvo['setores']}")
        resultado = reencontrar(juntar([ler(a) for a in arquivos]), alvo["periodo"])
        saida.append({"nome": alvo["nome"], "tic": alvo["tic"], "periodo_publicado": alvo["periodo"], "arquivos": [a.name for a in arquivos], **resultado})
    return {"passou": all(x["achou"] for x in saida), "planetas": saida}


def guardar_amostras(pasta, origem, destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    for alvo in REENCONTRO:
        for arquivo in baixar_estrela(alvo["tic"], alvo["setores"], pasta, origem):
            with fits.open(arquivo, memmap=False) as aberto:
                topo, tabela = aberto[0].header, aberto[1].data
                colunas = {n: np.asarray(tabela[n]).astype(np.int32 if n == "QUALITY" else np.float64 if n == "TIME" else np.float32) for n in COLUNAS}
                cabecalho = np.array([float(topo.get(c) or np.nan) for c in CABECALHO])
            np.savez_compressed(destino / f"{alvo['tic']}_s{topo['SECTOR']:02d}.npz", cabecalho=cabecalho, **colunas)
