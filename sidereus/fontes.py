import csv
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numpy as np

BALDE = "https://stpubdata.s3.us-east-1.amazonaws.com"
ROTEIRO = "https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{setor}_lc.sh"
ARQUIVO = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
NOME = re.compile(r"tess(\d{13})-s(\d{4})-(\d{16})-(\d{4})-s_lc\.fits")
INDICE = Path("dados/setores")
AGENTE = "Sidereus/0.1 (+https://github.com/anac-borba/Sidereus)"


class SemAcesso(RuntimeError):
    pass


def caminho_no_balde(arquivo):
    achado = NOME.fullmatch(arquivo)
    if not achado:
        raise ValueError(f"nome fora do padrão do TESS: {arquivo}")
    _, setor, tic, _ = achado.groups()
    return f"{BALDE}/tess/public/tid/s{setor}/{tic[:4]}/{tic[4:8]}/{tic[8:12]}/{tic[12:]}/{arquivo}"


def _abrir(url, tentativas=4, espera=2.0, prazo=120):
    for vez in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=prazo) as resposta:
                return resposta.read()
        except urllib.error.HTTPError as erro:
            if erro.code not in (429, 500, 502, 503, 504) or vez == tentativas - 1:
                raise SemAcesso(f"{url}: resposta {erro.code}") from erro
        except (urllib.error.URLError, TimeoutError, ConnectionError) as erro:
            if vez == tentativas - 1:
                raise SemAcesso(f"{url}: {erro}") from erro
        time.sleep(espera * 4**vez)
    raise SemAcesso(url)


def baixar(url, destino, origem):
    destino = Path(destino)
    if destino.exists():
        return destino
    conteudo = _abrir(url)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_suffix(destino.suffix + ".parte")
    parcial.write_bytes(conteudo)
    parcial.replace(destino)
    anotar(origem, url, destino.name, conteudo)
    return destino


def anotar(origem, url, nome, conteudo):
    linha = {"arquivo": nome, "url": url, "sha256": hashlib.sha256(conteudo).hexdigest(), "bytes": len(conteudo), "baixado_em": datetime.now(UTC).isoformat(timespec="seconds")}
    origem = Path(origem)
    origem.parent.mkdir(parents=True, exist_ok=True)
    with origem.open("a", encoding="utf-8") as saida:
        saida.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return linha


def conferir(pasta, origem):
    ruins = []
    for linha in Path(origem).read_text(encoding="utf-8").splitlines():
        dado = json.loads(linha)
        arquivo = Path(pasta) / dado["arquivo"]
        if arquivo.exists() and hashlib.sha256(arquivo.read_bytes()).hexdigest() != dado["sha256"]:
            ruins.append(dado["arquivo"])
    return ruins


def arquivos_do_setor(setor, pasta, origem, indice=INDICE):
    guardado = _do_indice(setor, str(indice))
    if guardado is not None:
        return guardado
    roteiro = baixar(ROTEIRO.format(setor=setor), Path(pasta) / f"setor_{setor}.sh", origem)
    return {int(a.group(3)): a.group(0) for a in NOME.finditer(roteiro.read_text())}


@cache
def _do_indice(setor, indice):
    caminho = Path(indice) / f"{setor:03d}.npz"
    if not caminho.exists():
        return None
    with np.load(caminho) as z:
        inicio, ajuste, tics = str(z["inicio"]), str(z["ajuste"]), np.cumsum(z["saltos"])
    return {int(t): f"tess{inicio}-s{setor:04d}-{int(t):016d}-{ajuste}-s_lc.fits" for t in tics}


def _listar_no_balde(setor):
    nomes, marca = [], None
    while True:
        pedido = {"list-type": "2", "prefix": f"tess/public/tid/s{setor:04d}/", "max-keys": "1000"}
        if marca:
            pedido["continuation-token"] = marca
        texto = _abrir(BALDE + "/?" + urllib.parse.urlencode(pedido)).decode()
        nomes += [a.group(0) for a in NOME.finditer(texto)]
        achado = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", texto)
        if not achado:
            return nomes
        marca = achado.group(1)


def indexar(setores, pasta, origem, indice=INDICE):
    Path(indice).mkdir(parents=True, exist_ok=True)
    for setor in setores:
        caminho = Path(indice) / f"{setor:03d}.npz"
        if caminho.exists():
            continue
        try:
            nomes = _listar_no_balde(setor)
        except SemAcesso as erro:
            print(setor, "sem lista no balde:", erro, flush=True)
            nomes = []
        try:
            nomes = nomes or list(arquivos_do_setor(setor, pasta, origem, indice).values())
        except SemAcesso as erro:
            print(setor, "ficou de fora:", erro, flush=True)
            continue
        partes = [NOME.fullmatch(n).groups() for n in set(nomes)]
        if not partes or len({(p[0], p[3]) for p in partes}) != 1:
            print(setor, "fora do padrão", flush=True)
            continue
        tics = np.array(sorted(int(p[2]) for p in partes), dtype=np.int64)
        np.savez_compressed(caminho, inicio=partes[0][0], ajuste=partes[0][3], saltos=np.diff(tics, prepend=0))
        print(setor, len(tics), flush=True)


