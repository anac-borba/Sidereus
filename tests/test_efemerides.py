import numpy as np
import pytest

from sidereus.efemerides import CicloPerdido, ligar, prever_o_ultimo

from .ceu_falso import curva_falsa


def setores(inicios, periodo=2.7123, t0=1326.1, **k):
    return [curva_falsa(periodo=periodo, t0=t0, razao=0.1, ruido=6e-4, semente=i, inicio=x, setor=i + 1, **k) for i, x in enumerate(inicios)]


def test_liga_setores_separados_por_anos_sem_perder_a_conta():
    sinal, usados, tempos = ligar(setores([1325.3, 1352.9, 2040.0, 3100.0]))
    assert usados == [1, 2, 3, 4] and tempos > 25
    assert abs(sinal.periodo - 2.7123) < 5 * sinal.erro_periodo
    assert sinal.erro_periodo < 2e-6
    n = np.round((4700 - 1326.1) / 2.7123)
    k = np.round((1326.1 + n * 2.7123 - sinal.t0) / sinal.periodo)
    assert abs(sinal.t0 + k * sinal.periodo - 1326.1 - n * 2.7123) * 1440 < 5


def test_previsao_do_ultimo_setor_acerta():
    r = prever_o_ultimo(setores([1325.3, 2040.0, 3100.0]))
    assert r["sigmas"] < 4 and abs(r["diferenca_minutos"]) < 10


def test_recusa_quando_a_conta_de_voltas_fica_incerta():
    with pytest.raises(CicloPerdido):
        ligar([curva_falsa(periodo=6.3, razao=0.025, t0=1327, inicio=1325.3), curva_falsa(periodo=6.3, razao=0.025, t0=1327, inicio=4300.0, semente=3, setor=2)])
