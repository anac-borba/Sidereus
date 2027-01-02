import gzip
import json
from dataclasses import replace
from datetime import UTC, datetime

import numpy as np

from sidereus import conferencia, varredura, vigilia, vizinhas
from sidereus.atributos import VIZINHAS, extrair
from sidereus.busca import procurar
from sidereus.injecao import comparar_setores
from sidereus.previsoes import proximos
from sidereus.transito import curva_modelo
from sidereus.vizinhas import comparar, outra_estrela

from .ceu_falso import curva_falsa, gravar_fits

SOZINHA = [0.0, 0.0, 10.0, 1.0, 2.0, 0.0, None, 10.0, 0.8]
VIZINHA = [1.5, 0.0, 12.0, 1.0, None, 0.0, None, 1.0, 1.2]


def medir(curva):
    sinal = procurar(curva)[0]
    item = extrair(curva, sinal)
    return item | {"sinal": sinal.como_dict(), "magnitude": 10.0}


def test_diz_quando_a_queda_vem_da_vizinha():
    vazia = curva_falsa(razao=0, semente=3)
    fundo = 10 ** (-0.8) * np.exp(-0.5 * 1.5**2)
    parte = fundo / (1 + fundo)
    queda = (1 - curva_modelo(vazia.tempo, 3.1, 1326, 0.35)) * parte
    culpada = replace(vazia, fluxo=vazia.fluxo * (1 - queda), centro_x=vazia.centro_x - queda * 1.5 * (1 - parte))
    valores = comparar(medir(culpada), [SOZINHA, VIZINHA])
    assert len(valores) == len(VIZINHAS)
    assert outra_estrela(valores) == ["uma vizinha explica melhor"]
    assert outra_estrela(comparar(medir(curva_falsa(periodo=3.1, t0=1326)), [SOZINHA, VIZINHA])) == []


def test_dupla_conhecida_com_o_mesmo_ritmo_derruba_o_sinal():
    dupla = [*VIZINHA[:6], 1 / 6.2, *VIZINHA[7:]]
    assert "há uma dupla de estrelas com o mesmo ritmo" in outra_estrela(comparar(medir(curva_falsa(periodo=3.1, t0=1326)), [SOZINHA, dupla]))


def test_mesmo_ritmo_em_estrelas_diferentes_e_defeito_do_telescopio():
    def linha(tic, periodo, t0, setores=(1, 2, 3)):
        return {"tic": tic, "setores": list(setores), "sinal": {"periodo": periodo, "t0": t0, "duracao": 0.1}}

    linhas = [linha(1, 3.0, 1326.0), linha(2, 3.001, 1326.01), linha(3, 3.0, 1327.2), linha(4, 5.0, 1326.0), linha(5, 3.0, 1326.0, (9, 10, 11))]
    assert varredura.repetidos(linhas) == {1, 2}


def test_sorteio_deixa_setores_para_conferir():
    por_setor = {s: dict.fromkeys(range(30 if s < 6 else 5), "a") for s in range(1, 9)}
    estrelas, universo = varredura.sortear(10, 1, {3}, por_setor)
    assert universo == 29 and len(estrelas) == 10 and 3 not in {e["tic"] for e in estrelas}
    assert all(len(e["setores"]) == 3 and e["outros"] and not set(e["setores"]) & set(e["outros"]) for e in estrelas)
    assert varredura.juntos([1, 10, 30, 31, 32, 60]) == [30, 31, 32]


def test_so_confirma_o_que_volta_em_dados_novos(tmp_path, monkeypatch):
    for setor, inicio, razao in ((1, 1325.3, 0.03), (2, 1353.3, 0.03), (3, 1381.3, 0.03), (4, 1409.3, 0.03), (5, 1409.3, 0.0)):
        gravar_fits(tmp_path / f"{setor}.fits", curva_falsa(razao=razao, inicio=inicio, setor=setor, semente=setor))
    monkeypatch.setattr(varredura, "baixar_estrela", lambda tic, setores, pasta, origem: [tmp_path / f"{s}.fits" for s in setores])
    assert varredura.confirmar({"tic": 100, "setores": [1, 2, 3], "outros": [4]}, None, None)["voltou"]
    assert not varredura.confirmar({"tic": 100, "setores": [1, 2, 3], "outros": [5]}, None, None)["voltou"]


def test_olhar_guarda_o_que_a_peneira_precisa(tmp_path, monkeypatch):
    for setor, inicio in ((1, 1325.3), (2, 1353.3), (3, 1381.3)):
        gravar_fits(tmp_path / f"{setor}.fits", curva_falsa(inicio=inicio, setor=setor))
    monkeypatch.setattr(varredura, "caminho_no_balde", lambda a: a)
    monkeypatch.setattr(varredura, "baixar", lambda url, destino, origem: destino)
    linha = varredura.olhar(({"tic": 100, "setores": [1, 2, 3], "outros": [4]}, ["1.fits", "2.fits", "3.fits"], str(tmp_path), ""))
    assert "erro" not in linha and abs(linha["sinal"]["periodo"] - 3.7) < 0.01 and len(linha["fonte"]) == 5
    with gzip.open(tmp_path / "x.gz", "wt") as saida:
        saida.write(json.dumps(linha, default=float))


