#!/usr/bin/env python3
"""Build 1.3.1 from the exact published archive, without mutating worlds.
Generate small compatibility data overlays from the exact, hash-verified installed JARs.
"""
import argparse, hashlib, io, json, pathlib, re, zipfile, urllib.request, concurrent.futures
from collections import Counter

BASE_URL="https://github.com/ivanantunes/minecraft-cobble-horizons/releases/download/v1.3.0/CobbleHorizons.1.3.0.mrpack"
BASE_SHA="9e7316de5af5533a7830a8bb5568dbc24ae9658bff6e2f50914562e97513482a"
QUESTS=("evolve_first","evolve_05","evolve_15","battle_10","battle_25","research_battle_100","research_evolve_30","research_champion_first_battle")
Q="datapacks/CobbleHorizons-QuestZ/data/cobblehorizons/advancement/questz/"
COMPAT="overrides/datapacks/CobbleHorizons-Stability/"
REMOVED="mods/cobblemon_outbreaks-fabric-1.1.2.jar"
VERSION="1.3.1-rc.1"
def jbytes(x):return (json.dumps(x,indent=2,ensure_ascii=False)+"\n").encode()
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"CobbleHorizons/1.3.1 stability QA"}),timeout=120) as r:return r.read()
def verified_jar(f):
    b=get(f["downloads"][0])
    if len(b)!=f["fileSize"] or hashlib.sha512(b).hexdigest()!=f["hashes"]["sha512"] or hashlib.sha1(b).hexdigest()!=f["hashes"]["sha1"]:raise ValueError("JAR hash mismatch "+f["path"])
    return zipfile.ZipFile(io.BytesIO(b))