def baixar_estrela(tic, setores, pasta, origem):
    saida = []
    for setor in setores:
        nome = arquivos_do_setor(setor, pasta, origem).get(int(tic))
        if nome:
            saida.append(baixar(caminho_no_balde(nome), Path(pasta) / nome, origem))
    return saida


def consultar(sql, nome, pasta, origem):
    url = ARQUIVO + "?" + urllib.parse.urlencode({"query": " ".join(sql.split()), "format": "csv"})
    texto = baixar(url, Path(pasta) / nome, origem).read_text(encoding="utf-8")
    if texto.lstrip().startswith("<"):
        (Path(pasta) / nome).unlink()
        raise SemAcesso(f"o Exoplanet Archive recusou a consulta {nome}: {texto[:300]}")
    return list(csv.DictReader(io.StringIO(texto)))


CANDIDATOS = """select tid, toi, tfopwg_disp, pl_orbper, pl_orbpererr1, pl_tranmid, pl_tranmiderr1, pl_trandurh, pl_trandep, pl_rade,
    st_tmag, st_teff, st_rad, ra, dec, toi_created, rowupdate from toi"""
PLANETAS = """select pl_name, hostname, tic_id, pl_orbper, pl_orbpererr1, pl_rade, pl_bmasse, pl_orbsmax, pl_eqt, disc_year, disc_pubdate, disc_facility, st_rad, st_teff, sy_dist, sy_tmag, ra, dec
    from pscomppars where tran_flag = 1"""


SERVICOS = {
    "gaia": "https://gea.esac.esa.int/tap-server/tap/sync",
    "simbad": "https://simbad.cds.unistra.fr/simbad/sim-tap/sync",
    "vizier": "https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync",
}


def perguntar(servico, adql):
    pedido = urllib.parse.urlencode({"request": "doQuery", "lang": "adql", "format": "csv", "query": " ".join(adql.split())})
    texto = _abrir(SERVICOS[servico] + "?" + pedido, tentativas=3, prazo=60).decode("utf-8")
    if texto.lstrip().startswith("<"):
        raise SemAcesso(f"{servico} recusou a consulta: {' '.join(texto.split())[:400]}")
    return list(csv.DictReader(io.StringIO(texto)))


def _enviar(url, campos, arquivo=None):
    marca, corpo = "sidereus-7e1f", b""
    for nome, valor in campos.items():
        corpo += f'--{marca}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode()
    if arquivo:
        corpo += f'--{marca}\r\nContent-Disposition: form-data; name="tabela"; filename="tabela.vot"\r\nContent-Type: application/x-votable+xml\r\n\r\n{arquivo}\r\n'.encode()
    pedido = urllib.request.Request(url, data=corpo + f"--{marca}--\r\n".encode(), headers={"User-Agent": AGENTE, "Content-Type": f"multipart/form-data; boundary={marca}"})
    try:
        with urllib.request.urlopen(pedido, timeout=120) as resposta:
            return resposta.geturl()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as erro:
        detalhe = erro.read().decode(errors="replace")[:400] if isinstance(erro, urllib.error.HTTPError) else ""
        raise SemAcesso(f"{url}: {erro} {detalhe}") from erro


def perguntar_em_lote(adql, estrelas=(), espera=8, limite=1800):
    linhas = "".join(f"<TR><TD>{int(e['tic'])}</TD><TD>{float(e['ra'])!r}</TD><TD>{float(e['dec'])!r}</TD></TR>" for e in estrelas)
    campos = '<FIELD name="tic" datatype="long"/><FIELD name="alvo_ra" datatype="double" unit="deg"/><FIELD name="alvo_dec" datatype="double" unit="deg"/>'
    tabela = f'<?xml version="1.0" encoding="UTF-8"?><VOTABLE version="1.3" xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE name="alvos">{campos}<DATA><TABLEDATA>{linhas}</TABLEDATA></DATA></TABLE></RESOURCE></VOTABLE>'
    pedido = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "PHASE": "RUN", "QUERY": " ".join(adql.split())} | ({"UPLOAD": "alvos,param:tabela"} if estrelas else {})
    tarefa = _enviar(SERVICOS["gaia"].replace("/sync", "/async"), pedido, tabela if estrelas else None)
    for _ in range(limite // espera):
        fase = _abrir(f"{tarefa}/phase").decode().strip()
        if fase == "COMPLETED":
            return list(csv.DictReader(io.StringIO(_abrir(f"{tarefa}/results/result", prazo=300).decode("utf-8"))))
        if fase in ("ERROR", "ABORTED"):
            raise SemAcesso(f"o Gaia não terminou: {_abrir(f'{tarefa}/error').decode(errors='replace')[-700:]}")
        time.sleep(espera)
    raise SemAcesso("o Gaia demorou demais")


DO_KEPLER = "select kepid, kepoi_name, kepler_name, koi_disposition, koi_period, ra, dec from cumulative"
