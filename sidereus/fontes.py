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
from pathlib import Path

BALDE = "https://stpubdata.s3.us-east-1.amazonaws.com"
ROTEIRO = "https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{setor}_lc.sh"
ARQUIVO = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
NOME = re.compile(r"tess(\d{13})-s(\d{4})-(\d{16})-(\d{4})-s_lc\.fits")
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
        time.sleep(espera * 2**vez)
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


def arquivos_do_setor(setor, pasta, origem):
    roteiro = baixar(ROTEIRO.format(setor=setor), Path(pasta) / f"setor_{setor}.sh", origem)
    return {int(a.group(3)): a.group(0) for a in NOME.finditer(roteiro.read_text())}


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
    texto = _abrir(SERVICOS[servico] + "?" + urllib.parse.urlencode({"request": "doQuery", "lang": "adql", "format": "csv", "query": " ".join(adql.split())}), tentativas=2, prazo=40).decode("utf-8")
    if texto.lstrip().startswith("<"):
        raise SemAcesso(f"{servico} recusou a consulta: {' '.join(texto.split())[:400]}")
    return list(csv.DictReader(io.StringIO(texto)))
