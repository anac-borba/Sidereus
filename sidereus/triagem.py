from dataclasses import dataclass

import numpy as np

from .busca import contar_transitos, medir
from .curva import agrupar, dentro, limpar, ruido, sem_ilhas
from .transito import RAIO_TERRA_EM_SOL

RAIO_JUPITER_EM_TERRAS = 11.209


@dataclass(frozen=True)
class Teste:
    nome: str
    pergunta: str
    passou: bool | None
    valor: float
    limite: float
    unidade: str

    def como_dict(self):
        v = None if not np.isfinite(self.valor) else round(float(self.valor), 4)
        return {"nome": self.nome, "pergunta": self.pergunta, "passou": self.passou, "valor": v, "limite": self.limite, "unidade": self.unidade}


def _abaixo(nome, pergunta, valor, limite, unidade="sigma"):
    return Teste(nome, pergunta, None if not np.isfinite(valor) else bool(valor < limite), valor, limite, unidade)


def _acima(nome, pergunta, valor, limite, unidade=""):
    return Teste(nome, pergunta, None if not np.isfinite(valor) else bool(valor >= limite), valor, limite, unidade)


def profundidades(limpa, sinal):
    desvio = ruido(limpa.fluxo[~dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.5)])
    saida = []
    for n in contar_transitos(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 0.6):
        meio = sinal.t0 + n * sinal.periodo
        x = np.abs(limpa.tempo - meio)
        no, lado = x < 0.4 * sinal.duracao, (x > 0.75 * sinal.duracao) & (x < 2.0 * sinal.duracao)
        if no.sum() < 2 or lado.sum() < 4:
            continue
        erro = desvio * np.sqrt(1 / no.sum() + 1 / lado.sum())
        saida.append((int(n), float(np.mean(limpa.fluxo[lado]) - np.mean(limpa.fluxo[no])), float(erro)))
    return saida


def _media(itens):
    v, e = np.array([i[1] for i in itens]), np.array([i[2] for i in itens])
    w = 1 / e**2
    espalhado = np.std(v, ddof=1) / np.sqrt(len(v)) if len(v) > 2 else 0.0
    return (w * v).sum() / w.sum(), max(1 / np.sqrt(w.sum()), espalhado)


def pares_e_impares(itens):
    a, b = [i for i in itens if i[0] % 2 == 0], [i for i in itens if i[0] % 2]
    if not a or not b:
        return np.nan
    (ma, ea), (mb, eb) = _media(a), _media(b)
    return abs(ma - mb) / np.hypot(ea, eb)


def segunda_queda(limpa, sinal):
    fora = ~dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 2.5)
    fase = ((limpa.tempo[fora] - sinal.t0) / sinal.periodo) % 1
    f = limpa.fluxo[fora]
    largura = sinal.duracao / sinal.periodo
    centros = np.arange(1.5 * largura, 1 - 1.5 * largura, largura / 3)
    if len(centros) < 5:
        return np.nan, np.nan, np.nan
    prof = np.full(len(centros), np.nan)
    for i, c in enumerate(centros):
        no = np.abs(fase - c) < largura / 2
        if no.sum() >= 3:
            prof[i] = 1 - np.mean(f[no])
    ok = np.isfinite(prof)
    if ok.sum() < 5:
        return np.nan, np.nan, np.nan
    espalha = 1.4826 * np.median(np.abs(prof[ok] - np.median(prof[ok]))) + 1e-12
    i = int(np.nanargmax(prof))
    return float((prof[i] - np.median(prof[ok])) / espalha), float(prof[i]), float(centros[i])


def forma(limpa, sinal):
    fase = (limpa.tempo - sinal.t0 + sinal.periodo / 2) % sinal.periodo - sinal.periodo / 2
    perto = np.abs(fase) < 1.6 * sinal.duracao
    x, f = np.abs(fase[perto]), limpa.fluxo[perto]
    if perto.sum() < 20:
        return np.nan
    melhor = (np.inf, np.nan)
    for total in sinal.duracao * np.linspace(0.8, 1.6, 17):
        for chato in np.linspace(0, 0.95, 20):
            m = np.clip((total / 2 - x) / (total / 2 * (1 - chato)), 0, 1)
            a = np.column_stack([np.ones_like(m), -m])
            c, *_ = np.linalg.lstsq(a, f, rcond=None)
            custo = ((f - a @ c) ** 2).sum()
            if c[1] > 0 and custo < melhor[0]:
                melhor = (custo, chato)
    return float(melhor[1])


