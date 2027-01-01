from dataclasses import dataclass

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

from .atributos import NOMES


class Vazamento(ValueError):
    pass


@dataclass
class Juiz:
    modelo: object
    estrelas: frozenset
    corte: str | None = None
    vivas: object = None

    def nota(self, x):
        return self.modelo.predict_proba(np.where(self.vivas, x, 0.0))[:, 1]


def separar(tics, teste=0.25, semente=0):
    tics = np.asarray(tics)
    treino, prova = next(GroupShuffleSplit(1, test_size=teste, random_state=semente).split(tics, groups=tics))
    conferir_estrelas(tics[treino], tics[prova])
    return treino, prova


def conferir_estrelas(treino, prova):
    repetidas = set(np.asarray(treino).tolist()) & set(np.asarray(prova).tolist())
    if repetidas:
        raise Vazamento(f"{len(repetidas)} estrelas aparecem no treino e na prova")


def conferir_datas(datas, corte):
    faltando = [d for d in datas if not d]
    tarde = [d for d in datas if d and d[: len(corte)] > corte]
    if faltando or tarde:
        raise Vazamento(f"{len(tarde)} exemplos são de depois de {corte} e {len(faltando)} não têm data")


def treinar(x, y, tics, semente=0, datas=None, corte=None):
    x, y, tics = np.asarray(x, dtype=float), np.asarray(y, dtype=int), np.asarray(tics)
    if corte is not None:
        if datas is None:
            raise Vazamento("treino com data de corte precisa da data de cada exemplo")
        conferir_datas(datas, corte)
    dobras = min(5, len(np.unique(tics[y == 1])), len(np.unique(tics[y == 0])))
    if dobras < 2:
        raise ValueError("faltam exemplos de uma das classes")
    vivas = np.isfinite(x).sum(axis=0) >= max(20, 0.02 * len(x))
    base = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_leaf_nodes=15, min_samples_leaf=10, l2_regularization=1.0, random_state=semente)
    cortes = list(GroupKFold(dobras).split(x, y, tics))
    return Juiz(CalibratedClassifierCV(base, method="sigmoid", cv=cortes).fit(np.where(vivas, x, 0.0), y), frozenset(tics.tolist()), corte, vivas)


def rigor(x, y, tics, semente=0, aceitos=0.05):
    x, y, tics = np.asarray(x, dtype=float), np.asarray(y, dtype=int), np.asarray(tics)
    notas = np.zeros(len(y))
    for treino, prova in GroupKFold(min(5, len(np.unique(tics)))).split(x, y, tics):
        notas[prova] = treinar(x[treino], y[treino], tics[treino], semente).nota(x[prova])
    return float(max(0.5, np.quantile(notas[y == 0], 1 - aceitos)))


def regra_simples(x):
    v = dict(zip(NOMES, np.asarray(x, dtype=float)[:, : len(NOMES)].T, strict=True))

    def ok(teste, valor):
        return np.where(np.isfinite(valor), teste, True)

    return (
        ok(v["sinal"] >= 7.1, v["sinal"]) & ok(v["pares_impares"] < 4, v["pares_impares"]) & ok(v["segunda_queda"] < 7, v["segunda_queda"])
        & ok(v["forma"] >= 0.25, v["forma"]) & ok(v["deslocamento"] < 5, v["deslocamento"]) & ok(v["tamanho"] < 22.4, v["tamanho"])
    ).astype(float)  # fmt: skip


def calibracao(y, p, faixas=10):
    y, p = np.asarray(y), np.asarray(p)
    lugar = np.minimum((p * faixas).astype(int), faixas - 1)
    return [{"prometido": float(p[lugar == i].mean()), "aconteceu": float(y[lugar == i].mean()), "quantos": int((lugar == i).sum())} for i in range(faixas) if (lugar == i).any()]


def avaliar(y, p, tics, sorteios=500, semente=0):
    y, p, tics = np.asarray(y, dtype=int), np.asarray(p, dtype=float), np.asarray(tics)
    sorte = np.random.default_rng(semente)
    por_estrela = {t: np.flatnonzero(tics == t) for t in np.unique(tics)}
    nomes = list(por_estrela)
    medidas = {"auc": roc_auc_score, "precisao_media": average_precision_score, "brier": brier_score_loss}
    amostras = {m: [] for m in medidas}
    for _ in range(sorteios):
        i = np.concatenate([por_estrela[nomes[k]] for k in sorte.integers(len(nomes), size=len(nomes))])
        if 0 < y[i].sum() < len(i):
            for m, f in medidas.items():
                amostras[m].append(f(y[i], p[i]))
    saida = {m: {"valor": float(f(y, p)), "de": float(np.percentile(amostras[m], 2.5)), "ate": float(np.percentile(amostras[m], 97.5))} for m, f in medidas.items()}
    aceito = p >= 0.5
    saida["precisao"] = float(y[aceito].mean()) if aceito.any() else None
    saida["cobertura"] = float(aceito[y == 1].mean())
    saida["exemplos"], saida["planetas"] = len(y), int(y.sum())
    saida["calibracao"] = calibracao(y, p)
    return saida
