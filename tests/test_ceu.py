from dataclasses import replace
from datetime import UTC, datetime

import numpy as np
import pytest

from sidereus.busca import procurar
from sidereus.curva import agrupar, ler, limpar
from sidereus.injecao import campanha, intervalo, mapa
from sidereus.transito import brilho, curva_modelo
from sidereus.triagem import nota_fisica, triar

from .ceu_falso import curva_falsa, gravar_fits


def reprovados(curva):
    sinal = procurar(curva)[0]
    return nota_fisica(triar(curva, sinal)[0])["reprovado_em"]


@pytest.mark.parametrize("z,razao", [(0.0, 0.1), (0.5, 0.1), (0.95, 0.1), (1.05, 0.1), (1.0, 0.05), (0.3, 0.02)])
def test_modelo_bate_com_a_formula_exata_do_disco_uniforme(z, razao):
    if z <= 1 - razao:
        area = razao**2
    else:
        a = np.arccos((z**2 + razao**2 - 1) / (2 * z * razao))
        b = np.arccos((z**2 + 1 - razao**2) / (2 * z))
        area = (razao**2 * a + b - 0.5 * np.sqrt((-z + razao + 1) * (z + razao - 1) * (z - razao + 1) * (z + razao + 1))) / np.pi
    assert 1 - brilho(z, razao, 0, 0, aneis=4000)[0] == pytest.approx(area, rel=0.01)


@pytest.mark.parametrize("periodo,razao,ruido,t0", [(3.7, 0.03, 8e-4, 1326.9), (0.941, 0.097, 3e-4, 1325.9), (6.268, 0.0168, 2.2e-4, 1326.5), (9.7, 0.025, 8e-4, 1328.0)])
def test_acha_o_periodo_certo(periodo, razao, ruido, t0):
    sinal = procurar(curva_falsa(periodo=periodo, razao=razao, ruido=ruido, t0=t0))[0]
    assert abs(sinal.periodo - periodo) < max(5 * sinal.erro_periodo, 1e-3)


def test_nao_inventa_planeta_em_estrela_vazia():
    falsos = sum(bool(procurar(curva_falsa(razao=0, semente=100 + i, variacao=3e-3, ruido=4e-4))) for i in range(20))
    assert falsos <= 1


def test_limpeza_nao_deixa_resto_da_variacao_da_estrela():
    limpa = agrupar(limpar(curva_falsa(razao=0, ruido=1e-9, variacao=3e-3), corte_acima=1e9), 60)
    assert np.abs(limpa.fluxo - 1).max() < 2e-5


def test_planeta_passa_e_impostores_caem_pelo_motivo_certo():
    assert reprovados(curva_falsa()) == []
    vazia = curva_falsa(razao=0, semente=3)
    t = vazia.tempo
    segunda = 1 - (1 - curva_modelo(t, 2.4, 1327.2, 0.3, 0.75)) * 0.4
    assert "segunda_queda" in reprovados(replace(vazia, fluxo=vazia.fluxo * curva_modelo(t, 2.4, 1326, 0.45, 0.75) * segunda))
    vizinha = (1 - curva_modelo(t, 3.1, 1326, 0.3)) * 0.05
    assert reprovados(replace(vazia, fluxo=vazia.fluxo * (1 - vizinha), centro_x=vazia.centro_x + vizinha * 1.2)) == ["deslocamento"]
    alterna = curva_modelo(t, 6.2, 1326, 0.05) * curva_modelo(t, 6.2, 1329.1, 0.035)
    assert reprovados(replace(vazia, fluxo=vazia.fluxo * alterna)) == ["pares_impares"]


def test_le_arquivo_no_formato_do_tess_e_descarta_medida_ruim(tmp_path):
    curva = curva_falsa()
    gravar_fits(tmp_path / "a.fits", curva, ruins=(5, 6))
    lida = ler(tmp_path / "a.fits")
    assert len(lida) == len(curva) - 2
    assert lida.estrela.tic == 100
    assert procurar(lida)[0].periodo == pytest.approx(3.7, abs=0.005)


def test_planetas_plantados_grandes_aparecem_e_pequenos_somem():
    vazia = curva_falsa(razao=0, semente=8)
    grandes = campanha([vazia], 8, raios=(8, 12), periodos=(1, 6))
    pequenos = campanha([vazia], 8, raios=(0.5, 0.8), periodos=(1, 6))
    assert sum(x["achou"] for x in grandes) >= 7
    assert sum(x["achou"] for x in pequenos) <= 1
    assert sum(c["plantados"] for c in mapa(grandes)) == 8


def test_intervalo_de_confianca():
    baixo, alto = intervalo(5, 10)
    assert baixo == pytest.approx(0.2366, abs=1e-3) and alto == pytest.approx(0.7634, abs=1e-3)
    assert intervalo(0, 0) == (None, None)


def test_erro_informado_bate_com_o_erro_real():
    sorte = np.random.default_rng(5)
    desvios = []
    for i in range(15):
        periodo = sorte.uniform(1, 7)
        sinal = procurar(curva_falsa(periodo=periodo, t0=1325.3 + sorte.uniform(0, periodo), semente=i, ruido=4e-4))[0]
        desvios.append((sinal.periodo - periodo) / sinal.erro_periodo)
    assert 0.5 < np.sqrt(np.mean(np.square(desvios))) < 1.8


def test_hora_na_terra_bate_com_o_astropy():
    from astropy import units as u
    from astropy.coordinates import EarthLocation, SkyCoord
    from astropy.time import Time

    from sidereus.previsoes import para_btjd, para_data

    quando = datetime(2026, 3, 20, 12, tzinfo=UTC)
    centro = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    for ra, dec in ((0.0, 0.0), (180.0, 0.0), (84.3, -80.5)):
        t = Time("2026-03-20T12:00:00", scale="utc", location=centro)
        certo = (t.tdb + t.light_travel_time(SkyCoord(ra, dec, unit="deg"), "barycentric", ephemeris="builtin")).jd - 2457000
        assert para_btjd(quando, ra, dec) == pytest.approx(certo, abs=1 / 86400)
        assert abs((datetime.fromisoformat(para_data(certo, ra, dec)) - quando).total_seconds()) <= 2


def test_centro_da_luz_vira_posicao_no_ceu(tmp_path):
    from astropy.io import fits

    from sidereus.curva import para_o_ceu

    curva = curva_falsa()
    gravar_fits(tmp_path / "a.fits", curva)
    with fits.open(tmp_path / "a.fits") as aberto:
        imagem = fits.ImageHDU(np.zeros((11, 11), dtype=np.int32))
        imagem.header.update({"PC1_1": 0.0, "PC1_2": -1.0, "PC2_1": 1.0, "PC2_2": 0.0, "CDELT1": -21 / 3600, "CDELT2": 21 / 3600})
        aberto.append(imagem)
        aberto.writeto(tmp_path / "b.fits")
    with fits.open(tmp_path / "b.fits") as aberto:
        assert para_o_ceu(aberto) @ np.array([1.0, 0.0]) == pytest.approx([0.0, 1.0])
        assert para_o_ceu(aberto) @ np.array([0.0, 1.0]) == pytest.approx([1.0, 0.0])
