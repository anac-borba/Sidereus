import json,sys,urllib.request
from pathlib import Path
import numpy as np
sys.path.insert(0,".")
Path("fotos").mkdir(exist_ok=True);saida={}
def pega(u,t=90): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (Sidereus; +https://github.com/anac-borba/Sidereus)"}),timeout=t).read().decode(errors="replace")
for n,u in (("t16","https://content.cld.iop.org/journals/0067-0049/284/1/19/revision3/apjsae5b6ct1_mrt.txt"),("t16_1","https://content.cld.iop.org/journals/0067-0049/284/1/19/revision3/apjsae5b6ct2_mrt.txt")):
    try: t=pega(u).splitlines();saida[n]={"linhas":len(t),"cabeca":t[:70],"achou":[x for x in t if any(k in x for k in ("594723","322705950","405688374","158561812"))]}
    except Exception as e: saida[n]=repr(e)
    print(n,str(saida[n])[:3000],flush=True)
for tic in (594723,322705950):
    for u in (f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json",):
        try: saida[f"exofop{tic}"]=pega(u)[:30000]
        except Exception as e: saida[f"exofop{tic}"]=repr(e)
json.dump(saida,open("fotos/listas.json","w"))
from sidereus.curva import ler
from sidereus.fontes import baixar_estrela
P,O=Path("dados/cru"),Path("dados/origem.jsonl")
for tic,per,t0,dur,S in ((594723,2.05183,4284.31922,2.645/24,[98,106,107,108,109]),(322705950,10.86648,3117.98623,2.43/24,[40,54,74,80])):
    saida[str(tic)]=[]
    for s in S:
        c=ler(baixar_estrela(tic,[s],P,O)[0]);f=(c.tempo-t0+per/2)%per-per/2;no=abs(f)<.4*dur;fora=(abs(f)>.8*dur)&(abs(f)<2.5*dur);x={"setor":s};ev=np.round((c.tempo-t0)/per)
        for k,e in (("leste",c.centro_x),("norte",c.centro_y),("fluxo",c.fluxo)):
            d=[]
            for v in np.unique(ev[no]):
                a=e[no&(ev==v)];b=e[fora&(ev==v)];a=a[np.isfinite(a)];b=b[np.isfinite(b)]
                if len(a)>10 and len(b)>10: d.append(np.median(a)-np.median(b))
            d=np.array(d);x[k]=[float(np.mean(d)) if len(d) else None,float(np.std(d,ddof=1)/np.sqrt(len(d))) if len(d)>1 else None,len(d)]
        saida[str(tic)].append(x);print(tic,x,flush=True)
json.dump(saida,open("fotos/listas.json","w"))
