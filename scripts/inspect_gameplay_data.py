"""Inspect exact pinned addon data and criterion bytecode; no JAR redistribution."""
import hashlib, io, json, pathlib, subprocess, tempfile, urllib.request, zipfile

IDS=["PdOzYHKU","pToIDLtC","eg83qtSQ","dcZ53MPy","Rlt9c9kz"]
for vid in IDS:
    req=urllib.request.Request("https://api.modrinth.com/v2/version/"+vid,headers={"User-Agent":"CobbleHorizons QA/1.3 (github.com/ivanantunes/minecraft-cobble-horizons)"})
    v=json.load(urllib.request.urlopen(req,timeout=45))
    f=next((f for f in v["files"] if f["primary"]),v["files"][0])
    data=urllib.request.urlopen(f["url"],timeout=120).read()
    assert hashlib.sha512(data).hexdigest()==f["hashes"]["sha512"]
    print("VERIFIED",vid,f["filename"])
    with tempfile.TemporaryDirectory() as td:
        path=pathlib.Path(td)/"mod.jar"
        path.write_bytes(data)
        with zipfile.ZipFile(path) as z:
            names=z.namelist()
            if vid=="PdOzYHKU":
                print("CRITERION CLASSES", "\\n".join(n for n in names if n.endswith(".class") and ("criterion" in n.lower() or "advancement" in n.lower()))[:18000])
                for n in names:
                    if n.endswith(".class") and ("criterion" in n.lower() or "advancement" in n.lower()) and any(x in n.lower() for x in ("catch", "capture", "party")):
                        print("BYTECODE",n)
                        p=subprocess.run(["javap","-p","-c","-classpath",str(path),n[:-6].replace("/",".")],capture_output=True,text=True,check=True)
                        print(p.stdout[:30000])
                for n in names:
                    if "/advancement/" in n and n.endswith(".json") and ("alpha" in n or "legend" in n or "catch" in n):
                        print(n,z.read(n).decode()[:2500])
            elif vid=="pToIDLtC":
                for n in names:
                    if "/advancement/" in n and n.endswith(".json") and any(k in n for k in ("mega_evolve","mega_accessories","mega_stone","mega_bracelet")):
                        print(n,z.read(n).decode()[:4500])
            elif vid in ("eg83qtSQ","dcZ53MPy"):
                for n in names:
                    if n.endswith("/lang/en_us.json"):
                        lang=json.loads(z.read(n))
                        print("ITEMS",json.dumps({k:v for k,v in lang.items() if k.startswith("item.") and any(word in k for word in ("mew","articuno","zapdos","moltres","lugia","ho_oh","rayquaza","radar","summon"))},ensure_ascii=False)[:10000])
                    if "/advancement/" in n and n.endswith(".json"):
                        print("ADV",n,z.read(n).decode()[:3500])
            else:
                for n in names:
                    if "config" in n.lower() and n.endswith((".json",".toml",".properties")):
                        print("CONFIG",n,z.read(n).decode()[:10000])
                    elif n.endswith(".class") and "config" in n.lower() and "$" not in n:
                        print("CONFIG CLASS",n)
                        p=subprocess.run(["javap","-p","-c","-classpath",str(path),n[:-6].replace("/",".")],capture_output=True,text=True)
                        print(p.stdout[:20000])
