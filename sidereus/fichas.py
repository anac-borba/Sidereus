from datetime import UTC, datetime, timedelta

import numpy as np

from .atributos import extrair
from .curva import agrupar, ler
from .efemerides import CicloPerdido, ligar, prever_o_ultimo
from .fontes import INDICE, PLANETAS, arquivos_do_setor, baixar_estrela, consultar
from .investigacao import dobrada
from .juizes import _partes, _x, rotulados
from .modelo import treinar
from .previsoes import proximos
from .triagem import nota_fisica
from .vizinhas import comparar, guardar, outra_estrela

ESTRELAS = (100100827, 22529346, 261136679, 402026209, 149603524, 230982885, 267263253, 144065872, 36734222, 458478250, 239154970, 413162396)


def escolher_setores(setores, quantos=12):
    if len(setores) <= quantos:
        return list(setores)
    return [setores[i] for i in np.unique(np.linspace(0, len(setores) - 1, quantos).round().astype(int))]


def nota_sem_a_estrela(exemplos, tic, item):
    x, y, tics = _partes([e for e in rotulados(exemplos) if e["tic"] != tic])
    return float(treinar(x, y, tics, 2027).nota(_x([item]))[0])


def nome_publicado(tic, periodo, planetas):
    for p in planetas:
        if p["tic_id"] and int(p["tic_id"].replace("TIC", "").strip()) == tic and p["pl_orbper"] and abs(float(p["pl_orbper"]) / periodo - 1) < 0.01:
            return p["pl_name"]
    return None


def fazer(tic, pasta, origem, exemplos, agora=None):
    agora = agora or datetime.now(UTC)
    vistos = [s for s in sorted(int(c.stem) for c in INDICE.glob("*.npz")) if tic in arquivos_do_setor(s, pasta, origem)]
    curvas = [ler(a) for a in baixar_estrela(tic, escolher_setores(vistos), pasta, origem)]
    sinal, usados, tempos = ligar(curvas)
    melhor = next(c for c in curvas if int(c.setor[0]) == usados[0])
    item = extrair(melhor, sinal)
    e = melhor.estrela
    perto = guardar([{"tic": tic, "ra": e.ra, "dec": e.dec}]).get(tic, [])
    item |= {"sinal": sinal.como_dict(), "magnitude": e.magnitude}
    item["vizinhas"] = comparar(item, perto)
    luz = agrupar(melhor, 30.0)
    try:
        volta = prever_o_ultimo(curvas)
    except CicloPerdido as erro:
        volta = {"recusou": str(erro)}
    return {
        "tic": tic, "nome": nome_publicado(tic, sinal.periodo, consultar(PLANETAS, "planetas.csv", pasta, origem)), "ra": e.ra, "dec": e.dec, "magnitude": e.magnitude,
        "temperatura": e.temperatura, "raio_estrela": e.raio, "setores": vistos, "setores_usados": usados, "passagens_medidas": tempos, "sinal": sinal.como_dict(),
        "raio_terras": item["extras"]["raio_terras"], "testes": [t.como_dict() for t in item["testes"]], "fisica": nota_fisica(item["testes"]), "outra_estrela": outra_estrela(item["vizinhas"]), "vizinhas_no_gaia": len(perto), "nota_sidereus": nota_sem_a_estrela(exemplos, tic, item),
        "dobrada": dobrada(item["limpa"], sinal), "luz": [[round(float(a), 3), round(float((b - 1) * 1e6))] for a, b in zip(luz.tempo, luz.fluxo, strict=True)], "setor_da_luz": int(melhor.setor[0]),
        "previsao_do_passado": volta, "quedas": proximos(sinal, agora + timedelta(hours=12), e.ra, e.dec, 6),
    }  # fmt: skip


def pode_lacrar(ficha):
    volta = ficha["previsao_do_passado"]
    passado = volta is None or ("sigmas" in volta and volta["sigmas"] < 4)
    return passado and all(q["util"] for q in ficha["quedas"])
