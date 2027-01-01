import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

BTJD = 2457000.0
GENESE = "0" * 64


def texto_canonico(dado):
    return json.dumps(dado, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def lacre(dado, anterior):
    return hashlib.sha256((anterior + texto_canonico(dado)).encode()).hexdigest()


def para_btjd(quando):
    return quando.timestamp() / 86400 + 2440587.5 - BTJD


def para_data(btjd):
    return datetime.fromtimestamp((btjd + BTJD - 2440587.5) * 86400, UTC).isoformat(timespec="seconds")


def proximos(sinal, desde, quantos=5, sigmas=3.0):
    if not (np.isfinite(sinal.erro_periodo) and np.isfinite(sinal.erro_t0)):
        raise ValueError("sinal sem erro de período não pode virar previsão")
    n = int(np.ceil((para_btjd(desde) - sinal.t0) / sinal.periodo))
    saida = []
    for k in range(n, n + quantos):
        meio = sinal.t0 + k * sinal.periodo
        erro = float(np.hypot(sinal.erro_t0, k * sinal.erro_periodo))
        saida.append(
            {
                "orbita": k, "meio_btjd": round(meio, 5), "meio_utc": para_data(meio), "de_utc": para_data(meio - sigmas * erro), "ate_utc": para_data(meio + sigmas * erro),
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
