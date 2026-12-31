#!/usr/bin/env python3
"""Inspect exact retained third-party resources for remaining logged compatibility issues."""
import io, json, zipfile, pathlib, concurrent.futures, sys, gzip
from build_stability_hotfix import verified_jar
MISSING={"water_surface","freshwater","underwater","flowers","river"}
def main():
    with zipfile.ZipFile(sys.argv[1]) as z:m=json.loads(z.read("modrinth.index.json"))
    files=[f for f in m["files"] if f["path"].startswith("mods/")]
    def scan(f):
        with verified_jar(f) as jar:
            records=[];presets={};matches=[]
            for n in jar.namelist():
                if "/spawn_detail_presets/" in n and n.endswith(".json"):
                    presets[n]=json.loads(jar.read(n))
                if "/spawn_pool_world/" in n and n.endswith(".json"):
                    try:d=json.loads(jar.read(n))
                    except ValueError:continue
                    for spawn in d.get("spawns",[]):
                        if isinstance(spawn,dict) and MISSING.intersection(spawn.get("presets",[])):
                            matches.append({"file":n,"id":spawn.get("id"),"presets":spawn.get("presets"),"context":spawn.get("context"),"condition":spawn.get("condition"),"anticondition":spawn.get("anticondition")})
            pool="data/legendarymonuments/worldgen/template_pool/traditional_village/nonlegendary/center.json"
            if pool in jar.namelist():
                d=json.loads(jar.read(pool));records.append({"pool":d})
                for item in d.get("elements",[]):
                    loc=item.get("element",{}).get("location")
                    if isinstance(loc,str):
                        ns,n=loc.split(":");path=f"data/{ns}/structure/{n}.nbt"
                        if path in jar.namelist():
                            raw=jar.read(path)
                            if raw[:2]==b"\x1f\x8b":raw=gzip.decompress(raw)
                            import re
                            strs=sorted(set(x.decode("ascii") for x in re.findall(rb"legendarymonuments:[a-z0-9_./-]+",raw)))
                            records.append({"nbt":path,"jigsaw_strings":strs})
            return {"file":f["path"],"presets":presets,"spawn_matches":matches,"jigsaw":records}
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as p: result=list(p.map(scan,files))
    result=[r for r in result if r["presets"] or r["spawn_matches"] or r["jigsaw"]]
    pathlib.Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
    for r in result:
        if r["spawn_matches"] or r["jigsaw"]: print(json.dumps({"file":r["file"],"matches":r["spawn_matches"],"jigsaw":r["jigsaw"]}))
if __name__=="__main__":main()
