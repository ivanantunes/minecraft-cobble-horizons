#!/usr/bin/env python3
"""Resolve ONLY user-requested updates for Minecraft 1.21.1 Fabric, inspect JARs.
Does not update the pack. The report supports an explicit pinned version decision.
"""
import concurrent.futures, hashlib, io, json, re, urllib.parse, urllib.request, zipfile
from pathlib import Path
TARGETS = [["4I1XuqiY","90RfzkYP","3.3.17"],["BVzZfTc1","AMUABkxD","7.2.11"],["lhGA9TYQ","Pzc2FP5K","13.0.12"],["MBAkmtvl","HY6fKMHC","21.0.68"],["9s6osm5g","HpMb5wGb","15.0.166"],["AXY1OO9m","54k31lEX","1.2.1"],["bI8Nt3uA","wq3mHFqw","2.5.1"],["SszvX85I","pToIDLtC","1.4+1.8.4+1.21.1-release"],["v3CYg2V9","7zThwKvH","3.2.1"],["P7dR8mSH","5SwzqWUu","0.116.19"],["Ha28R6CL","SKW1BTL3","1.14.4"],["Wq5SjeWM","NlGYrvFz","3.11.2"],["5ZwdcRci","aLnBqxFW","1.6.16"],["SNVQ2c0g","SkOpGlI6","1.0.49"],["CaOWby9K","eg83qtSQ","2.0.1"],["ccKDOlHs","m3XmDd8j","0.13.0-alpha.15.1"],["q1Xo6imm","AcJzoBzu","1.2.0"],["lRwTUnD7","rgfBfnW9","0.19.3"],["3sLJoaQH","TWiuaa3o","0.8"],["AANobbMI","SMxNOGZ6","0.8.15"],["ZouiUX7t","ZpG2rY0c","3.0.0"],["LOpKHB2A","nSAwjAk4","21.1.48"]]
# JS-style list above is also a valid Python list of strings.
BASE = "https://api.modrinth.com/v2/"
HEADERS = {"User-Agent":"CobbleHorizons/1.3 dependency audit (+https://github.com/ivanantunes/minecraft-cobble-horizons)"}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90) as r:
        return r.read()
def api(path): return json.loads(get(BASE+path))
def jar(v):
    f=next((f for f in v["files"] if f["primary"] and f["filename"].endswith(".jar")),None)
    if not f: raise ValueError("No primary JAR")
    data=get(f["url"])
    assert len(data)==f["size"] and hashlib.sha512(data).hexdigest()==f["hashes"]["sha512"],"Integrity mismatch"
    z=zipfile.ZipFile(io.BytesIO(data))
    # Fabric's Gson permits certain raw characters; retain strict JSON otherwise.
    d=json.loads(z.read("fabric.mod.json"),strict=False)
    return z,d,f
def inspect(row):
    pid,old,wanted=row
    query=urllib.parse.urlencode({"game_versions":json.dumps(["1.21.1"]),"loaders":json.dumps(["fabric"])})
    candidates=api("project/"+pid+"/version?"+query)
    pattern=r"(?<![0-9.])"+re.escape(wanted)+r"(?![0-9.])"
    matches=[v for v in candidates if re.search(pattern,v["version_number"]) and "1.21.1" in v["game_versions"] and "fabric" in v["loaders"]]
    res={"project":pid,"old":old,"requested":wanted,"available":[[v["id"],v["version_number"]] for v in candidates[:5]]}
    if len(matches)!=1:
        res["matches"]=[[v["id"],v["version_number"]] for v in matches]
        res["status"]="not_unique"
        return res
    v=matches[0];res.update({"id":v["id"],"version":v["version_number"],"type":v["version_type"],"dependencies":v["dependencies"],"changelog":(v.get("changelog") or "")[:700]})
    try:
        z,d,f=jar(v)
        res.update({"status":"verified","filename":f["filename"],"mod_id":d["id"],"jar_version":d["version"],"depends":d.get("depends",{}),"breaks":d.get("breaks",{}),"conflicts":d.get("conflicts",{}),"provides":d.get("provides",[])})
        if pid=="SszvX85I":
            for name in ("get_any_mega_bracelet","get_any_mega_stone","mega_evolve"):
                path="data/mega_showdown/advancement/mega_showdown/mega/"+name+".json"
                res.setdefault("mega_advancements",{})[name]=json.loads(z.read(path)).get("criteria")
        if pid=="q1Xo6imm":
            res["chapter_classes"]=[n for n in z.namelist() if n.endswith(".class") and ("chapter" in n.lower() or "questdata" in n.lower())][:12]
        if pid=="3sLJoaQH":
            res["structures"]=sum(n.endswith(".nbt") and "/structure/" in n for n in z.namelist())
            res["trainer_refs"]=[n for n in z.namelist() if "brock" in n.lower()][:10]
    except Exception as e: res.update({"status":"inspection_error","error":str(e)})
    return res
def safe(row):
    try: return inspect(row)
    except Exception as e:return {"project":row[0],"old":row[1],"requested":row[2],"status":"error","error":str(e)}
def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: report=list(pool.map(safe,TARGETS))
    Path("dist").mkdir(exist_ok=True)
    Path("dist/december-update-audit.json").write_text(json.dumps(report,indent=2)+"\n")
    for row in report: print("UPDATE "+json.dumps(row,ensure_ascii=True))
if __name__=="__main__": main()
