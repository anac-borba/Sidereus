import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .atributos import extrair, tabela
from .busca import ajustar, medir, procurar
from .curva import agrupar, dentro, juntar, ler, limpar
from .efemerides import CicloPerdido, ligar
from .exemplos import carregar
from .fontes import CANDIDATOS, INDICE, PLANETAS, SemAcesso, arquivos_do_setor, baixar, baixar_estrela, caminho_no_balde, consultar
from .injecao import combina
from .investigacao import dobrada
from .juizes import _partes, rotulados
from .modelo import rigor, treinar
from .triagem import nota_fisica
from .vizinhas import comparar, guardar, outra_estrela

SETORES_NA_BUSCA, MINIMO_DE_SETORES, GIGANTE = 3, 4, 3.0
ERROS = (ValueError, SemAcesso, FloatingPointError, np.linalg.LinAlgError, OSError)


def _conhecidas(pasta, origem):
    toi = consultar(CANDIDATOS, "toi.csv", pasta, origem)
    planetas = consultar(PLANETAS, "planetas.csv", pasta, origem)
    return {int(float(c["tid"])) for c in toi} | {int(p["tic_id"].replace("TIC", "").strip()) for p in planetas if p["tic_id"]}, toi


def juntos(setores, quantos=SETORES_NA_BUSCA):
    grupos = [setores[i : i + quantos] for i in range(len(setores) - quantos + 1)]
    return min(grupos, key=lambda g: (g[-1] - g[0], g[0]))


def sortear(quantas, semente, conhecidas, por_setor):
    vistas = {}
    for s in sorted(por_setor):
        for tic in por_setor[s]:
            vistas.setdefault(tic, []).append(s)
    grupo = sorted(t for t, s in vistas.items() if len(s) >= MINIMO_DE_SETORES and t not in conhecidas)
    escolhidas = np.random.default_rng(semente).choice(grupo, size=min(quantas, len(grupo)), replace=False)
    return [{"tic": int(t), "setores": juntos(vistas[int(t)]), "outros": [s for s in vistas[int(t)] if s not in juntos(vistas[int(t)])]} for t in escolhidas], len(grupo)


def olhar(tarefa):
    estrela, arquivos, pasta, origem = tarefa
    saida, caminhos = {**estrela, "sinal": None}, []
    try:
        caminhos = [baixar(caminho_no_balde(arquivos[0]), Path(pasta) / arquivos[0], origem)]
        primeira = ler(caminhos[0])
        e = primeira.estrela
        saida |= {"ra": e.ra, "dec": e.dec, "magnitude": e.magnitude, "temperatura": e.temperatura, "raio_estrela": e.raio}
        if np.isfinite(e.raio) and e.raio > GIGANTE:
            return {**saida, "fora": "estrela gigante"}
        caminhos += [baixar(caminho_no_balde(a), Path(pasta) / a, origem) for a in arquivos[1:]]
        curva = juntar([primeira, *(ler(c) for c in caminhos[1:])])
        achados = procurar(curva, maior=13.5)
        if achados:
            item = extrair(curva, achados[0])
            saida |= {"sinal": achados[0].como_dict(), "fisica": nota_fisica(item["testes"]), "raio_terras": item["extras"]["raio_terras"]}
            if not saida["fisica"]["reprovado_em"]:
                saida |= {k: np.round(item[k], 5).tolist() for k in ("numeros", "toda", "perto")}
                saida |= {"fonte": [None if not np.isfinite(v) else round(float(v), 4) for v in item["fonte"]], "testes": [t.como_dict() for t in item["testes"]]}
                saida["dobrada"] = dobrada(item["limpa"], achados[0])
    except ERROS as erro:
        saida["erro"] = str(erro)[:200]
    finally:
        for c in caminhos:
            c.unlink(missing_ok=True)
    return saida


def varrer(pasta, origem, destino, quantas=10_000, semente=2027, parte=0, partes=1, trabalhadores=4):
    por_setor = {int(c.stem): arquivos_do_setor(int(c.stem), pasta, origem) for c in sorted(INDICE.glob("*.npz"))}
    estrelas, universo = sortear(quantas, semente, _conhecidas(pasta, origem)[0], por_setor)
    minhas = estrelas[parte::partes]
    print(len(minhas), "estrelas nesta parte, de", universo, "possíveis", flush=True)
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    tarefas = [(e, [por_setor[s][e["tic"]] for s in e["setores"]], str(pasta), str(origem)) for e in minhas]
    with ProcessPoolExecutor(trabalhadores) as grupo, gzip.open(destino, "wt", encoding="utf-8") as saida:
        for n, linha in enumerate(grupo.map(olhar, tarefas, chunksize=2), 1):
            saida.write(json.dumps({**linha, "universo": universo}, ensure_ascii=False, default=float) + "\n")
            if n % 100 == 0:
                print(n, flush=True)


def repetidos(linhas, tolerancia=0.002):
    suspeitos, com = set(), [x for x in linhas if x.get("sinal")]
    com.sort(key=lambda x: x["sinal"]["periodo"])
    for i, a in enumerate(com):
        for b in com[i + 1 :]:
            p, q = a["sinal"], b["sinal"]
            if q["periodo"] / p["periodo"] - 1 > tolerancia:
                break
            fase = (q["t0"] - p["t0"] + p["periodo"] / 2) % p["periodo"] - p["periodo"] / 2
            if set(a["setores"]) & set(b["setores"]) and abs(fase) < 0.5 * max(p["duracao"], q["duracao"]):
                suspeitos |= {a["tic"], b["tic"]}
    return suspeitos


