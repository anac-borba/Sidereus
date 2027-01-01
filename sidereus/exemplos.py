import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .atributos import extrair
from .busca import procurar
from .curva import juntar, ler
from .fontes import CANDIDATOS, PLANETAS, SemAcesso, arquivos_do_setor, baixar, caminho_no_balde, consultar
from .vizinhas import ARQUIVO as VIZINHAS
from .vizinhas import comparar
from .vizinhas import ler as ler_vizinhas

PLANETA, IMPOSTOR = ("CP", "KP"), ("FP", "FA")


def data_do_rotulo(candidato, publicados):
    if candidato["tfopwg_disp"] in IMPOSTOR:
        return (candidato["rowupdate"] or "")[:10]
    periodo = float(candidato["pl_orbper"])
    for p in publicados.get(int(float(candidato["tid"])), []):
        if p["pl_orbper"] and abs(float(p["pl_orbper"]) / periodo - 1) < 0.01:
            return p["disc_pubdate"][:7]
    return ""


def listar(candidatos, planetas, por_setor, quantos_setores=2, periodos=(0.5, 13.0)):
    publicados = {}
    for p in planetas:
        if p["tic_id"]:
            publicados.setdefault(int(p["tic_id"].replace("TIC", "").strip()), []).append(p)
    estrelas = {}
    for c in candidatos:
        if c["tfopwg_disp"] not in PLANETA + IMPOSTOR or not c["pl_orbper"] or not periodos[0] <= float(c["pl_orbper"]) <= periodos[1]:
            continue
        estrelas.setdefault(int(float(c["tid"])), []).append(
            {
                "toi": c["toi"],
                "periodo": float(c["pl_orbper"]),
                "planeta": c["tfopwg_disp"] in PLANETA,
                "data": data_do_rotulo(c, publicados),
                "criado": (c["toi_created"] or "")[:10],
            }
        )
    saida = []
    for tic in sorted(estrelas):
        setores = [s for s in sorted(por_setor) if tic in por_setor[s]][:quantos_setores]
        if setores:
            saida.append({"tic": tic, "setores": setores, "arquivos": [por_setor[s][tic] for s in setores], "candidatos": estrelas[tic]})
    return saida


def montar(tarefa):
    estrela, pasta, origem = tarefa
    saida = {"tic": estrela["tic"], "setores": estrela["setores"], "candidatos": estrela["candidatos"], "sinal": None}
    caminhos = []
    try:
        caminhos = [baixar(caminho_no_balde(a), Path(pasta) / a, origem) for a in estrela["arquivos"]]
        curva = juntar([ler(c) for c in caminhos])
        saida |= {"ra": curva.estrela.ra, "dec": curva.estrela.dec, "magnitude": curva.estrela.magnitude}
        achados = procurar(curva, maior=13.5)
        if achados:
            sinal = achados[0]
            item = extrair(curva, sinal)
            saida["sinal"] = sinal.como_dict()
            saida["numeros"], saida["toda"], saida["perto"] = (np.round(item[k], 5).tolist() for k in ("numeros", "toda", "perto"))
            saida["fonte"] = [None if not np.isfinite(v) else round(float(v), 4) for v in item["fonte"]]
            certo = [c for c in estrela["candidatos"] if abs(sinal.periodo / c["periodo"] - 1) < 0.01]
            saida["rotulo"] = certo[0] if certo else None
    except (ValueError, SemAcesso, FloatingPointError, np.linalg.LinAlgError) as erro:
        saida["erro"] = str(erro)[:200]
    for c in caminhos:
        c.unlink(missing_ok=True)
    return saida


def coletar(pasta, origem, destino, setores=range(1, 70), limite=None, trabalhadores=4):
    candidatos, planetas = consultar(CANDIDATOS, "toi.csv", pasta, origem), consultar(PLANETAS, "planetas.csv", pasta, origem)
    estrelas = listar(candidatos, planetas, {s: arquivos_do_setor(s, pasta, origem) for s in setores})[:limite]
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(len(estrelas), "estrelas", flush=True)
    with ProcessPoolExecutor(trabalhadores) as grupo, gzip.open(destino, "wt", encoding="utf-8") as saida:
        for i, item in enumerate(grupo.map(montar, [(e, str(pasta), str(origem)) for e in estrelas], chunksize=4), 1):
            saida.write(json.dumps(item, ensure_ascii=False, default=float) + "\n")
            if i % 100 == 0:
                print(i, flush=True)


def carregar(caminho, vizinhas=VIZINHAS):
    with gzip.open(caminho, "rt", encoding="utf-8") as arquivo:
        itens = [json.loads(x) for x in arquivo]
    perto = ler_vizinhas(vizinhas)
    for i in itens:
        if i.get("sinal") and i["tic"] in perto:
            i["vizinhas"] = comparar(i, perto[i["tic"]])
    return itens
