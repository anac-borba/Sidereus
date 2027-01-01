import hashlib
import json
from datetime import UTC, datetime

import numpy as np
import pytest

from sidereus import fontes
from sidereus.__main__ import principal
from sidereus.atributos import NOMES, VIZINHAS, extrair, tabela
from sidereus.busca import procurar
from sidereus.modelo import Vazamento, avaliar, conferir_datas, conferir_estrelas, regra_simples, separar, treinar
from sidereus.previsoes import conferir, lacrar, ler, proximos

from .ceu_falso import curva_falsa, gravar_fits


def exemplos(n=240, semente=0):
    sorte = np.random.default_rng(semente)
    y = sorte.integers(0, 2, n)
    x = sorte.normal(size=(n, len(NOMES) + 92))
    x[:, 3] += 1.5 * (1 - y)
    return x, y, np.arange(n) // 2


def test_mesma_estrela_nunca_fica_no_treino_e_na_prova():
    _, _, tics = exemplos()
    treino, prova = separar(tics)
    assert not set(tics[treino]) & set(tics[prova])
    with pytest.raises(Vazamento):
        conferir_estrelas([1, 2], [2, 3])


def test_maquina_do_tempo_recusa_informacao_de_2026():
    x, y, tics = exemplos()
    datas = ["2025-06-01"] * len(y)
    assert treinar(x, y, tics, datas=datas, corte="2025-12-31").corte == "2025-12-31"
    datas[17] = "2026-01-02"
    with pytest.raises(Vazamento):
        treinar(x, y, tics, datas=datas, corte="2025-12-31")
    with pytest.raises(Vazamento):
        treinar(x, y, tics, corte="2025-12-31")
    with pytest.raises(Vazamento):
        conferir_datas([None], "2025-12-31")


def test_modelo_aprende_e_a_nota_e_calibrada():
    x, y, tics = exemplos(1200)
    treino, prova = separar(tics)
    nota = treinar(x[treino], y[treino], tics[treino]).nota(x[prova])
    r = avaliar(y[prova], nota, tics[prova], sorteios=100)
    assert r["auc"]["de"] > 0.7
    assert all(abs(f["prometido"] - f["aconteceu"]) < 0.25 for f in r["calibracao"] if f["quantos"] >= 30)


def test_atributos_e_regra_simples():
    curva = curva_falsa()
    item = extrair(curva, procurar(curva)[0])
    x = tabela([item])
    assert x.shape == (1, len(NOMES) + 92 + 3 + len(VIZINHAS))
    assert item["perto"].min() == pytest.approx(-1, abs=0.35)
    assert regra_simples(x)[0] == 1


def test_lacre_denuncia_previsao_alterada(tmp_path):
    livro = tmp_path / "livro.jsonl"
    for i in range(3):
        lacrar({"tic": i, "periodo": 1.5 + i}, livro)
    assert conferir(ler(livro)) is None
    livro.write_text(livro.read_text().replace('"periodo":2.5', '"periodo":2.6'))
    assert conferir(ler(livro)) == 1
    with pytest.raises(ValueError):
        lacrar({"tic": 9}, livro)


def test_erro_da_previsao_cresce_com_o_tempo():
    sinal = procurar(curva_falsa())[0]
    perto, longe = (proximos(sinal, datetime(ano, 1, 1, tzinfo=UTC), 84.3, -80.5, 1)[0] for ano in (2019, 2027))
    assert longe["erro_horas"] > 5 * perto["erro_horas"]
    assert perto["util"]


def test_cada_arquivo_baixado_fica_registrado(tmp_path, monkeypatch):
    monkeypatch.setattr(fontes, "_abrir", lambda url: b"luz")
    origem = tmp_path / "origem.jsonl"
    fontes.baixar("https://exemplo/a.fits", tmp_path / "a.fits", origem)
    fontes.baixar("https://exemplo/a.fits", tmp_path / "a.fits", origem)
    linhas = [json.loads(x) for x in origem.read_text().splitlines()]
    assert len(linhas) == 1 and linhas[0]["sha256"] == hashlib.sha256(b"luz").hexdigest()
    assert fontes.conferir(tmp_path, origem) == []
    (tmp_path / "a.fits").write_bytes(b"trocado")
    assert fontes.conferir(tmp_path, origem) == ["a.fits"]


def test_endereco_do_arquivo_no_tess():
    nome = "tess2018206045859-s0001-0000000261136679-0120-s_lc.fits"
    assert fontes.caminho_no_balde(nome).endswith("/tid/s0001/0000/0002/6113/6679/" + nome)
    with pytest.raises(ValueError):
        fontes.caminho_no_balde("../segredo")


def test_linha_de_comando_de_ponta_a_ponta(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    gravar_fits("estrela.fits", curva_falsa())
    assert principal(["procurar", "--arquivo", "estrela.fits", "--lacrar"]) == 0
    assert "passou em 8 de 8" in capsys.readouterr().out
    assert principal(["conferir"]) == 0
    assert principal(["plantar", "--arquivo", "estrela.fits", "--quantidade", "2"]) == 0
    assert json.loads((tmp_path / "resultados/plantados.json").read_text())["mapa"]


def test_indice_devolve_o_mesmo_nome_de_arquivo(tmp_path, monkeypatch):
    nomes = [f"tess2018206045859-s0001-{t:016d}-0120-s_lc.fits" for t in (261136679, 5, 99)]
    monkeypatch.setattr(fontes, "_listar_no_balde", lambda s: nomes)
    fontes.indexar([1], tmp_path, tmp_path / "o.jsonl", tmp_path / "indice")
    assert sorted(fontes.arquivos_do_setor(1, tmp_path, tmp_path / "o.jsonl", tmp_path / "indice").values()) == sorted(nomes)
