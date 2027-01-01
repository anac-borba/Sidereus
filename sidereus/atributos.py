import numpy as np

from .triagem import triar

FASES_TODA, FASES_PERTO = 61, 31
NUMEROS = ("sinal", "repeticao", "pares_impares", "segunda_queda", "forma", "deslocamento", "tamanho")
NOMES = (*NUMEROS, "log_periodo", "duracao_relativa", "log_profundidade", "destaque", "temperatura", "raio_estrela", "magnitude")
DA_FONTE = ("fonte_distancia", "fonte_erro", "pureza")
VIZINHAS = ("vizinha_explica", "vizinha_capaz", "capazes", "contaminacao", "gaia_ruwe", "gaia_velocidade", "gaia_dupla", "gaia_binaria", "gaia_brilho_real", "gaia_cor")


def _dobrar(x, f, bordas):
    lugar = np.digitize(x, bordas) - 1
    ok = (lugar >= 0) & (lugar < len(bordas) - 1)
    conta = np.bincount(lugar[ok], minlength=len(bordas) - 1)
    soma = np.bincount(lugar[ok], weights=f[ok], minlength=len(bordas) - 1)
    centro = (bordas[1:] + bordas[:-1]) / 2
    cheio = conta > 0
    return np.interp(centro, centro[cheio], soma[cheio] / conta[cheio]) if cheio.sum() > 2 else np.ones(len(centro))


def vistas(limpa, sinal):
    x = (limpa.tempo - sinal.t0 + sinal.periodo / 2) % sinal.periodo - sinal.periodo / 2
    escala = max(sinal.profundidade, 1e-6)
    toda = _dobrar(x / sinal.periodo, limpa.fluxo, np.linspace(-0.5, 0.5, FASES_TODA + 1))
    perto = _dobrar(x / sinal.duracao, limpa.fluxo, np.linspace(-2, 2, FASES_PERTO + 1))
    return (toda - 1) / escala, (perto - 1) / escala


def onde_cai(vetor, profundidade, pureza):
    queda = max(profundidade, 1e-7) * (pureza if np.isfinite(pureza) and 0 < pureza <= 1 else 1.0)
    dx, dy, ex, ey = vetor
    return [-dx / queda, -dy / queda, ex / queda, ey / queda, pureza]


def extrair(bruta, sinal):
    testes, extras, limpa = triar(bruta, sinal)
    valores = {t.nome: t.valor for t in testes}
    e = bruta.estrela
    numeros = [valores[n] for n in NUMEROS] + [
        np.log10(sinal.periodo), sinal.duracao / sinal.periodo, np.log10(max(sinal.profundidade, 1e-7)), sinal.destaque, e.temperatura, e.raio, e.magnitude,
    ]  # fmt: skip
    toda, perto = vistas(limpa, sinal)
    fonte = onde_cai(extras["deslocamento_vetor"], sinal.profundidade, e.pureza)
    return {"fonte": fonte, "tic": e.tic, "numeros": np.array(numeros, dtype=float), "toda": toda, "perto": perto, "testes": testes, "extras": extras, "limpa": limpa}


def tabela(itens):
    return np.array([linha(i) for i in itens])


def linha(item):
    fonte = np.array([np.nan if v is None else v for v in item.get("fonte") or [np.nan] * 5], dtype=float)
    lugar = [np.hypot(*fonte[:2]), np.hypot(*fonte[2:4]), fonte[4]]
    return np.concatenate([np.array(item["numeros"], dtype=float), item["toda"], item["perto"], lugar, item.get("vizinhas") or [np.nan] * len(VIZINHAS)])
