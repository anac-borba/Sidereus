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
V="SDO's Ultra-high Definition View of 2012 Venus Transit "
for n,f,c in (("sol_grande",V+"(304 Angstrom Full Disc 02).jpg",["-resize","3600x3600>","-quality","80"]),("caminho_grande",V+"-- Path Sequence.jpg",["-resize","3200x3200>","-colorspace","Gray","-quality","82"])):
    open("bruta","wb").write(abrir("https://commons.wikimedia.org/wiki/Special:FilePath/"+urllib.parse.quote(f)))
    r=subprocess.run(["convert","bruta[0]",*c,f"fotos/{n}.webp"],capture_output=True,text=True);print(n,os.path.getsize("bruta"),r.stderr[:200],flush=True)
