import json,subprocess,urllib.parse,urllib.request,os
UA={"User-Agent":"Sidereus/0.1 (https://github.com/anac-borba/Sidereus)"}
os.makedirs("fotos",exist_ok=True)
def abrir(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=180).read()
def guardar(nome,dados):
    open("bruta","wb").write(dados)
    r=subprocess.run(["convert","bruta[0]","-resize","2400x2400>","-quality","84",f"fotos/{nome}.jpg"],capture_output=True,text=True)
    print(nome,len(dados),r.returncode,r.stderr[:160],flush=True)
fixas={
"tess_sul":"https://svs.gsfc.nasa.gov/vis/a010000/a013200/a013285/Southern_Sky_Still.jpg",
"tess_2022":"https://svs.gsfc.nasa.gov/vis/a010000/a014200/a014265/TESS_NandS_12-2022.jpg",
"tess_tudo":"https://svs.gsfc.nasa.gov/vis/a010000/a013700/a013726/TESS_North-South_Mollweide_Ecliptic_15k.jpg",
"hr8799":"https://cdn.esawebb.org/archives/images/large/weic2504a.jpg",
}
for n,u in fixas.items():
    try: guardar(n,abrir(u))
    except Exception as e: print(n,"ERRO",e,flush=True)
creditos={}
buscas={"venus":"SDO Venus Transit 2012 HMI","venus304":"SDO Ultra-high Definition View 2012 Venus Transit full disc","mercurio":"Mercury transit SDO HMI 2019","tess":"TESS southern sky mosaic","jupiter":"Jupiter Hubble full disk","netuno":"Neptune Voyager 2 flatten crop","hr":"HR 8799 Webb NIRCam","terra":"Blue Marble Apollo 17"}
for n,q in buscas.items():
    try:
        p=urllib.parse.urlencode({"action":"query","format":"json","generator":"search","gsrsearch":q+" filetype:bitmap","gsrnamespace":6,"gsrlimit":5,"prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":1920})
        for i,pg in enumerate(json.loads(abrir("https://commons.wikimedia.org/w/api.php?"+p))["query"]["pages"].values()):
            f=pg["imageinfo"][0];m=f["extmetadata"]
            k=f"c_{n}_{i}";creditos[k]={"titulo":pg["title"],"tam":[f["width"],f["height"]],"licenca":m.get("LicenseShortName",{}).get("value"),"autor":m.get("Artist",{}).get("value","")[:300],"url":f["descriptionurl"]}
            guardar(k,abrir(f.get("thumburl") or f["url"]))
    except Exception as e: print(n,"ERRO",e,flush=True)
json.dump(creditos,open("fotos/creditos.json","w"),ensure_ascii=False,indent=1)
