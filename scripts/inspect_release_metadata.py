#!/usr/bin/env python3
"""Release metadata inspection; use pinned versions, never resolve 'latest' mods."""
import concurrent.futures, hashlib, io, json, subprocess, tempfile, zipfile, urllib.request, re
from pathlib import Path
from build_alpha_1_8_4 import fetch_versions, INVENTORY
from check_fabric_dependencies import get
from tune_outbreak_profile import tune

def main():
    repo=Path(".")
    old=json.loads((repo/INVENTORY).read_text())["modrinth_mod_version_ids"].split()
    pins=json.loads((repo/"docs/alpha5-mod-pins.json").read_text())
    replacements={r["old"]:r["id"] for r in pins["replacements"]}
    ids=[replacements.get(v,v) for v in old if v not in {"e4li5aWm","v0nd0uqn"}]+["AcJzoBzu"]
    versions=fetch_versions(ids)
    projects=sorted({v["project_id"] for v in versions.values()})
    import urllib.parse
    project_meta={}
    for i in range(0,len(projects),10):
        # Individual endpoints avoid the batch API's intermittent errors.
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for doc in pool.map(lambda p:json.loads(get("https://api.modrinth.com/v2/project/"+p)),projects[i:i+10]):
                project_meta[doc["id"]]=doc
    def scan(vid):
        v=versions[vid]
        f=next(x for x in v["files"] if x["primary"])
        data=get(f["url"])
        assert hashlib.sha512(data).hexdigest()==f["hashes"]["sha512"]
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            d=json.loads(z.read("fabric.mod.json"),strict=False)
            pm=project_meta[v["project_id"]]
            env={"filename":f["filename"],"id":d["id"],"environment":d.get("environment","*"),"client_side":pm["client_side"],"server_side":pm["server_side"],"depends":d.get("depends",{}),"provides":d.get("provides",[])}
            if vid=="PdOzYHKU":
                with tempfile.TemporaryDirectory() as td:
                    jar=Path(td)/"mod.jar";jar.write_bytes(data)
                    for c in ["EvolvePokemonCriterion","BattleCountableCriterion","CountableCriterion"]:
                        klass="com.cobblemon.mod.common.advancement.criterion."+c
                        b=subprocess.run(["javap","-p","-c","-classpath",str(jar),klass],capture_output=True,text=True,check=True).stdout
                        print("CRITERION "+c, "\n".join(l for l in b.splitlines() if "// String " in l or "getCount" in l or "getTimes" in l or "matches(" in l))
            if vid=="Rlt9c9kz":
                with tempfile.TemporaryDirectory() as td:
                    jar=Path(td)/"mod.jar";jar.write_bytes(data)
                    for n in z.namelist():
                        if n.startswith("cobblemon/outbreaks/config/") and n.endswith(".class") and "$" in n and any(x in n for x in ("SelectionMode","HeightSearchMode","FilterMode","BossbarStyle","ShinyThreshold")):
                            b=subprocess.run(["javap","-p","-c","-classpath",str(jar),n[:-6].replace("/",".")],capture_output=True,text=True,check=True).stdout
                            print("OUTBREAK CODEC",n,"\n".join(l for l in b.splitlines() if "// String " in l or "method_" in l or "implements" in l))
            return env
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(scan,ids))
    Path("dist").mkdir(exist_ok=True)
    Path("dist/rc-environments.json").write_text(json.dumps(results,indent=2)+"\n")
    for r in results:print("ENV "+json.dumps(r))
if __name__=="__main__":main()
