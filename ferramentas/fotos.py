import json,sys,time,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,".")
from sidereus.curva import ler
from sidereus.fontes import baixar_estrela
from sidereus.investigacao import catalogos
P,O=Path("dados/cru"),Path("dados/origem.jsonl");saida={}
def pega(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Sidereus/0.1"}),timeout=90).read().decode(errors="replace")
for tic,ra,dec,per,t0,dur,S in ((594723,72.09715,-24.83802,2.05183,4284.31922,2.645/24,[98,106,107,108,109]),(322705950,279.19196,25.39847,10.86648,3117.98623,2.43/24,[40,54,74,80])):
    r={"centro":[]}
    for s in S:
        c=ler(baixar_estrela(tic,[s],P,O)[0]);f=(c.tempo-t0+per/2)%per-per/2;no=abs(f)<.4*dur;fora=(abs(f)>.8*dur)&(abs(f)<2.5*dur);x={"setor":s,"n":int(no.sum())}
        ev=np.round((c.tempo-t0)/per)
        for k,e in (("x",c.centro_x),("y",c.centro_y)):
            d=[]
            for v in np.unique(ev[no]):
                a=e[no&(ev==v)];b=e[fora&(ev==v)];a=a[np.isfinite(a)];b=b[np.isfinite(b)]
                if len(a)>10 and len(b)>10: d.append(np.median(a)-np.median(b))
            d=np.array(d);x[k]=[float(np.mean(d)),float(np.std(d,ddof=1)/np.sqrt(len(d))) if len(d)>1 else None,len(d)]
        r["centro"].append(x)
    for k in range(5):
        c=catalogos(tic,ra,dec);r.setdefault("cat",{})
        for n,v in c.items():
            if not (isinstance(v,dict) and "erro" in v): r["cat"][n]=v
        if len(r["cat"])==4: break
        time.sleep(20)
    try: r["exofop"]=pega(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json")[:20000]
    except Exception as e: r["exofop"]=repr(e)
    saida[tic]=r;print(tic,r["centro"],r["cat"].keys(),flush=True)
Path("fotos").mkdir(exist_ok=True);json.dump(saida,open("fotos/dois.json","w"),default=float)