def deslocamento(limpa, sinal):
    no = dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 0.8)
    perto = dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 4.0) & ~dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.5)
    partes = []
    for eixo in (limpa.centro_x, limpa.centro_y):
        a, b = eixo[no][np.isfinite(eixo[no])], eixo[perto][np.isfinite(eixo[perto])]
        if len(a) < 5 or len(b) < 10:
            return np.nan, np.nan, [np.nan] * 4
        d = np.mean(a) - np.mean(b)
        eventos = max(sinal.transitos, 1)
        e = ruido(b) * np.sqrt(1 / len(a) + 1 / len(b)) * np.sqrt(max(1.0, len(a) / eventos / 6))
        partes.append((d, e))
    (dx, ex), (dy, ey) = partes
    return float(np.hypot(dx / ex, dy / ey)), float(np.hypot(dx, dy)), [float(v) for v in (dx, dy, ex, ey)]


def raio_em_terras(profundidade, raio_estrela, mistura=1.0):
    return float(np.sqrt(max(profundidade, 0) * mistura) * raio_estrela / RAIO_TERRA_EM_SOL)


def triar(bruta, sinal, mistura=1.0):
    bruta = sem_ilhas(bruta)
    mascara = dentro(bruta.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.6)
    limpa = agrupar(limpar(bruta, 1.0, mascara), 5.0)
    itens = profundidades(limpa, sinal)
    sigma2, prof2, fase2 = segunda_queda(limpa, sinal)
    chato = forma(limpa, sinal)
    desvio, pixels, vetor = deslocamento(limpa, sinal)
    raio = raio_em_terras(sinal.profundidade, bruta.estrela.raio, mistura) if np.isfinite(bruta.estrela.raio) else np.nan
    _, sn = medir(limpa, sinal.periodo, sinal.t0, sinal.duracao)
    razao2 = prof2 / sinal.profundidade if np.isfinite(prof2) and sinal.profundidade > 0 else np.nan
    suspeita = sigma2 if np.isfinite(razao2) and razao2 > 0.1 else (0.0 if np.isfinite(sigma2) else np.nan)
    testes = [
        _acima("sinal", "A queda é mais forte que o ruído?", sn, 7.1, "sinal/ruído"),
        _acima("destaque", "O período se destaca de todos os outros testados?", sinal.destaque, 6.0, "vezes o fundo"),
        _acima("repeticao", "A queda foi vista pelo menos três vezes?", float(len(itens)), 3, "quedas"),
        _abaixo("pares_impares", "As quedas têm todas a mesma profundidade?", pares_e_impares(itens), 4.0),
        _abaixo("segunda_queda", "Falta uma segunda queda no resto da órbita?", suspeita, 7.0),
        _acima("forma", "O fundo da queda é chato, e não em V?", chato, 0.25, "fração"),
        _abaixo("deslocamento", "A luz fica no mesmo lugar durante a queda?", desvio, 5.0),
        _abaixo("tamanho", "O corpo cabe no tamanho de um planeta?", raio, 2.0 * RAIO_JUPITER_EM_TERRAS, "raios da Terra"),
    ]
    extras = {
        "raio_terras": raio, "segunda_profundidade": prof2, "segunda_fase": fase2, "segunda_sigma": sigma2, "fundo_chato": chato,
        "deslocamento_pixels": pixels, "deslocamento_vetor": vetor, "quedas": itens, "ruido": ruido(limpa.fluxo[~dentro(limpa.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.5)]),
    }  # fmt: skip
    return testes, extras, limpa


def nota_fisica(testes):
    feitos = [t for t in testes if t.passou is not None]
    return {"passou": sum(t.passou for t in feitos), "feitos": len(feitos), "total": len(testes), "reprovado_em": [t.nome for t in feitos if not t.passou]}
