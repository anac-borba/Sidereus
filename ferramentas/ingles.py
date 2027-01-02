import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).parent.parent / "site"
FRASES = json.loads((Path(__file__).parent / "ingles.json").read_text(encoding="utf-8"))
PAGINAS = ("index", "ache", "ceu", "catalogo", "candidatos", "provas", "previsoes", "estrela")
MENU = (
    ("index", "Início"),
    ("ache", "Ache um planeta"),
    ("ceu", "O céu"),
    ("catalogo", "Catálogo"),
    ("candidatos", "Candidatos"),
    ("provas", "Provas"),
    ("previsoes", "Previsões"),
)
IGUAIS = re.compile(r"^(?:[^\w]*|\d{1,2}|Sidereus|TOI-700 d)$")
PEDACO = re.compile(r"(<title>|>)([^<>]+)(?=<)|((?:aria-label|placeholder|content|alt)=\")([^\"]+)(?=\")")


def menu(pagina):
    aqui = ' aria-current="page"'
    itens = "".join(f'<a href="{p}.html"{aqui if p == pagina else ""}>{nome}</a>' for p, nome in MENU)
    return f'<nav aria-label="Principal">{itens}<a href="en/{pagina}.html" lang="en" hreflang="en">English</a></nav>'


def traduzir(pagina, texto, faltando):
    def troca(m):
        antes, frase = (m[1], m[2]) if m[2] is not None else (m[3], m[4])
        limpa = frase.strip()
        if IGUAIS.match(limpa) or limpa in ("English", "width=device-width,initial-scale=1") or limpa.startswith("default-src"):
            return m[0]
        if limpa not in FRASES:
            faltando.add(limpa)
            return m[0]
        return antes + frase.replace(limpa, FRASES[limpa])

    texto = PEDACO.sub(troca, texto)
    texto = texto.replace('<html lang="pt-BR">', '<html lang="en">').replace(
        f'<a href="en/{pagina}.html" lang="en" hreflang="en">English</a>', f'<a href="../{pagina}.html" lang="pt-BR" hreflang="pt-BR">Português</a>'
    )
    texto = re.sub(r'(?<=["\s])fotos/', "../fotos/", texto)
    return re.sub(r'(href|src)="(icone\.svg|estilo\.css|[a-z]+\.js)"', r'\1="../\2"', texto)


def principal(conferir):
    faltando, velhas = set(), []
    for p in PAGINAS:
        fonte = SITE / f"{p}.html"
        texto = re.sub(r'<nav aria-label="Principal">.*?</nav>', lambda m, p=p: menu(p), fonte.read_text(encoding="utf-8"), count=1, flags=re.S)
        for caminho, novo in ((fonte, texto), (SITE / "en" / f"{p}.html", traduzir(p, texto, faltando))):
            if not caminho.exists() or caminho.read_text(encoding="utf-8") != novo:
                velhas.append(caminho.name)
                if not conferir:
                    caminho.parent.mkdir(exist_ok=True)
                    caminho.write_text(novo, encoding="utf-8")
    for f in sorted(faltando):
        print("sem tradução:", f)
    if conferir and velhas:
        print("rode python ferramentas/ingles.py:", ", ".join(velhas))
    return 1 if faltando or (conferir and velhas) else 0


if __name__ == "__main__":
    sys.exit(principal("--conferir" in sys.argv))
