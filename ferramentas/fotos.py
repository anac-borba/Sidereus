import csv,dataclasses,io,json,sys,urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0,".")
from sidereus.busca import medir,procurar
from sidereus.curva import agrupar,dentro,juntar,ler,limpar
from sidereus.fontes import INDICE,arquivos_do_setor,baixar_estrela
from sidereus.investigacao import catalogos,dobrada
from sidereus.varredura import juntos
from sidereus.triagem import nota_fisica,triar
P,O=Path("dados/cru"),Path("dados/origem.jsonl")
def limpo(c,per,t0,dur): return agrupar(limpar(c,1.0,dentro(c.tempo,per,t0,dur,1.6)),5.0)
def olhar(c):
    tic=c["tic"];r={"tic":tic,"raio_estrela":c["raio_estrela"],"temperatura":c["temperatura"]}
    try:
        todos=sorted(c["setores"]+c["outros"]);r["todos"]=todos
        usar=sorted(set(c["setores"])|set(sorted(c["outros"],key=lambda s:min(abs(s-v) for v in c["setores"]))[:12]))
        curvas={s:ler(baixar_estrela(tic,[s],P,O)[0]) for s in usar}
        sin=next(iter(procurar(juntar([curvas[s] for s in c["setores"]]),maior=13.5)),None)
        per,t0,dur,ep,et=sin.periodo,sin.t0,sin.duracao,sin.erro_periodo,sin.erro_t0
        pts=[(0,t0,et)];passos=[]
        for s in sorted([x for x in usar if x not in c["setores"]],key=lambda s:min(abs(s-v) for v in c["setores"])):
            k=curvas[s];n=round((float(np.mean(k.tempo[[0,-1]]))-t0)/per);e=float(np.hypot(et,n*ep));e=min(e,per/6)
            l=limpo(k,per,t0,dur+6*e);g=np.arange(-np.ceil(12*e/dur),np.ceil(12*e/dur)+1)*dur/4 if e>.1*dur else np.zeros(1)
            m=[(*medir(l,per,t0+d,dur),d) for d in g];q,f,d=max(m,key=lambda v:v[1]);passos.append({"setor":s,"n":n,"busca_h":round(3*e*24,2),"atraso_h":round(d*24,2),"sn":round(f,2),"ppm":round(q*1e6),"tentativas":len(g)})
            if f>4:
                pts.append((n,t0+n*per+d,max(dur/max(f,1),.004)));a=np.array(pts)
                if len(a)>1:
                    w=1/a[:,2]**2;X=np.c_[np.ones(len(a)),a[:,0]];C=np.linalg.inv((X*w[:,None]).T@X+np.diag([0,1/(ep**2+1e-16)]));b=C@((X*w[:,None]).T@a[:,1]+np.array([0,per/(ep**2+1e-16)]));t0,per=float(b[0]),float(b[1]);et,ep=map(float,np.sqrt(np.diag(C)))
        r["passos"]=passos;r["final"]={"periodo":per,"t0":t0,"duracao_h":dur*24,"erro_periodo":ep}
        ls={s:limpo(curvas[s],per,t0,dur) for s in usar};r["setores"]=[{"setor":s,"busca":s in c["setores"],**dict(zip(("ppm","sn"),[float(v) for v in (lambda z:(z[0]*1e6,z[1]))(medir(ls[s],per,t0,dur))]))} for s in usar]
        fora=[s for s in usar if s not in c["setores"]]
        def soma(t): 
            m=[medir(ls[s],per,t,dur) for s in fora];m=[(a,a/b) for a,b in m if b];w=np.array([1/e**2 for _,e in m]);return float((w*np.array([a for a,_ in m])).sum()/np.sqrt(w.sum()))
        fases=np.linspace(2*dur,per-2*dur,int(min(160,max(20,per/dur*1.5))));nulo=np.array([soma(t0+f) for f in fases]);v=soma(t0)
        r["fora"]={"sn":v,"ruido_sd":float(nulo.std()),"ruido_max":float(nulo.max()),"z":float((v-nulo.mean())/nulo.std()),"n":len(fora)}
        tudo=juntar([curvas[s] for s in usar]);sin=dataclasses.replace(sin,periodo=per,t0=t0)
        testes,extra,l=triar(tudo,sin);r["testes"]=[t.como_dict() for t in testes];r["raio_terras"]=extra["raio_terras"];r["segunda"]=[extra["segunda_sigma"],extra["segunda_profundidade"]*1e6];r["dobrada"]=dobrada(l,sin)
        if "controle" not in c: r["catalogos"]=catalogos(tic,c["ra"],c["dec"])
        for a in P.rglob(f"*{tic}*"): a.unlink(missing_ok=True)
    except Exception as e: r["erro"]=repr(e)[:400]
    return r
v=json.load(open("resultados/varredura.json"));L=[c for c in v["candidatos"] if c["outros_setores"].get("voltou")]
saida={"feito":[]}
def pega(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Sidereus/0.1"}),timeout=200).read().decode(errors="replace")
for nome,u in (("ctoi","https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv"),("toi","https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv"),("planetas","https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_name,tic_id,ra,dec,pl_orbper+from+ps+where+default_flag=1&format=csv")):
    try:
        t=pega(u);li=list(csv.DictReader(io.StringIO(t)));print(nome,len(li),list(li[0])[:12]);ids={str(c["tic"]) for c in L}
        saida[nome]=[{k:x[k] for k in list(x)[:30]} for x in li if any(str(x.get(k,"")).replace("TIC","").strip() in ids for k in ("TIC ID","TIC","tic_id"))]
        if nome=="planetas": saida["perto"]=[(c["tic"],x) for c in L for x in li if x["ra"] and abs(float(x["dec"])-c["dec"])<.03 and abs(float(x["ra"])-c["ra"])*np.cos(np.radians(c["dec"]))<.03]
    except Exception as e: print(nome,"ERRO",repr(e)[:200]);saida[nome]=repr(e)[:200]
if __name__=="__main__":
    with ProcessPoolExecutor(4) as g:
        for r in g.map(olhar,L): saida["feito"].append(r);print(r["tic"],r.get("erro"),r.get("fora"),flush=True)
        vistas={}
        for s in sorted(int(x.stem) for x in INDICE.glob("*.npz")):
            for k in arquivos_do_setor(s,P,O): vistas.setdefault(k,[]).append(s)
        C=[]
        for x in v["controle_estrelas"]:
            s=juntos(vistas[x["tic"]]);C.append({"tic":x["tic"],"setores":s,"outros":[q for q in vistas[x["tic"]] if q not in s],"controle":1,"raio_estrela":None,"temperatura":None,"voltou":x["outros_setores"].get("voltou")})
        saida["controles"]=[]
        for c,r in zip(C,g.map(olhar,C)):
            r.pop("dobrada",None);saida["controles"].append({**r,"voltou":c["voltou"]})
        print("controles",len(C),sum("erro" in r for r in saida["controles"]))
    Path("fotos").mkdir(exist_ok=True);json.dump(saida,open("fotos/conferencia.json","w"),default=float)
