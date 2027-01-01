from datetime import UTC, datetime, timedelta

import numpy as np

from .busca import tempos_de_transito
from .curva import agrupar, dentro, ler, limpar
from .fontes import INDICE, arquivos_do_setor, baixar_estrela

DURA = timedelta(days=28)


def janelas(indice=INDICE):
    inicios = {}
    for caminho in sorted(indice.glob("*.npz")):
        with np.load(caminho) as z:
            inicios[int(caminho.stem)] = datetime.strptime(str(z["inicio"]), "%Y%j%H%M%S").replace(tzinfo=UTC)
    return {s: (i, min(inicios.get(s + 1, i + DURA), i + DURA)) for s, i in inicios.items()}


def setor_em(quando, setores):
    return next((s for s, (de, ate) in setores.items() if de <= quando < ate), None)


def medir_queda(curva, previsao, queda):
    periodo, t0, duracao = previsao["periodo"], queda["meio_btjd"], queda["duracao_horas"] / 24
    limpa = agrupar(limpar(curva, 1.0, dentro(curva.tempo, periodo, t0, duracao, 2.5)), 5.0)
    return next(((m, e) for n, m, e in tempos_de_transito(limpa, periodo, t0, duracao) if n == 0), None)


def julgar(queda, medida):
    diferenca, erro = (medida[0] - queda["meio_btjd"]) * 1440, float(np.hypot(queda["erro_horas"] * 60, medida[1] * 1440))
    return {"estado": "acertou" if abs(diferenca) <= 3 * erro else "errou", "diferenca_minutos": round(diferenca, 2), "erro_minutos": round(erro, 2)}


def vigiar(livro, antes, pasta, origem, agora=None, setores=None):
    agora = agora or datetime.now(UTC)
    setores = janelas() if setores is None else setores
    prontas = {(x["lacre"], x["orbita"]): x for x in antes if x["estado"] != "aguardando"}
    saida, curvas = [], {}
    for folha in livro:
        p = folha["previsao"]
        for q in p["quedas"]:
            chave = (folha["lacre"], q["orbita"])
            quando = datetime.fromisoformat(q["meio_utc"])
            if quando > agora:
                continue
            linha = {"lacre": folha["lacre"], "tic": p["tic"], "orbita": q["orbita"], "meio_utc": q["meio_utc"]}
            setor = setor_em(quando, setores)
            if chave in prontas:
                saida.append(prontas[chave])
            elif setor is None:
                saida.append({**linha, "estado": "aguardando"})
            elif p["tic"] not in arquivos_do_setor(setor, pasta, origem):
                saida.append({**linha, "setor": setor, "estado": "sem_observacao"})
            else:
                if (p["tic"], setor) not in curvas:
                    curvas[p["tic"], setor] = ler(baixar_estrela(p["tic"], [setor], pasta, origem)[0])
                medida = medir_queda(curvas[p["tic"], setor], p, q)
                saida.append({**linha, "setor": setor, **(julgar(q, medida) if medida else {"estado": "sem_medida"})})
    return saida


def vencidas(livro, agora=None):
    agora = agora or datetime.now(UTC)
    ultimas = {}
    for folha in livro:
        ultimas[folha["previsao"]["tic"]] = max(datetime.fromisoformat(q["meio_utc"]) for q in folha["previsao"]["quedas"])
    return {tic for tic, quando in ultimas.items() if quando <= agora}
