from dataclasses import dataclass, field, replace

import numpy as np
from astropy.io import fits
from scipy.interpolate import BSpline
from scipy.ndimage import median_filter

QUALIDADE_RUIM = 1 | 2 | 4 | 8 | 16 | 32 | 128 | 512 | 2048 | 4096 | 16384
LACUNA = 0.5
PIXEL = 21.0
MENOR_TRECHO = 1.5


@dataclass(frozen=True)
class Estrela:
    tic: int
    magnitude: float = np.nan
    temperatura: float = np.nan
    raio: float = np.nan
    ra: float = np.nan
    dec: float = np.nan
    pureza: float = np.nan

    @property
    def raio_ou_padrao(self):
        return self.raio if np.isfinite(self.raio) and self.raio > 0 else 1.0

    @property
    def massa_aproximada(self):
        r = self.raio_ou_padrao
        return float(np.clip(r if r < 1 else r**0.8, 0.1, 3.0))


@dataclass(frozen=True)
class Curva:
    estrela: Estrela
    tempo: np.ndarray
    fluxo: np.ndarray
    erro: np.ndarray
    setor: np.ndarray
    centro_x: np.ndarray
    centro_y: np.ndarray
    origem: tuple = field(default=())

    def __len__(self):
        return len(self.tempo)

    def filtrar(self, mascara):
        campos = ("tempo", "fluxo", "erro", "setor", "centro_x", "centro_y")
        return replace(self, **{c: getattr(self, c)[mascara] for c in campos})


def _numero(cabecalho, chave):
    valor = cabecalho.get(chave)
    return float(valor) if isinstance(valor, int | float) else np.nan


def para_o_ceu(arquivo):
    if len(arquivo) < 3:
        return np.eye(2)
    c = arquivo[2].header
    escala = [c.get("CDELT1", 1.0), c.get("CDELT2", 1.0)]
    m = np.array([[c.get(f"PC{i}_{j}", float(i == j)) * escala[i - 1] for j in (1, 2)] for i in (1, 2)], dtype=float) * 3600 / PIXEL
    return m if np.isfinite(m).all() and 0.5 < abs(np.linalg.det(m)) < 2 else np.eye(2)


def ler(caminho):
    with fits.open(caminho, memmap=False) as arquivo:
        topo, tabela = arquivo[0].header, arquivo[1].data
        estrela = Estrela(
            tic=int(topo["TICID"]),
            magnitude=_numero(topo, "TESSMAG"),
            temperatura=_numero(topo, "TEFF"),
            raio=_numero(topo, "RADIUS"),
            ra=_numero(topo, "RA_OBJ"),
            dec=_numero(topo, "DEC_OBJ"),
            pureza=_numero(arquivo[1].header, "CROWDSAP"),
        )
        giro = para_o_ceu(arquivo)
        coluna = {n: np.asarray(tabela[n], dtype=float) for n in ("TIME", "PDCSAP_FLUX", "PDCSAP_FLUX_ERR", "MOM_CENTR1", "MOM_CENTR2", "POS_CORR1", "POS_CORR2")}
        qualidade = np.asarray(tabela["QUALITY"], dtype=int)
        setor = int(topo["SECTOR"])
    bom = (qualidade & QUALIDADE_RUIM) == 0
    bom &= np.isfinite(coluna["TIME"]) & np.isfinite(coluna["PDCSAP_FLUX"]) & np.isfinite(coluna["PDCSAP_FLUX_ERR"])
    if bom.sum() < 100:
        raise ValueError(f"{caminho}: só {bom.sum()} medidas boas")
    nivel = np.median(coluna["PDCSAP_FLUX"][bom])
    if not nivel > 0:
        raise ValueError(f"{caminho}: brilho mediano não é positivo")
    leste, norte = giro @ np.array([(coluna[f"MOM_CENTR{i}"] - coluna[f"POS_CORR{i}"])[bom] for i in (1, 2)])
    return Curva(
        estrela=estrela,
        tempo=coluna["TIME"][bom],
        fluxo=coluna["PDCSAP_FLUX"][bom] / nivel,
        erro=coluna["PDCSAP_FLUX_ERR"][bom] / nivel,
        setor=np.full(bom.sum(), setor),
        centro_x=leste,
        centro_y=norte,
        origem=(str(caminho),),
    )


def juntar(curvas):
    curvas = sorted(curvas, key=lambda c: c.tempo[0])
    if len({c.estrela.tic for c in curvas}) != 1:
        raise ValueError("curvas de estrelas diferentes")
    campos = ("tempo", "fluxo", "erro", "setor", "centro_x", "centro_y")
    dados = {c: np.concatenate([getattr(x, c) for x in curvas]) for c in campos}
    return Curva(estrela=curvas[0].estrela, origem=tuple(o for c in curvas for o in c.origem), **dados)


def trechos(tempo, lacuna=LACUNA):
    cortes = np.flatnonzero(np.diff(tempo) > lacuna) + 1
    return np.split(np.arange(len(tempo)), cortes)