def test_vigilia_julga_a_previsao_com_a_luz_nova(tmp_path, monkeypatch):
    antiga, nova = curva_falsa(), curva_falsa(inicio=1381.3, setor=3, semente=9)
    gravar_fits(tmp_path / "n.fits", nova)
    sinal = procurar(antiga)[0]
    quedas = proximos(sinal, datetime(2018, 9, 25, tzinfo=UTC), 84.3, -80.5, 3)
    folha = {"lacre": "x", "previsao": {"tic": 100, "periodo": sinal.periodo, "quedas": quedas}}
    setores = {3: (datetime(2018, 9, 20, tzinfo=UTC), datetime(2018, 10, 18, tzinfo=UTC))}
    monkeypatch.setattr(vigilia, "arquivos_do_setor", lambda *a: {100: "n"})
    monkeypatch.setattr(vigilia, "baixar_estrela", lambda *a: [tmp_path / "n.fits"])
    r = vigilia.vigiar([folha], [], None, None, datetime(2018, 11, 1, tzinfo=UTC), setores)
    assert [x["estado"] for x in r] == ["acertou"] * 3
    deslocada = {**folha, "previsao": {**folha["previsao"], "quedas": [{**q, "meio_btjd": q["meio_btjd"] + 0.03} for q in quedas]}}
    assert vigilia.vigiar([deslocada], [], None, None, datetime(2018, 11, 1, tzinfo=UTC), setores)[0]["estado"] == "errou"
    assert vigilia.vigiar([folha], [], None, None, datetime(2018, 11, 1, tzinfo=UTC), {})[0]["estado"] == "aguardando"
    assert vigilia.vencidas([folha], datetime(2018, 11, 1, tzinfo=UTC)) == {100}


def test_mais_setores_mostram_planeta_menor():
    estrelas = [[curva_falsa(razao=0, inicio=1325.3 + 28 * k, setor=k + 1, semente=40 + k, ruido=6e-4) for k in range(3)]]
    linhas = comparar_setores(estrelas, 6, raios=(1.9, 2.3), periodos=(2, 5), trabalhadores=2)
    um, tres = (sum(x["tentativas"][i]["achou"] for x in linhas) for i in (0, 1))
    assert tres >= um and tres >= 4
    assert all(x["tentativas"][1]["forca"] > x["tentativas"][0]["forca"] for x in linhas)


def test_queda_tem_que_ser_igual_em_cada_setor():
    def medidas(*quedas, forca=6.0):
        return [{"setor": i, "queda_ppm": q, "sinal_ruido": forca * q / 300} for i, q in enumerate(quedas)]

    assert varredura.constante(medidas(300, 320, 290))
    assert not varredura.constante(medidas(900, 20, 15))
    assert not varredura.constante(medidas(300, -40, 310))


def test_peneira_inteira_com_planeta_impostor_e_controle(tmp_path, monkeypatch):
    sorte, rotulados = np.random.default_rng(3), []
    base = medir(curva_falsa())
    for t in range(160):
        planeta = bool(t % 2)
        numeros = np.array(base["numeros"]) + sorte.normal(0, 0.1, len(base["numeros"]))
        numeros[5] += 0 if planeta else 8
        rotulados.append({"tic": t, "rotulo": {"planeta": planeta}, "numeros": numeros, "toda": base["toda"], "perto": base["perto"], "fonte": base["fonte"]})
    for setor in range(1, 5):
        gravar_fits(tmp_path / f"{setor}.fits", curva_falsa(inicio=1325.3 + 28 * (setor - 1), setor=setor, semente=setor))
    monkeypatch.setattr(varredura, "caminho_no_balde", lambda a: a)
    monkeypatch.setattr(varredura, "baixar", lambda url, destino, origem: tmp_path / "copia" / destino.name)
    monkeypatch.setattr(varredura, "baixar_estrela", lambda tic, setores, pasta, origem: [tmp_path / f"{s}.fits" for s in setores])
    monkeypatch.setattr(conferencia, "baixar_estrela", lambda tic, setores, pasta, origem: [tmp_path / f"{s}.fits" for s in setores])
    monkeypatch.setattr(varredura, "_conhecidas", lambda *a: (set(), []))
    monkeypatch.setattr(
        varredura, "consultar", lambda *a: [{"kepler_name": "", "kepoi_name": "K1", "koi_disposition": "CANDIDATE", "koi_period": "3.7", "ra": "84.3", "dec": "-80.5"}]
    )
    monkeypatch.setattr(varredura, "carregar", lambda *a: rotulados)
    monkeypatch.setattr(varredura, "guardar", lambda estrelas, arquivo: {e["tic"]: [SOZINHA] for e in estrelas})
    linhas = []
    for tic, extra in ((100, {}), (100, {"controle": [3.7]})):
        (tmp_path / "copia").mkdir(exist_ok=True)
        for s in (1, 2, 3):
            (tmp_path / "copia" / f"{s}.fits").write_bytes((tmp_path / f"{s}.fits").read_bytes())
        linhas.append(varredura.olhar(({"tic": tic, "setores": [1, 2, 3], "outros": [4], **extra}, ["1.fits", "2.fits", "3.fits"], str(tmp_path), "")))
    linhas[1]["tic"] = 101
    monkeypatch.setattr(varredura, "repetidos", lambda x: set())
    with gzip.open(tmp_path / "v.gz", "wt") as saida:
        saida.write("\n".join(json.dumps(x, default=float) for x in linhas))
    r = varredura.peneirar([tmp_path / "v.gz"], tmp_path, None)
    assert r["funil"]["aprovadas_na_fisica"] == 1 and r["funil"]["voltaram_em_dados_novos"] == 1
    assert r["controle"]["voltaram_em_dados_novos"] == 1 and r["candidatos"][0]["tic"] == 100
    assert r["funil"]["resistiram_a_conferencia"] == 1 and varredura.resistiu(r["candidatos"][0])
    assert r["candidatos"][0]["ja_vista"]["nome"] == "K1"


