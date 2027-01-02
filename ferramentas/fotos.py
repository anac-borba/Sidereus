import json,subprocess,urllib.parse,urllib.request,os,re,time
UA={"User-Agent":"Sidereus/0.1 (https://github.com/anac-borba/Sidereus; anaclaraborbaa@gmail.com)"}
os.makedirs("fotos",exist_ok=True)
def abrir(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=240).read()
        except Exception as e: erro=e; time.sleep(8*(k+1))
    raise erro
def guardar(nome,dados):
    open("bruta","wb").write(dados)
    r=subprocess.run(["convert","bruta[0]","-resize","2400x2400>","-quality","84",f"fotos/{nome}.jpg"],capture_output=True,text=True)
    print("FOTO",nome,len(dados),r.returncode,r.stderr[:160],flush=True)
achadas=set()
for p in (10996,13285,14265,3941):
    for base in (f"https://svs.gsfc.nasa.gov/{p}/",f"https://svs.gsfc.nasa.gov/api/{p}"):
        try:
            h=abrir(base).decode(errors="replace"); l=sorted(set(re.findall(r'(?:https?://svs\.gsfc\.nasa\.gov)?/vis/[^"\s\\<>]+?\.(?:jpg|png|tif)',h))); print("PAG",base,len(h),len(l),flush=True); achadas|=set(l)
        except Exception as e: print("PAG",base,"ERRO",e,flush=True)
open("fotos/links.txt","w").write("\n".join(sorted(achadas)))
creditos={}
def comuns(chave,par):
    time.sleep(4)
    r=json.loads(abrir("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":1920,**par})))
    if "query" not in r: print(chave,"VAZIO",str(r)[:200],flush=True); return
    for i,pg in enumerate(r["query"]["pages"].values()):
        if "imageinfo" not in pg: print(chave,"sem",pg.get("title"),flush=True); continue
        f=pg["imageinfo"][0];m=f["extmetadata"];k=f"c_{chave}_{i}"
        creditos[k]={"titulo":pg["title"],"tam":[f["width"],f["height"]],"licenca":m.get("LicenseShortName",{}).get("value"),"autor":re.sub("<[^>]+>","",m.get("Artist",{}).get("value",""))[:200],"url":f["descriptionurl"]}
        try: time.sleep(3); guardar(k,abrir(f.get("thumburl") or f["url"]))
        except Exception as e: print(k,"ERRO",e,flush=True)
V="File:SDO's Ultra-high Definition View of 2012 Venus Transit "
comuns("certas",{"titles":"|".join([V+"(304 Angstrom Full Disc 02).jpg",V+"-- Path Sequence.jpg","File:The Earth seen from Apollo 17.jpg","File:Jupiter and its shrunken Great Red Spot.jpg","File:The Sun by the Atmospheric Imaging Assembly of NASA's Solar Dynamics Observatory - 20100819.jpg","File:Jupiter, image taken by NASA's Hubble Space Telescope, June 2019.png"])})
for n,q in {"venus":"SDO 2012 Venus Transit","hmi":"Venus transit HMI continuum","mercurio":"Mercury transit 2019 SDO","tess":"TESS southern sky panorama"}.items():
    comuns(n,{"generator":"search","gsrsearch":q,"gsrnamespace":6,"gsrlimit":6})
json.dump(creditos,open("fotos/creditos.json","w"),ensure_ascii=False,indent=1)