def sem_ilhas(curva, menor=MENOR_TRECHO):
    bons = [t for t in trechos(curva.tempo) if curva.tempo[t[-1]] - curva.tempo[t[0]] >= menor]
    return curva.filtrar(np.concatenate(bons)) if bons else curva


def agrupar(curva, minutos=10.0):
    passo = minutos / 1440
    caixa = np.floor((curva.tempo - curva.tempo[0]) / passo).astype(np.int64)
    _, inverso, conta = np.unique(caixa, return_inverse=True, return_counts=True)

    def media(v):
        return np.bincount(inverso, weights=v) / conta

    erro = np.sqrt(np.bincount(inverso, weights=curva.erro**2)) / conta
    return replace(
        curva,
        tempo=media(curva.tempo),
        fluxo=media(curva.fluxo),
        erro=erro,
        setor=np.round(media(curva.setor)).astype(int),
        centro_x=media(curva.centro_x),
        centro_y=media(curva.centro_y),
    )


def dentro(tempo, periodo, t0, duracao, folga=1.0):
    fase = (np.asarray(tempo) - t0 + periodo / 2) % periodo - periodo / 2
    return np.abs(fase) < duracao * folga / 2


def _mediana_movel(valor, largura):
    n = len(valor)
    aba = min(largura // 2 + 6, n - 1)
    ponta = max(min(aba // 3, n // 4), 3)
    eixo = np.arange(n)
    inicio = np.polyval(np.polyfit(eixo[:ponta], valor[:ponta], 1), 0)
    fim = np.polyval(np.polyfit(eixo[-ponta:], valor[-ponta:], 1), eixo[-1])
    longa = np.concatenate([2 * inicio - valor[1 : aba + 1][::-1], valor, 2 * fim - valor[-aba - 1 : -1][::-1]])
    return np.convolve(median_filter(longa, size=largura, mode="nearest"), np.ones(13) / 13, mode="same")[aba : aba + n]


def _tendencia(tempo, valor, janela, ignorar):
    passo = 10 / 1440
    grade = np.arange(tempo[0], tempo[-1] + passo, passo)
    uso = ~ignorar
    if uso.sum() < 10:
        return np.full_like(valor, np.median(valor))
    caixa = np.clip(((tempo[uso] - tempo[0]) / passo).astype(int), 0, len(grade) - 1)
    soma = np.bincount(caixa, weights=valor[uso], minlength=len(grade))
    conta = np.bincount(caixa, minlength=len(grade))
    cheia = conta > 0
    em_grade = np.interp(np.arange(len(grade)), np.flatnonzero(cheia), soma[cheia] / conta[cheia])
    largura = min(int(janela / passo) | 1, len(grade) * 2 - 1)
    eixo = grade + passo / 2
    suave = _mediana_movel(em_grade, largura)
    firme = cheia.copy()
    for _ in range(6):
        resto = em_grade - suave
        escala = ruido(resto[cheia])
        novo = cheia & (resto > -2.5 * escala) & (resto < 3.5 * escala)
        suave = _flexivel(eixo, em_grade, novo, 0.75 * janela)
        if np.array_equal(novo, firme):
            break
        firme = novo
    return np.interp(tempo, eixo, suave)


def _flexivel(eixo, valor, uso, distancia):
    x = (eixo - eixo[0]) / max(eixo[-1] - eixo[0], 1e-9)
    nos = max(int(np.ceil((eixo[-1] - eixo[0]) / distancia)), 1)
    cortes = np.concatenate([[0.0] * 3, np.linspace(0, 1, nos + 1), [1.0] * 3])
    base = BSpline.design_matrix(np.clip(x, 0, 1), cortes, 3).tocsr()
    parte = base[uso]
    n = base.shape[1]
    curvatura = np.diff(np.eye(n), 2, axis=0) if n > 2 else np.zeros((1, n))
    normal = (parte.T @ parte).toarray()
    peso = 1e-4 * np.trace(normal) / n
    return base @ np.linalg.solve(normal + peso * curvatura.T @ curvatura + 1e-9 * peso * np.eye(n), parte.T @ valor[uso])


def limpar(curva, janela=1.0, ignorar=None, corte_acima=4.0):
    ignorar = np.zeros(len(curva), dtype=bool) if ignorar is None else ignorar
    fluxo, cx, cy = curva.fluxo.copy(), curva.centro_x.copy(), curva.centro_y.copy()
    for trecho in trechos(curva.tempo):
        t = curva.tempo[trecho]
        fluxo[trecho] /= _tendencia(t, curva.fluxo[trecho], janela, ignorar[trecho])
        for eixo in (cx, cy):
            v = eixo[trecho]
            ok = np.isfinite(v)
            if ok.sum() > 10:
                eixo[trecho] = v - _tendencia(t, np.where(ok, v, np.nanmedian(v)), janela, ignorar[trecho] | ~ok)
    desvio = ruido(fluxo)
    manter = fluxo < 1 + corte_acima * desvio
    limpa = replace(curva, fluxo=fluxo, centro_x=cx, centro_y=cy, erro=np.full_like(fluxo, desvio))
    return limpa.filtrar(manter)


def ruido(fluxo):
    return float(1.4826 * np.median(np.abs(fluxo - np.median(fluxo))))
