from .busca import procurar
from .curva import juntar, ler
from .fontes import baixar_estrela
from .triagem import nota_fisica, triar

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
