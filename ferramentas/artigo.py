import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).parent.parent
PASTA = RAIZ / "docs/artigo"
ETAPAS = (
    ("lidas", "Searched"), ("com_sinal", "Repeating dip"), ("aprovadas_na_fisica", "Passed physical tests"), ("iguais_em_cada_setor", "Same depth in all three sectors"), ("sem_eco_do_telescopio", "Not shared between stars"),
    ("nao_variaveis", "Duration fits the orbit, star not hot"), ("sem_outra_estrela", "Not caused by another star"), ("aprovadas_no_modelo", "Classifier, strict mode"), ("voltaram_em_dados_novos", "Seen again in held-back data"), ("resistiram_a_conferencia", "One ephemeris, above the noise of the star"),
)  # fmt: skip


def ler(nome):
    return json.loads((RAIZ / "resultados" / nome).read_text(encoding="utf-8"))


def parte(linhas, qual):
    return 100 * sum(x["tentativas"][qual]["achou"] for x in linhas) / len(linhas)


def valores():
    c, m, t, q, v = (ler(f"{n}.json") for n in ("cegas", "modelo", "maquina", "pequenos", "varredura"))
    livro = [json.loads(x) for x in (RAIZ / "resultados/previsoes.jsonl").read_text(encoding="utf-8").splitlines()]
    p, f, k = q["plantados"], v["funil"], v["controle"]

    def faixa(a, b):
        return [x for x in p if a <= x["raio_terras"] < b]

    fortes = [x for x in p if x["tentativas"][1]["forca"] >= 8]
    meio = faixa(1.25, 1.75)
    fim, fim_controle = f["resistiram_a_conferencia"], k["resistiram_a_conferencia"]
    sobrou = [x for x in v["candidatos"] if x["outros_setores"].get("conferencia", {}).get("resistiu")]
    lista = "; ".join(f"TIC {x['tic']} ({x['sinal']['periodo']:.4f} d, {x['sinal']['profundidade'] * 1e6:.0f} ppm)" for x in sobrou)
    detalhe = (PASTA / "achados.tex").read_text(encoding="utf-8") if (PASTA / "achados.tex").exists() else ""
    return {
        "hoje": date.today().isoformat(), "cegas_achou": c["achou"], "cegas_total": c["com_planeta"], "cegas_falsos": c["sinais_aprovados"], "cegas_sem": c["sem_planeta"],
        "m_n": m["modelo"]["exemplos"], "m_prec": f"{100 * m['modelo']['precisao']:.0f}", "r_prec": f"{100 * m['regra']['precisao']:.0f}", "m_auc": f"{m['modelo']['auc']['valor']:.3f}",
        "m_de": f"{m['modelo']['auc']['de']:.3f}", "m_ate": f"{m['modelo']['auc']['ate']:.3f}", "t_ac": t["acertos"], "t_tot": t["total"], "t_imp": t["impostores_apontados"], "t_impt": t["impostores"],
        "t_eac": t["exigente"]["acertos"], "t_eimp": t["exigente"]["impostores_apontados"], "t_perdidos": t["total"] - t["achados"],
        "p_um": f"{parte(meio, 0):.0f}", "p_quatro": f"{parte(meio, 1):.0f}", "p_forte": sum(x["tentativas"][1]["achou"] for x in fortes), "p_fortes": len(fortes), "p_total": len(p), "p_estrelas": q["estrelas"],
        "tabela_pequenos": "".join(f"{a}--{b} & {len(faixa(a, b))} & {parte(faixa(a, b), 0):.0f}\\% & {parte(faixa(a, b), 1):.0f}\\%\\\\\n" for a, b in ((0.8, 1.25), (1.25, 1.75), (1.75, 2.5), (2.5, 4))),
        "v_sorteadas": f"{f['sorteadas']:,}", "v_possiveis": f"{f['possiveis']:,}", "v_lidas": f"{f['lidas']:,}", "tabela_varredura": "".join(f"{nome} & {f[e]:,} & {k[e]:,}\\\\\n" for e, nome in ETAPAS),
        "resumo_varredura": f"The survey left {fim if fim else 'no'} signal{'' if fim == 1 else 's'} that reappeared in held-back data at the right time, two of them not listed anywhere I could find, and kept {fim_controle} of {k['lidas']} confirmed hosts used as controls.",
        "texto_varredura": (f"Surviving signal{'' if fim == 1 else 's'}: {lista}. " if sobrou else "No new signal survived every step. ") + detalhe
        + f" The control group shows the price of these cuts: {fim_controle} of {k['lidas']} hosts of confirmed planets reached the end.",
        "l_estrelas": len({x["previsao"]["tic"] for x in livro}),
    }  # fmt: skip


def principal():
    v = valores()
    texto = re.sub(r"<<(\w+)>>", lambda m: str(v[m[1]]), (PASTA / "modelo.tex").read_text(encoding="utf-8"))
    (PASTA / "sidereus.tex").write_text(texto, encoding="utf-8")
    for _ in range(2):
        feito = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "sidereus.tex"], cwd=PASTA, capture_output=True, text=True)
    if feito.returncode:
        print(feito.stdout[-1500:])
        return 1
    for sobra in ("aux", "log", "out"):
        (PASTA / f"sidereus.{sobra}").unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
