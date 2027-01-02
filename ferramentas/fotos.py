import json,subprocess,urllib.parse,urllib.request,os,re,time
UA={"User-Agent":"Sidereus/0.1 (https://github.com/anac-borba/Sidereus; anaclaraborbaa@gmail.com)"}
os.makedirs("fotos",exist_ok=True)
def abrir(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=240).read()
        except Exception as e: erro=e; time.sleep(8*(k+1))
    raise erro
def api(**p): return json.loads(abrir("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"format":"json",**p})))
for c in ["Transiting Exoplanet Survey Satellite","TESS launch","Launch of TESS","Photographs by the Hubble Space Telescope of star clusters","Images by the Juno spacecraft","JunoCam images of Jupiter","Sagittarius Star Cloud","Omega Centauri","Photos of Earth's limb","Saturn by Cassini–Huygens","Photographs of Uranus by Voyager 2","Photos of Mars (planet)","True-color images of Venus"]:
    try:
        r=api(action="query",list="categorymembers",cmtitle="Category:"+c,cmlimit=120); print("CAT",c,"|".join(m["title"].replace("File:","") for m in r["query"]["categorymembers"]),flush=True)
    except Exception as e: print("CAT",c,"ERRO",e)
    time.sleep(2)
T={"via":"ESO - Milky Way.jpg","cofia":"Cofia Falcon 9 TESS 03.jpg","pleiades":"Pleiades large.jpg","juno":"PIA22946-Jupiter-RedSpot-JunoSpacecraft-20190212.jpg","limbo":"Top of Atmosphere.jpg","saturno":"Saturn during Equinox.jpg","urano":"Uranus2.jpg","urano2":"Uranus as seen by NASA's Voyager 2 (remastered) - JPEG converted.jpg","marte":"OSIRIS Mars true color.jpg","mercurio":"Mercury in true color.jpg","venus":"Venus-real color.jpg","venus2":"PIA23791-Venus-RealAndEnhancedContrastViews-20200608 (cropped2).jpg","omega":"Omega Centauri by ESO.jpg","sagitario":"Sagittarius Star Cloud.jpg","lua":"FullMoon2010.jpg","noite":"City Lights of the United States 2012 - Suomi NPP satellite.jpg","hubble":"HST-SM4.jpeg","campo":"Hubble ultra deep field high rez edit1.jpg","nascer":"NASA-Apollo8-Dec24-Earthrise.jpg","pontinho":"Pale Blue Dot.png","coroa":"Solar eclipse 1999 4 NR.jpg","proeminencia":"Giant prominence on the sun erupted.jpg","carina":"NASA’s Webb Reveals Cosmic Cliffs, Glittering Landscape of Star Birth.jpg"}
r=api(action="query",prop="imageinfo",iiprop="url|size|extmetadata",titles="|".join("File:"+t for t in T.values()))
nome={("File:"+v).replace("_"," "):k for k,v in T.items()};cred={}
for pg in r["query"]["pages"].values():
    k=nome.get(pg["title"],pg["title"])
    if "imageinfo" not in pg: print("SEM",k,pg["title"]); continue
    f=pg["imageinfo"][0];m=f["extmetadata"];cred[k]={"titulo":pg["title"],"tam":[f["width"],f["height"]],"licenca":m.get("LicenseShortName",{}).get("value"),"autor":re.sub("<[^>]+>","",m.get("Artist",{}).get("value",""))[:160].strip()}
    open("bruta","wb").write(abrir(f["url"]));time.sleep(2)
    q=["-resize","4096x2048!","-quality","86"] if k=="via" else ["-resize","2400x2400>","-quality","84"]
    x=subprocess.run(["convert","-limit","memory","4GiB","bruta[0]",*q,f"fotos/{k}.webp"],capture_output=True,text=True);print("FOTO",k,cred[k],x.stderr[:100],flush=True)
json.dump(cred,open("fotos/creditos.json","w"),ensure_ascii=False,indent=1)
