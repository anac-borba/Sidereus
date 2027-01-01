import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from . import __version__
from .busca import procurar
from .curva import juntar, ler
from .exemplos import carregar, coletar
from .exominer import casar
from .fichas import ESTRELAS, fazer, pode_lacrar
from .fontes import CANDIDATOS, PLANETAS, SemAcesso, baixar_estrela, consultar, indexar
from .injecao import campanha, mapa
from .investigacao import investigar
from .juizes import maquina_do_tempo, prova_do_modelo
from .previsoes import conferir, lacrar, proximos
from .previsoes import ler as ler_livro
from .provas import guardar_amostras, prova_as_cegas, prova_do_reencontro
from .triagem import nota_fisica, triar

CRU, ORIGEM, RESULTADOS = Path("dados/cru"), Path("dados/origem.jsonl"), Path("resultados")
LIVRO = RESULTADOS / "previsoes.jsonl"


def _simples(v):
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, np.ndarray):
        return v.tolist()
    return v


def _limpo(v):
    if isinstance(v, dict):
        return {k: _limpo(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_limpo(x) for x in v]
    v = _simples(v)
    return None if isinstance(v, float) and not np.isfinite(v) else v


def gravar(nome, dado):
    RESULTADOS.mkdir(exist_ok=True)
    conteudo = {"feito_em": datetime.now(UTC).isoformat(timespec="seconds"), "versao": __version__, **dado}
    (RESULTADOS / nome).write_text(json.dumps(_limpo(conteudo), ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _curva(a):
    arquivos = a.arquivo or baixar_estrela(a.tic, a.setor, CRU, ORIGEM)
    if not arquivos:
        raise FileNotFoundError("nenhuma curva de luz para essa estrela nesses setores")
    return juntar([ler(x) for x in arquivos])


def comando_procurar(a):
    curva = _curva(a)
    for sinal in procurar(curva, quantos=a.quantos):
        testes, extras, _ = triar(curva, sinal)
        fisica = nota_fisica(testes)
        print(
            f"período {sinal.periodo:.5f} ± {sinal.erro_periodo:.5f} dias | queda {sinal.profundidade * 1e6:.0f} ppm | {extras['raio_terras']:.1f} raios da Terra | passou em {fisica['passou']} de {fisica['feitos']} testes"
        )
        for t in testes:
            print(f"  {'sem dados' if t.passou is None else 'passou' if t.passou else 'não passou'}: {t.pergunta}")
        if a.lacrar:
            lacrar(
                {
                    "tic": sinal.tic,
                    "feita_em": datetime.now(UTC).isoformat(timespec="seconds"),
                    "versao": __version__,
                    "periodo": sinal.periodo,
                    "quedas": proximos(sinal, datetime.now(UTC), curva.estrela.ra, curva.estrela.dec),
                },
                LIVRO,
            )


def comando_reencontro(a):
    prova = prova_do_reencontro(CRU, ORIGEM)
    gravar("reencontro.json", prova)
    for x in prova["planetas"]:
        achado = x["sinal"]["periodo"] if x["sinal"] else None
        print(f"{'achou' if x['achou'] else 'não achou'} {x['nome']}: publicado {x['periodo_publicado']}, encontrado {achado}")
    return 0 if prova["passou"] else 1


def comando_cegas(a):
    prova = prova_as_cegas(CRU, ORIGEM, quantas=a.quantas, semente=a.semente)
    gravar("cegas.json", prova)
    print(f"com planeta: achou {prova['achou']} de {prova['com_planeta']}; sem planeta conhecido: {prova['sinais_aprovados']} sinais aprovados em {prova['sem_planeta']}")


def comando_investigar(a):
    (RESULTADOS / "investigados").mkdir(parents=True, exist_ok=True)
    for tic in a.tic:
        gravar(f"investigados/{tic}.json", investigar(tic, CRU, ORIGEM))
        print(tic, "pronto", flush=True)


def comando_treinar(a):
    exemplos = carregar("dados/exemplos.jsonl.gz")
    modelo, maquina = prova_do_modelo(exemplos), maquina_do_tempo(exemplos)
    gravar("modelo.json", modelo)
    gravar("maquina.json", maquina)
    print(f"modelo: AUC {modelo['modelo']['auc']['valor']:.3f}; regra simples: {modelo['regra']['auc']['valor']:.3f}")
    print(f"máquina do tempo: {maquina['acertos']} de {maquina['total']} planetas; {maquina['impostores_apontados']} de {maquina['impostores']} impostores")


def comando_fichas(a):
    (RESULTADOS / "estrelas").mkdir(parents=True, exist_ok=True)
    exemplos = carregar("dados/exemplos.jsonl.gz")
    for tic in a.tic or ESTRELAS:
        try:
            ficha = fazer(tic, CRU, ORIGEM, exemplos)
        except (SemAcesso, ValueError) as erro:
            print(tic, "ficou de fora:", erro, flush=True)
            continue
        gravar(f"estrelas/{tic}.json", ficha)
        print(tic, "feita:", ficha["nome"], f"{ficha['sinal']['periodo']:.6f}", ficha["previsao_do_passado"], flush=True)


def comando_lacrar(a):
    ja = {f["previsao"]["tic"] for f in ler_livro(LIVRO)}
    for caminho in sorted((RESULTADOS / "estrelas").glob("*.json")):
        ficha = json.loads(caminho.read_text(encoding="utf-8"))
        if ficha["tic"] in ja or not pode_lacrar(ficha):
            print(ficha["tic"], "não lacrada")
            continue
        s = ficha["sinal"]
        previsao = {"tic": ficha["tic"], "nome": ficha["nome"], "feita_em": datetime.now(UTC).isoformat(timespec="seconds"), "versao": __version__, "periodo": s["periodo"]}
        previsao |= {"erro_periodo": s["erro_periodo"], "t0_btjd": s["t0"], "setores": ficha["setores_usados"], "quedas": ficha["quedas"]}
        lacrar(previsao, LIVRO)
        print(ficha["tic"], ficha["nome"], "lacrada")


def comando_publicados(a):
    nomes = {"TOI-700", "WASP-18", "WASP-121", "LHS 3844", "KELT-9", "HD 39091"}
    gravar("publicados.json", {"planetas": [p for p in consultar(PLANETAS, "planetas.csv", CRU, ORIGEM) if p["hostname"] in nomes]})


def comando_plantar(a):
    if a.sorteadas:
        sorteio = json.loads((RESULTADOS / "cegas.json").read_text(encoding="utf-8"))
        quietas = [x for x in sorteio["estrelas"] if x["grupo"] == "sem" and not x.get("sinal") and "erro" not in x][: a.sorteadas]
        curvas = [juntar([ler(c) for c in baixar_estrela(x["tic"], [x["setor"]], CRU, ORIGEM)]) for x in quietas]
    else:
        curvas = [_curva(a)]
    linhas = campanha(curvas, a.quantidade, a.semente)
    gravar("plantados.json", {"semente": a.semente, "estrelas": len(curvas), "plantados": linhas, "mapa": mapa(linhas)})
    print(f"achou {sum(x['achou'] for x in linhas)} de {len(linhas)}")


def comando_catalogos(a):
    print(len(consultar(CANDIDATOS, "toi.csv", CRU, ORIGEM)), "candidatos;", len(consultar(PLANETAS, "planetas.csv", CRU, ORIGEM)), "planetas confirmados")


def comando_conferir(a):
    livro = ler_livro(LIVRO)
    quebrada = conferir(livro)
    print(f"{len(livro)} previsões, lacres intactos" if quebrada is None else f"lacre quebrado na previsão {quebrada}")
    return 0 if quebrada is None else 1


def principal(argumentos=None):
    p = argparse.ArgumentParser(prog="sidereus", description="Procura planetas nos dados do TESS")
    partes = p.add_subparsers(dest="comando", required=True)

    def novo(nome, funcao, ajuda, estrela=False):
        s = partes.add_parser(nome, help=ajuda)
        s.set_defaults(funcao=funcao)
        if estrela:
            s.add_argument("--tic", type=int)
            s.add_argument("--setor", type=int, nargs="+", default=[])
            s.add_argument("--arquivo", nargs="+")
        return s

    s = novo("procurar", comando_procurar, "procura planetas em uma estrela", True)
    s.add_argument("--quantos", type=int, default=1)
    s.add_argument("--lacrar", action="store_true")
    novo("reencontro", comando_reencontro, "reencontra três planetas conhecidos sem saber o período")
    s = novo("cegas", comando_cegas, "testa em estrelas sorteadas, com e sem planeta")
    s.add_argument("--quantas", type=int, default=100)
    s.add_argument("--semente", type=int, default=2027)
    novo("amostras", lambda a: guardar_amostras(CRU, ORIGEM, "tests/ceu_real"), "guarda as curvas reais usadas nos testes")
    s = novo("plantar", comando_plantar, "planta planetas falsos e mede quantos acha", True)
    s.add_argument("--quantidade", type=int, default=200)
    s.add_argument("--semente", type=int, default=0)
    s.add_argument("--sorteadas", type=int, default=0)
    s = novo("investigar", comando_investigar, "junta tudo que se sabe de uma estrela")
    s.add_argument("--tic", type=int, nargs="+", required=True)
    s = novo("coletar", lambda a: coletar(CRU, ORIGEM, "dados/exemplos.jsonl.gz", limite=a.limite), "mede as estrelas que treinam o modelo")
    s.add_argument("--limite", type=int)
    s = novo("indexar", lambda a: indexar(range(a.de, a.ate + 1), CRU, ORIGEM), "guarda quais estrelas cada setor observou")
    s.add_argument("--de", type=int, default=1)
    s.add_argument("--ate", type=int, default=96)
    novo("treinar", comando_treinar, "treina o modelo e roda a máquina do tempo")
    s = novo("fichas", comando_fichas, "faz a página de cada estrela")
    s.add_argument("--tic", type=int, nargs="+")
    novo("lacrar", comando_lacrar, "publica as previsões com lacre")
    novo("exominer", lambda a: print(casar(RESULTADOS)), "liga as notas do ExoMiner++ às estrelas")
    novo("publicados", comando_publicados, "guarda as medidas publicadas que o site mostra")
    novo("catalogos", comando_catalogos, "baixa os catálogos da NASA")
    novo("conferir", comando_conferir, "confere os lacres das previsões")
    a = p.parse_args(argumentos)
    if hasattr(a, "arquivo") and not a.arquivo and not (a.tic and a.setor) and not getattr(a, "sorteadas", 0):
        p.error("informe --arquivo ou --tic com --setor")
    try:
        return a.funcao(a) or 0
    except (SemAcesso, FileNotFoundError, ValueError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