def patch_data(manifest):
    # The user log identifies the exact failing registry keys and resources.
    mods={f["path"]:f for f in manifest["files"]}
    prefixes=["mods/Cobblemon-fabric-","mods/legendarymonuments-fabric-","mods/cobblemonextrastructures-"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        cob,lm,extra=list(pool.map(verified_jar,[next(f for p,f in mods.items() if p.startswith(k)) for k in prefixes]))
    report={"loot":[],"extra_advancement":[],"pending":[],"spawn_presets":[]}
    patch={}
    def has_item(id):
        ns,name=id.split(":")
        return f"assets/{ns}/models/item/{name}.json" in cob.namelist() or "item."+ns+"."+name in json.loads(cob.read(f"assets/{ns}/lang/en_us.json"))
    replacements={"cobblemon:black_apricorn_sprout":"cobblemon:black_apricorn","cobblemon:blue_apricorn_sprout":"cobblemon:blue_apricorn","cobblemon:tomato_berry":"cobblemon:tamato_berry"}
    for old,new in list(replacements.items()):
        if not has_item(new):raise ValueError("Replacement lacks asset evidence: "+new)
    def replace(obj, mapping, counts):
        if isinstance(obj,dict):return {k:replace(v,mapping,counts) for k,v in obj.items()}
        if isinstance(obj,list):return [replace(v,mapping,counts) for v in obj]
        if isinstance(obj,str) and obj in mapping:counts[obj]+=1;return mapping[obj]
        return obj
    for rel in ["chests/tower_spawner_dark","spawners/dojo/dark_tower_spawner","chests/tower_spawner_water","spawners/dojo/water_tower_spawner"]:
        n="data/legendarymonuments/loot_table/"+rel+".json"
        counts=Counter();d=replace(json.loads(lm.read(n)),replacements,counts)
        if not counts:raise ValueError("Expected bad item absent: "+n)
        patch[COMPAT+n]=jbytes(d);report["loot"].append({"path":n,"replaced":dict(counts)})
    n="data/cobblemonextrastructures/advancement/sprout_tower.json"
    d=json.loads(extra.read(n))
    # Preserve original trigger and location; change only the missing display item.
    if d.get("display",{}).get("icon",{}).get("id")=="cobblemonextrastructures:bellsprout_statue" and has_item("cobblemon:poke_ball"):
        d["display"]["icon"]["id"]="cobblemon:poke_ball"
        patch[COMPAT+n]=jbytes(d);report["extra_advancement"].append(n)
    else:report["pending"].append("Inspect sprout_tower: missing item also used outside display or icon shape differs")
    # Detect remaining statue references in the complete advancement. Do not
    # rewrite gameplay criteria to an unrelated item just to hide a load error.
    if "cobblemonextrastructures:bellsprout_statue" in json.dumps(d):
        patch.pop(COMPAT+n,None)
        report["extra_advancement"]=[]
        report["pending"].append("sprout_tower references missing statue in gameplay criteria")
    # Do not change the village jigsaw origin blindly. Record exact source
    # definition and pool for follow-up on a disposable generated world.
    for n in lm.namelist():
        if n.startswith("data/legendarymonuments/worldgen/structure/") and n.endswith(".json"):
            d=json.loads(lm.read(n))
            if d.get("start_jigsaw_name")=="legendarymonuments:traditional_village/nonlegendary/start":
                report["village_jigsaw"]={"path":n,"start_pool":d.get("start_pool"),"start_jigsaw_name":d.get("start_jigsaw_name")}
    report["pending"].extend(["Traditional Village starting jigsaw requires NBT/pool verification and new-chunk runtime test", "Obsolete spawn presets require matching actual source and replacement conditions", "MakeUp shader expression, audio stream/reload, resource-pack copying, footstep spam, model/texture warnings, DataFixer messages remain under investigation; no log suppression"])
    report["spawn_presets"]=[n for n in cob.namelist() if "/spawn_detail_presets/" in n and n.endswith(".json")][:100]
    patch[COMPAT+"pack.mcmeta"]=jbytes({"pack":{"pack_format":48,"description":"CobbleHorizons 1.3.1 — targeted compatibility fixes"}})
    return patch,report
def build(base,out,source,online=True):
    b=base.read_bytes()
    if hashlib.sha256(b).hexdigest()!=BASE_SHA:raise ValueError("Not the exact published 1.3.0 baseline")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if z.testzip():raise ValueError("Corrupt baseline")
        entries={n:z.read(n) for n in z.namelist()}
    m=json.loads(entries["modrinth.index.json"])
    original=list(m["files"])
    if sum(f["path"]==REMOVED for f in original)!=1:raise ValueError("Outbreak manifest mismatch")
    m["files"]=[f for f in original if f["path"]!=REMOVED]
    m["versionId"]=VERSION;m["name"]="CobbleHorizons 1.3.1 RC1 — Stability Hotfix";m["summary"]="Test build: restore campaign predicates and prevent the incompatible Outbreaks crash."
    entries["modrinth.index.json"]=jbytes(m)
    entries.pop("overrides/config/cobblemon_outbreaks.json",None)
    for name in QUESTS:
        p=Q+name+".json"
        before=json.loads(entries["overrides/"+p])
        after=json.loads((source/p).read_bytes())
        # Exact semantic change only: wrap player predicate, retain keys,
        # requirements, progress identity, reward and all other conditions.
        expected=json.loads(json.dumps(before))
        hits=0
        for c in expected["criteria"].values():
            if c["trigger"] in {"cobblemon:battles_won","cobblemon:pokemon_evolved"}:
                prev=c["conditions"]["player"]
                c["conditions"]["player"]=[{"condition":"minecraft:entity_properties","entity":"this","predicate":prev}]
                hits+=1
        if hits!=1 or after!=expected:raise ValueError("Unexpected quest change: "+p)
        entries["overrides/"+p]=jbytes(after)
    for p in ["config/iris.properties","config/drippyloadingscreen/options.txt"]:
        entries["overrides/"+p]=(source/p).read_bytes()
    report={"baseline_sha256":BASE_SHA,"version":VERSION,"removed":[REMOVED],"direct_quest_fixes":list(QUESTS),"dependent_quests_expected_restored":27,"remaining_mods":sum(f["path"].startswith("mods/") for f in m["files"]),"manifest_files":len(m["files"])}
    if online:
        patches,details=patch_data(m)
        entries.update(patches)
        report.update(details)
        from finalize_stability import apply
        report["secondary"]=apply(entries,m,source)
        report["manifest_files"]=len(m["files"])
        report["pending"]=report["secondary"]["remaining_limits"]
    else:report["pending"]=["Third-party loot/structure corrections require the online CI build; core-only local test is not full hotfix"]
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,data in sorted(entries.items()):
            info=zipfile.ZipInfo(n,(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.startswith("overrides/"+Q) and n.endswith(".json")])==151
    report["sha256"]=hashlib.sha256(out.read_bytes()).hexdigest()
    report["runtime_validated"]=False
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--baseline",type=pathlib.Path,required=True);p.add_argument("--output",type=pathlib.Path,required=True);p.add_argument("--report",type=pathlib.Path,required=True);p.add_argument("--core-only",action="store_true");a=p.parse_args()
    result=build(a.baseline,a.output,pathlib.Path("."),not a.core_only)
    a.report.write_bytes(jbytes(result));print(json.dumps(result,indent=2))
