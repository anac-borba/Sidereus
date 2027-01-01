import numpy as np

from .atributos import tabela
from .modelo import avaliar, conferir_estrelas, regra_simples, rigor, separar, treinar


def _x(itens):
    return tabela(itens)


def rotulados(exemplos):
    return [e for e in exemplos if e.get("rotulo")]


def _partes(itens):
    return _x(itens), np.array([int(i["rotulo"]["planeta"]) for i in itens]), np.array([i["tic"] for i in itens])


def prova_do_modelo(exemplos, semente=2027):
    itens = rotulados(exemplos)
    x, y, tics = _partes(itens)
    treino, prova = separar(tics, 0.25, semente)
    nota = treinar(x[treino], y[treino], tics[treino], semente).nota(x[prova])
    regra = regra_simples(x[prova])
    return {
        "estrelas": len(exemplos), "achadas": sum(bool(e.get("sinal")) for e in exemplos), "no_periodo_certo": len(itens), "treino": len(treino), "semente": semente,
        "modelo": avaliar(y[prova], nota, tics[prova]), "regra": avaliar(y[prova], regra, tics[prova]),
    }  # fmt: skip


def maquina_do_tempo(exemplos, corte="2025-12", semente=2027):
    itens = rotulados(exemplos)
    antes = [i for i in itens if i["rotulo"]["data"] and i["rotulo"]["data"][:7] <= corte]
    conhecidas = {i["tic"] for i in antes}
    x, y, tics = _partes(antes)
    juiz = treinar(x, y, tics, semente, [i["rotulo"]["data"] for i in antes], corte)
    exigente = rigor(x, y, tics, semente)
    linhas = []
    for e in exemplos:
        if e["tic"] in conhecidas or e.get("erro"):
            continue
        for c in e["candidatos"]:
            if not c["data"] or c["data"][:7] <= corte:
                continue
            achou = bool(e.get("rotulo") and e["rotulo"]["toi"] == c["toi"])
            nota = float(juiz.nota(_x([e]))[0]) if achou else None
            linhas.append({"tic": e["tic"], "toi": c["toi"], "planeta": c["planeta"], "periodo": c["periodo"], "data": c["data"], "achou": achou, "nota": nota})
    conferir_estrelas(list(conhecidas), [x["tic"] for x in linhas])
    planetas, impostores = [x for x in linhas if x["planeta"]], [x for x in linhas if not x["planeta"]]

    def apontados(grupo, corte_da_nota=0.5):
        return sum(x["nota"] is not None and x["nota"] >= corte_da_nota for x in grupo)

    return {
        "corte": corte, "treino": len(antes), "treino_planetas": int(y.sum()), "data_mais_recente_no_treino": max(i["rotulo"]["data"] for i in antes),
        "total": len(planetas), "achados": sum(x["achou"] for x in planetas), "acertos": apontados(planetas),
        "impostores": len(impostores), "impostores_achados": sum(x["achou"] for x in impostores), "impostores_apontados": apontados(impostores), "nota_exigente": exigente,
        "exigente": {"acertos": apontados(planetas, exigente), "impostores_apontados": apontados(impostores, exigente)}, "candidatos": linhas,
    }  # fmt: skip
