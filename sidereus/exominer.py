import csv
import json
from pathlib import Path


def casar(pasta="resultados"):
    pasta = Path(pasta)
    linhas = list(csv.DictReader(x for x in (pasta / "exominer/notas.csv").read_text(encoding="utf-8").splitlines() if not x.startswith("#")))
    notas = {}
    for caminho in sorted((pasta / "estrelas").glob("*.json")):
        ficha = json.loads(caminho.read_text(encoding="utf-8"))
        certas = [x for x in linhas if int(x["target_id"]) == ficha["tic"] and abs(float(x["tce_period"]) / ficha["sinal"]["periodo"] - 1) < 0.001]
        if certas:
            forte = max(certas, key=lambda x: float(x["tce_max_mult_ev"]))
            notas[str(ficha["tic"])] = round(float(forte["score"]), 6)
    (pasta / "exominer/notas.json").write_text(json.dumps(notas, indent=2) + "\n", encoding="utf-8")
    return notas