def test_consulta_ao_gaia_junta_as_duas_tabelas(tmp_path, monkeypatch):
    estrela = {
        "source_id": "7",
        "ra": "84.3",
        "dec": "-80.5",
        "phot_rp_mean_mag": "10",
        "phot_g_mean_mag": "10.4",
        "ruwe": "1",
        "rv_amplitude_robust": "",
        "non_single_star": "0",
        "parallax": "5",
        "bp_rp": "0.8",
    }

    linha = {"tic": "9", "alvo_ra": "84.3", "alvo_dec": "-80.5", **estrela}
    monkeypatch.setattr(vizinhas, "perguntar_em_lote", lambda adql, estrelas=(): [linha] if estrelas else [{"source_id": "7", "frequency": "0.25"}])
    r = vizinhas.guardar([{"tic": 9, "ra": 84.3, "dec": -80.5}], tmp_path / "v.gz")
    assert r[9] == [[0.0, 0.0, 10.0, 1.0, None, 0.0, 0.25, 5.0, 0.8]] == vizinhas.ler(tmp_path / "v.gz")[9]


def test_um_mes_forte_sozinho_nao_confirma():
    def mes(queda, forca):
        return {"setor": 1, "queda_ppm": queda, "sinal_ruido": forca}

    assert varredura.veredito([mes(1000, 6), mes(1100, 7)], 1000)["voltou"]
    assert not varredura.veredito([mes(2400, 26), mes(10, 0.1), mes(-50, -0.5)], 1000)["voltou"]


def test_queda_longa_demais_e_estrela_quente_ficam_de_fora():
    linha = {"tic": 1, "raio_estrela": 1.1, "temperatura": 6100.0, "sinal": {"periodo": 1.1, "duracao": 0.07, "profundidade": 3e-4}}
    assert varredura.parece_variavel(linha) == []
    assert varredura.parece_variavel({**linha, "sinal": {**linha["sinal"], "duracao": 0.145}}) == ["a queda dura mais do que a órbita permite"]
    assert varredura.parece_variavel({**linha, "temperatura": 7700.0}) == ["estrela quente, do tipo que pulsa"]


def test_continuacao_nao_repete_estrelas(tmp_path):
    (tmp_path / "parte-0").mkdir()
    with gzip.open(tmp_path / "parte-0" / "varredura-00.jsonl.gz", "wt", encoding="utf-8") as saida:
        saida.write('{"tic": 1}\n{"tic": 2, "erro": "x"}\n')
    feitas = varredura.ja_lidas(tmp_path)
    por_setor = {s: {1: "", 2: "", 4: "", 5: ""} for s in range(1, 6)}
    novas, _ = varredura.sortear(10, 1, feitas, por_setor)
    assert feitas == {1, 2} and {e["tic"] for e in novas} == {4, 5}


def test_conferencia_derruba_sinal_que_some_nos_meses_guardados(tmp_path, monkeypatch):
    for setor in range(1, 6):
        gravar_fits(tmp_path / f"{setor}.fits", curva_falsa(inicio=1325.3 + 28 * (setor - 1), setor=setor, semente=setor, razao=0.1 if setor < 4 else 0))
    monkeypatch.setattr(conferencia, "baixar_estrela", lambda tic, setores, pasta, origem: [tmp_path / f"{s}.fits" for s in setores])
    r = conferencia.conferir_de_novo({"tic": 100, "setores": [1, 2, 3], "outros": [4, 5]}, tmp_path, None)
    assert not r["resistiu"] and r["z"] < conferencia.LIMITE
