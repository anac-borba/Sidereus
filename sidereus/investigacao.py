import numpy as np

from .busca import medir, procurar
from .curva import agrupar, dentro, juntar, ler, limpar
from .fontes import INDICE, SemAcesso, arquivos_do_setor, baixar_estrela, perguntar
from .triagem import nota_fisica, triar

PIXEL = 21.0


def setores_da_estrela(tic, setores, pasta, origem):
    saida = []
    for s in setores:
        try:
            if tic in arquivos_do_setor(s, pasta, origem):
                saida.append(s)
        except SemAcesso:
            continue
    return saida


def _tentar(funcao):
    try:
        return funcao()
    except (SemAcesso, UnicodeDecodeError) as erro:
        return {"erro": str(erro)[:300]}


def catalogos(tic, ra, dec):
    graus = 2 * PIXEL / 3600
    circulo = f"CIRCLE('ICRS', {ra}, {dec}, {graus})"
    return {
        "simbad": _tentar(
            lambda: perguntar(
                "simbad",
                f"SELECT b.main_id, b.otype, b.sp_type, b.ra, b.dec, b.nbref, DISTANCE(POINT('ICRS', b.ra, b.dec), POINT('ICRS', {ra}, {dec})) * 3600 AS segundos FROM basic AS b WHERE CONTAINS(POINT('ICRS', b.ra, b.dec), {circulo}) = 1",
            )
        ),
        "binarias_do_tess": _tentar(lambda: perguntar("vizier", f'SELECT * FROM "J/ApJS/258/16/tess-ebs" WHERE TIC = {tic}')),
        "variaveis": _tentar(
            lambda: perguntar("vizier", f"SELECT OID, Name, Type, Period, RAJ2000, DEJ2000 FROM \"B/vsx/vsx\" WHERE CONTAINS(POINT('ICRS', RAJ2000, DEJ2000), {circulo}) = 1")
        ),
        "gaia": _tentar(
            lambda: perguntar(
                "gaia",
                f"SELECT source_id, ra, dec, phot_g_mean_mag, parallax, ruwe, non_single_star, radial_velocity, rv_amplitude_robust, DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', {ra}, {dec})) * 3600 AS segundos FROM gaiadr3.gaia_source WHERE CONTAINS(POINT('ICRS', ra, dec), {circulo}) = 1 ORDER BY phot_g_mean_mag",
            )
        ),
    }


def dobrada(limpa, sinal, caixas=80, largura=2.5):
    x = (limpa.tempo - sinal.t0 + sinal.periodo / 2) % sinal.periodo - sinal.periodo / 2
    bordas = np.linspace(-largura, largura, caixas + 1) * sinal.duracao
    lugar = np.digitize(x, bordas) - 1
    saida = []
    for i in range(caixas):
        f = limpa.fluxo[lugar == i]
        if len(f) > 1:
            saida.append([round(float((bordas[i] + bordas[i + 1]) * 12), 3), round(float((f.mean() - 1) * 1e6), 1), round(float(f.std(ddof=1) / np.sqrt(len(f)) * 1e6), 1)])
    return saida


def investigar(tic, pasta, origem, setores=None, quantos=8):
    setores = setores or sorted(int(c.stem) for c in INDICE.glob("*.npz"))
    vistos = setores_da_estrela(tic, setores, pasta, origem)
    usados = vistos[:quantos]
    curvas = [ler(a) for a in baixar_estrela(tic, usados, pasta, origem)]
    curva = juntar(curvas)
    e = curva.estrela
    saida = {"tic": tic, "magnitude": e.magnitude, "temperatura": e.temperatura, "raio_estrela": e.raio, "ra": e.ra, "dec": e.dec, "setores": vistos, "setores_usados": usados}
    saida["catalogos"] = catalogos(tic, e.ra, e.dec)
    gaia = saida["catalogos"]["gaia"]
    alvo = min(gaia, key=lambda g: float(g["segundos"])) if isinstance(gaia, list) and gaia else None
    saida["dupla_no_gaia"] = bool(int(alvo["non_single_star"] or 0)) if alvo else None
    saida["cada_setor"] = []
    for c in curvas:
        achados = procurar(c)
        saida["cada_setor"].append({"setor": int(c.setor[0]), "sinal": achados[0].como_dict() if achados else None})
    perto = juntar([c for c in curvas if c.tempo[0] - curvas[0].tempo[0] < 120])
    achados = procurar(perto, maior=14.0)
    if achados:
        sinal = achados[0]
        testes, extras, limpa = triar(perto, sinal)
        saida["junto"] = {
            "sinal": sinal.como_dict(), "fisica": nota_fisica(testes), "testes": [t.como_dict() for t in testes], "raio_terras": extras["raio_terras"],
            "segunda_sigma": extras["segunda_sigma"], "segunda_ppm": extras["segunda_profundidade"] * 1e6, "dobrada": dobrada(limpa, sinal),
        }  # fmt: skip
        fora = []
        for c in curvas:
            quieta = agrupar(limpar(c, 1.0, dentro(c.tempo, sinal.periodo, sinal.t0, sinal.duracao, 1.6)), 5.0)
            prof, sn = medir(quieta, sinal.periodo, sinal.t0, sinal.duracao)
            fora.append({"setor": int(c.setor[0]), "queda_ppm": prof * 1e6, "sinal_ruido": sn})
        saida["junto"]["por_setor"] = fora
    return saida
