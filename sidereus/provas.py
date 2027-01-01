from pathlib import Path

import numpy as np
from astropy.io import fits

from .busca import procurar
from .curva import QUALIDADE_RUIM, Curva, Estrela, juntar, ler
from .fontes import CANDIDATOS, arquivos_do_setor, baixar, baixar_estrela, caminho_no_balde, consultar
from .injecao import intervalo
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


def abrir_amostra(caminho):
    with np.load(caminho) as z:
        tic, magnitude, temperatura, raio, ra, dec, setor = z["cabecalho"]
        tempo, fluxo = z["TIME"], z["PDCSAP_FLUX"].astype(float)
        bom = ((z["QUALITY"] & QUALIDADE_RUIM) == 0) & np.isfinite(tempo) & np.isfinite(fluxo)
        nivel = np.median(fluxo[bom])
        return Curva(
            Estrela(int(tic), magnitude, temperatura, raio, ra, dec), tempo[bom], fluxo[bom] / nivel, z["PDCSAP_FLUX_ERR"][bom].astype(float) / nivel, np.full(bom.sum(), int(setor)),
            (z["MOM_CENTR1"] - z["POS_CORR1"])[bom].astype(float), (z["MOM_CENTR2"] - z["POS_CORR2"])[bom].astype(float), (str(caminho),),
        )  # fmt: skip


def sortear(candidatos, por_setor, quantas, semente, periodos=(0.6, 12.0)):
    conhecidos, com_planeta = set(), {}
    ja_vistas = {a["tic"] for a in REENCONTRO}
    for c in candidatos:
        tic = int(float(c["tid"]))
        conhecidos.add(tic)
        if c["tfopwg_disp"] in ("KP", "CP") and c["pl_orbper"] and tic not in ja_vistas:
            com_planeta.setdefault(tic, []).append({"toi": c["toi"], "periodo": float(c["pl_orbper"]), "queda_ppm": float(c["pl_trandep"] or "nan")})
    com_planeta = {t: p for t, p in com_planeta.items() if any(periodos[0] <= x["periodo"] <= periodos[1] for x in p)}
    sorte = np.random.default_rng(semente)
    observadas = {}
    for setor in sorted(por_setor):
        for tic in por_setor[setor]:
            observadas.setdefault(tic, []).append(setor)
    grupos = (sorted(t for t in observadas if t in com_planeta), sorted(t for t in observadas if t not in conhecidos))
    saida = []
    for grupo in grupos:
        escolhidas = sorte.choice(grupo, size=min(quantas, len(grupo)), replace=False)
        saida.append([(int(t), int(sorte.choice(observadas[int(t)]))) for t in escolhidas])
    return saida[0], saida[1], com_planeta


def _investigar(caminho):
    curva = ler(caminho)
    achados = procurar(curva)
    if not achados:
        return None
    testes, extras, _ = triar(curva, achados[0])
    return {
        "periodo": achados[0].periodo,
        "sinal_ruido": achados[0].sinal_ruido,
        "destaque": achados[0].destaque,
        "raio_terras": extras["raio_terras"],
        "fisica": nota_fisica(testes),
    }


def prova_as_cegas(pasta, origem, setores=range(1, 14), quantas=100, semente=2027):
    candidatos = consultar(CANDIDATOS, "toi.csv", pasta, origem)
    por_setor = {s: arquivos_do_setor(s, pasta, origem) for s in setores}
    com, sem, planetas = sortear(candidatos, por_setor, quantas, semente)
    linhas = []
    for grupo, estrelas in (("com", com), ("sem", sem)):
        for tic, setor in estrelas:
            nome = por_setor[setor][tic]
            linha = {"grupo": grupo, "tic": tic, "setor": setor, "planetas": planetas.get(tic, []) if grupo == "com" else []}
            try:
                linha["sinal"] = _investigar(baixar(caminho_no_balde(nome), Path(pasta) / nome, origem))
            except ValueError as erro:
                linha["erro"] = str(erro)
            else:
                linha["achou"] = bool(linha["sinal"] and any(abs(linha["sinal"]["periodo"] / p["periodo"] - 1) < 0.01 for p in linha["planetas"]))
            linhas.append(linha)
    validas = [x for x in linhas if "erro" not in x]
    grupo_com, grupo_sem = ([x for x in validas if x["grupo"] == g] for g in ("com", "sem"))
    achou = sum(x["achou"] for x in grupo_com)
    passou = sum(bool(x["sinal"] and not x["sinal"]["fisica"]["reprovado_em"]) for x in grupo_sem)
    return {
        "semente": semente, "setores": list(setores), "com_planeta": len(grupo_com), "achou": achou, "intervalo": intervalo(achou, len(grupo_com)),
        "sem_planeta": len(grupo_sem), "sinais": sum(bool(x["sinal"]) for x in grupo_sem), "sinais_aprovados": passou, "estrelas": linhas,
    }  # fmt: skip
