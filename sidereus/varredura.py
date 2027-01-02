import gzip
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .atributos import extrair, tabela
from .busca import medir, procurar
from .conferencia import conferir_de_novo
from .curva import Estrela, agrupar, dentro, juntar, ler, limpar
from .exemplos import carregar
from .fontes import CANDIDATOS, DO_KEPLER, INDICE, PLANETAS, SemAcesso, arquivos_do_setor, baixar, baixar_estrela, caminho_no_balde, consultar
from .investigacao import dobrada
from .juizes import _partes, rotulados
from .modelo import rigor, treinar
from .transito import duracao as duracao_do_transito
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


def controle(toi, por_setor, quantas, semente, periodos=(0.5, 13.5)):
    vistas, planetas = {}, {}
    for s in sorted(por_setor):
        for tic in por_setor[s]:
            vistas.setdefault(tic, []).append(s)
    for c in toi:
        if c["tfopwg_disp"] in ("CP", "KP") and c["pl_orbper"] and periodos[0] <= float(c["pl_orbper"]) <= periodos[1]:
            planetas.setdefault(int(float(c["tid"])), []).append(float(c["pl_orbper"]))
    grupo = sorted(t for t in planetas if len(vistas.get(t, [])) >= MINIMO_DE_SETORES)
    escolhidas = np.random.default_rng(semente).choice(grupo, size=min(quantas, len(grupo)), replace=False)
    return [
        {"tic": int(t), "setores": juntos(vistas[int(t)]), "outros": [s for s in vistas[int(t)] if s not in juntos(vistas[int(t)])], "controle": planetas[int(t)]}
        for t in escolhidas
    ]


def em_cada_setor(curvas, sinal):
    saida = []
    for c in curvas:
        limpa = agrupar(limpar(c, 1.0, dentro(c.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.6)), 5.0)
        queda, forca = medir(limpa, sinal.periodo, sinal.t0, sinal.duracao)
        saida.append({"setor": int(c.setor[0]), "queda_ppm": queda * 1e6, "sinal_ruido": forca})
    return saida


def constante(medidas, menor=2.0, folga=3.0):
    certas = [m for m in medidas if m["sinal_ruido"] > 0 and m["queda_ppm"] > 0]
    if len(certas) < len(medidas) or len(certas) < 2 or min(m["sinal_ruido"] for m in certas) < menor:
        return False
    quedas, erros = np.array([m["queda_ppm"] for m in certas]), np.array([m["queda_ppm"] / m["sinal_ruido"] for m in certas])
    media = (quedas / erros**2).sum() / (1 / erros**2).sum()
    return bool((np.abs(quedas - media) / np.hypot(erros, 0.1 * media) < folga).all())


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
        curvas = [primeira, *(ler(c) for c in caminhos[1:])]
        curva = juntar(curvas)
        achados = procurar(curva, maior=13.5)
        if achados:
            item = extrair(curva, achados[0])
            saida |= {"sinal": achados[0].como_dict(), "fisica": nota_fisica(item["testes"]), "raio_terras": item["extras"]["raio_terras"]}
            if not saida["fisica"]["reprovado_em"]:
                saida["por_setor"] = em_cada_setor(curvas, achados[0])
                saida["constante"] = constante(saida["por_setor"])
                saida |= {k: np.round(item[k], 5).tolist() for k in ("numeros", "toda", "perto")}
                saida |= {"fonte": [None if not np.isfinite(v) else round(float(v), 4) for v in item["fonte"]], "testes": [t.como_dict() for t in item["testes"]]}
                saida["dobrada"] = dobrada(item["limpa"], achados[0])
    except ERROS as erro:
        saida["erro"] = str(erro)[:200]
    finally:
        for c in caminhos:
            c.unlink(missing_ok=True)
    return saida


def ja_lidas(pasta):
    lidas = set()
    for arquivo in sorted(Path(pasta).glob("**/varredura-*.jsonl.gz")):
        with gzip.open(arquivo, "rt", encoding="utf-8") as entrada:
            lidas |= {json.loads(x)["tic"] for x in entrada}
    return lidas