def eco(linha, toi, graus=0.2):
    for c in toi:
        if not c["pl_orbper"] or not c["pl_tranmid"] or abs(float(c["dec"]) - linha["dec"]) > graus:
            continue
        if abs((float(c["ra"]) - linha["ra"] + 180) % 360 - 180) * np.cos(np.radians(linha["dec"])) > graus:
            continue
        for k in (0.5, 1, 2):
            if abs(linha["sinal"]["periodo"] * k / float(c["pl_orbper"]) - 1) < 0.001:
                return c["toi"]
    return None


def confirmar(linha, pasta, origem, quantos=5):
    vistas = [ler(a) for a in baixar_estrela(linha["tic"], linha["setores"], pasta, origem)]
    sinal = next(iter(procurar(juntar(vistas), maior=13.5)), None)
    if sinal is None:
        return {"setores": [], "motivo": "o sinal não se repetiu na conferência"}
    novos = sorted(linha["outros"], key=lambda s: min(abs(s - v) for v in linha["setores"]))[:quantos]
    medidas = []
    for setor in novos:
        curva = ler(baixar_estrela(linha["tic"], [setor], pasta, origem)[0])
        voltas = (float(np.mean(curva.tempo[[0, -1]])) - sinal.t0) / sinal.periodo
        erro = float(np.hypot(sinal.erro_t0, voltas * sinal.erro_periodo))
        if not np.isfinite(erro) or erro > 0.25 * sinal.duracao:
            try:
                ligado, _, _ = ligar([*vistas, curva], sinal.periodo)
                outra = ajustar(curva, ligado.periodo, ligado.t0, sinal.duracao)
            except (CicloPerdido, ValueError):
                outra = None
            if outra is None or not combina(sinal.periodo, outra.t0, outra):
                medidas.append({"setor": setor, "incerto": True})
                continue
        limpa = agrupar(limpar(curva, 1.0, dentro(curva.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.6)), 5.0)
        queda, forca = medir(limpa, sinal.periodo, sinal.t0, sinal.duracao)
        medidas.append({"setor": setor, "queda_ppm": queda * 1e6, "sinal_ruido": forca})
    certas = [m for m in medidas if "incerto" not in m and m["sinal_ruido"] != 0]
    if not certas:
        return {"setores": medidas, "motivo": "sem outro setor com hora certa"}
    pesos = np.array([(m["sinal_ruido"] / m["queda_ppm"]) ** 2 for m in certas])
    quedas = np.array([m["queda_ppm"] for m in certas])
    media, erro = float((pesos * quedas).sum() / pesos.sum()), float(1 / np.sqrt(pesos.sum()))
    esperada = sinal.profundidade * 1e6
    return {"setores": medidas, "queda_ppm": media, "erro_ppm": erro, "esperada_ppm": esperada, "voltou": bool(media / erro > 5 and 0.5 < media / esperada < 2)}


def peneirar(arquivos, pasta, origem, exemplos="dados/exemplos.jsonl.gz"):
    linhas = []
    for a in arquivos:
        with gzip.open(a, "rt", encoding="utf-8") as entrada:
            linhas += [json.loads(x) for x in entrada]
    _, toi = _conhecidas(pasta, origem)
    lidas = [x for x in linhas if "erro" not in x and "fora" not in x]
    com = [x for x in lidas if x["sinal"]]
    aprovadas = [x for x in com if not x["fisica"]["reprovado_em"]]
    do_telescopio = repetidos(com)
    sozinhas = [x for x in aprovadas if x["tic"] not in do_telescopio]
    perto = guardar(sozinhas, Path(pasta) / "vizinhas_da_varredura.json.gz")
    x, y, tics = _partes(rotulados(carregar(exemplos)))
    juiz, exigente = treinar(x, y, tics, 2027), rigor(x, y, tics, 2027)
    finais, motivos = [], []
    for s in sozinhas:
        s["vizinhas"] = comparar(s, perto.get(s["tic"], []))
        s["nota"] = float(juiz.nota(tabela([s]))[0])
        s["porque_nao"] = outra_estrela(s["vizinhas"])
        if s["tic"] not in perto:
            s["porque_nao"].append("o Gaia não respondeu")
        if parente := eco(s, toi):
            s["porque_nao"].append(f"é eco do TOI {parente}")
        (motivos if s["porque_nao"] else finais).append(s)
    limpas = len(finais)
    finais = sorted((s for s in finais if s["nota"] >= exigente), key=lambda s: -s["nota"])
    for s in finais:
        try:
            s["outros_setores"] = confirmar(s, pasta, origem)
        except ERROS as erro:
            s["outros_setores"] = {"setores": [], "motivo": str(erro)[:200]}
        print(s["tic"], round(s["nota"], 3), s["outros_setores"].get("voltou"), flush=True)
    voltaram = [s for s in finais if s["outros_setores"].get("voltou")]
    jogar = {"universo", "numeros", "toda", "perto"}
    return {
        "funil": {
            "sorteadas": len(linhas), "possiveis": max((x.get("universo", 0) for x in linhas), default=0), "gigantes": sum("fora" in x for x in linhas), "com_erro": sum("erro" in x for x in linhas),
            "lidas": len(lidas), "com_sinal": len(com), "aprovadas_na_fisica": len(aprovadas), "sem_eco_do_telescopio": len(sozinhas), "sem_outra_estrela": limpas,
            "aprovadas_no_modelo": len(finais), "voltaram_em_dados_novos": len(voltaram),
        },
        "nota_exigente": exigente,
        "candidatos": [{k: v for k, v in s.items() if k not in jogar} for s in finais],
        "descartadas_por_vizinha": [{"tic": s["tic"], "periodo": s["sinal"]["periodo"], "nota": s["nota"], "porque_nao": s["porque_nao"]} for s in motivos],
    }  # fmt: skip
