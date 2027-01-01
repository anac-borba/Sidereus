import hashlib
import json
from datetime import UTC
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord, get_body_barycentric
from astropy.time import Time

BTJD = 2457000.0
GENESE = "0" * 64


def texto_canonico(dado):
    return json.dumps(dado, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def lacre(dado, anterior):
    return hashlib.sha256((anterior + texto_canonico(dado)).encode()).hexdigest()


def _atraso(btjd, ra, dec):
    if ra is None or not np.isfinite(ra) or not np.isfinite(dec):
        raise ValueError("sem a posição da estrela não dá para saber a hora na Terra")
    terra = get_body_barycentric("earth", Time(btjd + BTJD, format="jd", scale="tdb"), ephemeris="builtin").xyz.to_value("lightyear")
    return float(terra @ SkyCoord(ra, dec, unit="deg").cartesian.xyz.value) * 365.25


def para_btjd(quando, ra, dec):
    tdb = Time(quando.replace(tzinfo=None), scale="utc").tdb.jd - BTJD
    return float(tdb + _atraso(tdb, ra, dec))


def para_data(btjd, ra, dec):
    na_terra = btjd - _atraso(btjd, ra, dec)
    return Time(na_terra + BTJD, format="jd", scale="tdb").utc.to_datetime(UTC).replace(microsecond=0).isoformat()


def proximos(sinal, desde, ra, dec, quantos=5, sigmas=3.0):
    if not (np.isfinite(sinal.erro_periodo) and np.isfinite(sinal.erro_t0)):
        raise ValueError("sinal sem erro de período não pode virar previsão")
    n = int(np.ceil((para_btjd(desde, ra, dec) - sinal.t0) / sinal.periodo))
    saida = []
    for k in range(n, n + quantos):
        meio = sinal.t0 + k * sinal.periodo
        erro = float(np.hypot(sinal.erro_t0, k * sinal.erro_periodo))
        saida.append(
            {
                "orbita": k, "meio_btjd": round(meio, 5), "meio_utc": para_data(meio, ra, dec), "de_utc": para_data(meio - sigmas * erro, ra, dec), "ate_utc": para_data(meio + sigmas * erro, ra, dec),
                "erro_horas": round(erro * 24, 3), "duracao_horas": round(sinal.duracao * 24, 3), "queda_ppm": round(sinal.profundidade * 1e6, 1),
                "util": bool(sigmas * erro < sinal.periodo / 4),
            }
        )  # fmt: skip
    return saida


def ler(caminho):
    caminho = Path(caminho)
    return [json.loads(x) for x in caminho.read_text(encoding="utf-8").splitlines() if x] if caminho.exists() else []


def conferir(livro):
    anterior = GENESE
    for i, folha in enumerate(livro):
        if folha["anterior"] != anterior or folha["lacre"] != lacre(folha["previsao"], anterior):
            return i
        anterior = folha["lacre"]
    return None


def lacrar(previsao, caminho):
    livro = ler(caminho)
    quebrada = conferir(livro)
    if quebrada is not None:
        raise ValueError(f"o livro foi alterado na folha {quebrada}")
    anterior = livro[-1]["lacre"] if livro else GENESE
    folha = {"previsao": previsao, "anterior": anterior, "lacre": lacre(previsao, anterior)}
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with Path(caminho).open("a", encoding="utf-8") as saida:
        saida.write(texto_canonico(folha) + "\n")
    return folha
