import json,subprocess,urllib.parse,urllib.request,os,re,time
UA={"User-Agent":"Sidereus/0.1 (https://github.com/anac-borba/Sidereus; anaclaraborbaa@gmail.com)"}
os.makedirs("fotos",exist_ok=True)
def abrir(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=240).read()
        except Exception as e: erro=e; time.sleep(8*(k+1))
    raise erro
def api(**p): return json.loads(abrir("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"format":"json",**p})))
T={"tess1":"KSC-20180213-PH-KLS01 0002 (38478229230).jpg","tess2":"KSC-20180213-PH-KLS01 0003 (26415521908).jpg","tess3":"KSC-20180213-PH-KLS01 0007 (38478224810).jpg","foguete":"Falcon 9 integrado hangar TESS 01.jpg","primeira":"TESS First light.jpg","tess6":"Tess 6.jpg","pc":"TESS Reveals Dazzling Night Sky (SVS14985 - TESS pc bin4 noplanets).jpg","nuvem":"M24 - VST - potw2237a.jpg"}
r=api(action="query",prop="imageinfo",iiprop="url|size|extmetadata",titles="|".join("File:"+t for t in T.values()))
nome={("File:"+v).replace("_"," "):k for k,v in T.items()};cred={}
for pg in r["query"]["pages"].values():
    k=nome.get(pg["title"],pg["title"])
    if "imageinfo" not in pg: print("SEM",k,pg["title"]); continue
    f=pg["imageinfo"][0];m=f["extmetadata"];cred[k]={"titulo":pg["title"],"tam":[f["width"],f["height"]],"licenca":m.get("LicenseShortName",{}).get("value"),"autor":re.sub("<[^>]+>","",m.get("Artist",{}).get("value",""))[:160].strip()}
    open("bruta","wb").write(abrir(f["url"]));time.sleep(2)
    q=["-resize","4096x2048!","-quality","86"] if k=="via" else ["-resize","2400x2400>","-quality","84"]
    x=subprocess.run(["convert","-limit","memory","4GiB","bruta[0]",*q,f"fotos/{k}.webp"],capture_output=True,text=True);print("FOTO",k,cred[k],x.stderr[:100],flush=True)
json.dump(cred,open("fotos/creditos2.json","w"),ensure_ascii=False,indent=1)
