from pathlib import Path

import pytest

from sidereus.curva import juntar
from sidereus.provas import REENCONTRO, abrir_amostra, reencontrar, sortear

PASTA = Path(__file__).parent / "ceu_real"


@pytest.mark.parametrize("alvo", REENCONTRO, ids=lambda a: a["nome"])
def test_reencontra_planeta_na_luz_real_do_tess(alvo):
    curva = juntar([abrir_amostra(PASTA / f"{alvo['tic']}_s{s:02d}.npz") for s in alvo["setores"]])
    resultado = reencontrar(curva, alvo["periodo"])
    assert resultado["achou"], resultado["sinal"]
    assert resultado["fisica"]["reprovado_em"] == []


def test_sorteio_as_cegas_nao_repete_nem_mistura():
    candidatos = [{"tid": str(t), "toi": f"{t}.01", "tfopwg_disp": "CP" if t < 20 else "FP", "pl_orbper": "3.1", "pl_trandep": ""} for t in range(40)]
    candidatos.append({**candidatos[0], "tid": str(REENCONTRO[0]["tic"])})
    setores = {1: dict.fromkeys(range(60), "a"), 2: dict.fromkeys([*range(30, 80), REENCONTRO[0]["tic"]], "b")}
    com, sem, _ = sortear(candidatos, setores, 15, 1)
    assert (com, sem) == sortear(candidatos, setores, 15, 1)[:2]
    assert {t for t, _ in com} <= set(range(20)) and len(com) == 15
    assert {t for t, _ in sem} <= set(range(40, 80))