def varrer(pasta, origem, destino, quantas=10_000, semente=2027, parte=0, partes=1, trabalhadores=4, feitas=None):
    por_setor = {int(c.stem): arquivos_do_setor(int(c.stem), pasta, origem) for c in sorted(INDICE.glob("*.npz"))}
    conhecidas, toi = _conhecidas(pasta, origem)
    _, universo = sortear(0, semente, conhecidas, por_setor)
    anteriores = ja_lidas(feitas) if feitas else set()
    estrelas, _ = sortear(quantas, semente, conhecidas | anteriores, por_setor)
    if not anteriores:
        estrelas += controle(toi, por_setor, min(300, quantas // 4), semente)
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


def ja_vista(linha, kepler, graus=0.006):
    for k in kepler:
        if not k["koi_period"] or abs(float(k["dec"]) - linha["dec"]) > graus or abs(float(k["ra"]) - linha["ra"]) * np.cos(np.radians(linha["dec"])) > graus:
            continue
        if any(abs(linha["sinal"]["periodo"] * m / float(k["koi_period"]) - 1) < 0.002 for m in (0.5, 1, 2)):
            return {"nome": k["kepler_name"] or k["kepoi_name"], "situacao": k["koi_disposition"]}
    return None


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
        if not np.isfinite(erro) or 3 * erro > 0.2 * sinal.periodo:
            medidas.append({"setor": setor, "incerto": True})
            continue
        limpa = agrupar(limpar(curva, 1.0, dentro(curva.tempo, sinal.periodo, sinal.t0, sinal.duracao + 6 * erro, 1.6)), 5.0)
        lado = np.ceil(12 * erro / sinal.duracao)
        passos = np.arange(-lado, lado + 1) * sinal.duracao / 4 if erro > 0.1 * sinal.duracao else np.zeros(1)
        queda, forca, passo = max(((*medir(limpa, sinal.periodo, sinal.t0 + d, sinal.duracao), d) for d in passos), key=lambda m: m[1])
        medidas.append({"setor": setor, "queda_ppm": queda * 1e6, "sinal_ruido": forca, "atraso_horas": float(passo * 24)})
    return {"setores": medidas, **veredito(medidas, sinal.profundidade * 1e6)}


def veredito(medidas, esperada, sigmas=6.0, folga=3.0):
    certas = [m for m in medidas if "incerto" not in m and m["sinal_ruido"] != 0]
    if not certas:
        return {"motivo": "sem outro setor com hora certa"}
    quedas = np.array([m["queda_ppm"] for m in certas])
    erros = np.array([m["queda_ppm"] / m["sinal_ruido"] for m in certas])
    pesos = 1 / np.hypot(erros, 0.1 * esperada) ** 2
    media, erro = float((pesos * quedas).sum() / pesos.sum()), float(1 / np.sqrt((1 / erros**2).sum()))
    iguais = np.abs(quedas - esperada) < folga * np.hypot(erros, 0.25 * esperada)
    return {"queda_ppm": media, "erro_ppm": erro, "esperada_ppm": esperada, "voltou": bool(media / erro > sigmas and 0.5 < media / esperada < 2 and iguais.all())}


def cabe_na_orbita(linha, folga=1.25):
    s, raio = linha["sinal"], linha["raio_estrela"]
    if not raio or not np.isfinite(raio):
        return None
    estrela = Estrela(linha["tic"], raio=raio)
    return bool(s["duracao"] <= folga * duracao_do_transito(s["periodo"], np.sqrt(max(s["profundidade"], 0)), 0.0, raio, estrela.massa_aproximada))


def parece_variavel(linha, quente=6800.0):
    motivos = []
    if cabe_na_orbita(linha) is False:
        motivos.append("a queda dura mais do que a órbita permite")
    if (linha.get("temperatura") or 0) > quente:
        motivos.append("estrela quente, do tipo que pulsa")
    return motivos


def _etapas(linhas, juiz, exigente, perto, do_telescopio, toi):
    lidas = [x for x in linhas if "erro" not in x and "fora" not in x]
    com = [x for x in lidas if x["sinal"]]
    aprovadas = [x for x in com if not x["fisica"]["reprovado_em"]]
    firmes = [x for x in aprovadas if x["constante"]]
    sozinhas = [x for x in firmes if x["tic"] not in do_telescopio]
    calmas = [x for x in sozinhas if not parece_variavel(x)]
    limpas, culpadas = [], []
    for s in calmas:
        s["vizinhas"] = comparar(s, perto.get(s["tic"], []))
        s["nota"] = float(juiz.nota(tabela([s]))[0])
        s["porque_nao"] = outra_estrela(s["vizinhas"])
        if s["tic"] not in perto:
            s["porque_nao"].append("o Gaia não respondeu")
        if "controle" not in s and (parente := eco(s, toi)):
            s["porque_nao"].append(f"é eco do TOI {parente}")
        (culpadas if s["porque_nao"] else limpas).append(s)
    finais = sorted((s for s in limpas if s["nota"] >= exigente), key=lambda s: -s["nota"])
    funil = {
        "sorteadas": len(linhas), "gigantes": sum("fora" in x for x in linhas), "com_erro": sum("erro" in x for x in linhas), "lidas": len(lidas), "com_sinal": len(com), "aprovadas_na_fisica": len(aprovadas),
        "iguais_em_cada_setor": len(firmes), "sem_eco_do_telescopio": len(sozinhas), "nao_variaveis": len(calmas), "sem_outra_estrela": len(limpas), "aprovadas_no_modelo": len(finais),
    }  # fmt: skip
    return finais, culpadas, funil


def _conferir_uma(tarefa):
    linha, pasta, origem = tarefa
    try:
        r = confirmar(linha, pasta, origem)
        return {**r, "conferencia": conferir_de_novo(linha, pasta, origem)} if r.get("voltou") else r
    except ERROS as erro:
        return {"setores": [], "motivo": str(erro)[:200]}


def resistiu(s):
    return bool(s["outros_setores"].get("conferencia", {}).get("resistiu"))


def _conferir_finais(finais, pasta, origem, trabalhadores=4):
    print(len(finais), "para conferir em dados guardados", flush=True)
    poucas = [({k: s[k] for k in ("tic", "setores", "outros")}, pasta, origem) for s in finais]
    with ThreadPoolExecutor(1) if trabalhadores == 1 else ProcessPoolExecutor(trabalhadores) as grupo:
        for s, r in zip(finais, grupo.map(_conferir_uma, poucas), strict=True):
            s["outros_setores"] = r
            print(s["tic"], "controle" if "controle" in s else "nova", round(s["nota"], 3), r.get("voltou"), flush=True)
    return sum(bool(s["outros_setores"].get("voltou")) for s in finais), sum(resistiu(s) for s in finais)


def peneirar(arquivos, pasta, origem, exemplos="dados/exemplos.jsonl.gz"):
    linhas = []
    for a in arquivos:
        with gzip.open(a, "rt", encoding="utf-8") as entrada:
            linhas += [json.loads(x) for x in entrada]
    novas, conhecidas = [x for x in linhas if "controle" not in x], [x for x in linhas if "controle" in x]
    _, toi = _conhecidas(pasta, origem)
    do_telescopio = repetidos([x for x in linhas if x.get("sinal")])
    perto = guardar([x for x in linhas if x.get("constante") and x["tic"] not in do_telescopio], Path(pasta) / "vizinhas_da_varredura.json.gz")
    de_fora = {x["tic"] for x in conhecidas}
    x, y, tics = _partes([e for e in rotulados(carregar(exemplos)) if e["tic"] not in de_fora])
    juiz, exigente = treinar(x, y, tics, 2027), rigor(x, y, tics, 2027)
    finais, culpadas, funil = _etapas(novas, juiz, exigente, perto, do_telescopio, toi)
    funil |= {
        "possiveis": max((x.get("universo", 0) for x in linhas), default=0),
        **dict(zip(("voltaram_em_dados_novos", "resistiram_a_conferencia"), _conferir_finais(finais, pasta, origem), strict=True)),
    }
    certas, _, funil_controle = _etapas(conhecidas, juiz, exigente, perto, do_telescopio, toi)
    certas = [s for s in certas if any(abs(s["sinal"]["periodo"] / p - 1) < 0.01 for p in s["controle"])]
    funil_controle |= {
        "aprovadas_no_modelo": len(certas),
        **dict(zip(("voltaram_em_dados_novos", "resistiram_a_conferencia"), _conferir_finais(certas, pasta, origem), strict=True)),
    }
    kepler = consultar(DO_KEPLER, "kepler.csv", pasta, origem)
    for s in finais:
        s["ja_vista"] = ja_vista(s, kepler)
    jogar = {"universo", "numeros", "toda", "perto", "constante"}
    return {
        "funil": funil, "controle": funil_controle, "controle_estrelas": [{"tic": s["tic"], "nota": s["nota"], "outros_setores": s["outros_setores"]} for s in certas], "nota_exigente": exigente, "treino": len(y), "candidatos": [{k: v for k, v in s.items() if k not in jogar} for s in finais],
        "descartadas_por_vizinha": [{"tic": s["tic"], "periodo": s["sinal"]["periodo"], "nota": s["nota"], "porque_nao": s["porque_nao"]} for s in culpadas],
    }  # fmt: skip
