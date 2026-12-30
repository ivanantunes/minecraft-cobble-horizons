#!/usr/bin/env python3
"""Integrated 1.3.1 secondary repairs. Every change is derived from pinned files or log evidence.
No changes to player data, mod JARs, quest IDs, trainer progression, prices or rewards.
"""
import concurrent.futures, copy, hashlib, io, json, pathlib, re, subprocess, tempfile, tomllib, zipfile
from collections import Counter
from build_stability_hotfix import verified_jar, jbytes, COMPAT, Q

DATA="data/mambience/ma_footsteps.json"
MISSING={"water_surface","freshwater","underwater","flowers","river"}
SHADER="shaderpacks/MakeUp-UltraFast-9.6.zip"
WORLDGEN="data/legendarymonuments/worldgen/structure/traditional_village/nonlegendary.json"
VILLAGE_POOL="data/legendarymonuments/worldgen/template_pool/traditional_village/nonlegendary/center.json"
def check_waystones_schema(jar, raw):
    config=tomllib.loads(raw.decode())
    # Read the actual fields of every section, not the old copied comments.
    mapping={"blueMap":"BlueMap","client":"Client","compatibility":"Compatibility","general":"General","inventoryButton":"InventoryButton","teleports":"Teleports","worldGen":"WorldGen"}
    result={}
    with tempfile.TemporaryDirectory() as td:
        path=pathlib.Path(td)/"waystones.jar"
        with zipfile.ZipFile(path,"w") as z:
            for n in jar.namelist():z.writestr(n,jar.read(n))
        for group, cls in mapping.items():
            proc=subprocess.run(["javap","-p","-classpath",str(path),"net.blay09.mods.waystones.config.WaystonesConfigData$"+cls],capture_output=True,text=True,check=True)
            fields=dict((name,typ) for typ,name in re.findall(r"(?m)^  public ([^;\n]+?) (\w+);$",proc.stdout) if "static " not in typ)
            if set(fields)!=set(config[group]):raise ValueError("Waystones schema mismatch "+group+": "+str(set(fields)^set(config[group])))
            for name,typ in fields.items():
                value=config[group][name]
                if typ=="boolean" and not isinstance(value,bool):raise ValueError(name+" must be boolean")
                if typ=="int" and type(value) is not int:raise ValueError(name+" must be int")
                if typ.startswith("java.util.") and typ!="java.lang.String" and not isinstance(value,list):raise ValueError(name+" must be list")
                if typ not in {"boolean","int"} and not typ.startswith("java.util.") and not isinstance(value,str):raise ValueError(name+" must be string")
            result[group]=len(fields)
    assert config["general"]["allowEveryoneToManageGlobalWaystones"] is False
    assert config["general"]["defaultVisibility"]=="ACTIVATION"
    return result

def footstep_patch(jar,source):
    builtin=json.loads(jar.read(DATA))
    groups=json.loads((source/"docs/qa/footstep-suggestions-test1.json").read_text())["groups"]
    materials={p.rsplit("/",1)[-1][:-5] for p in jar.namelist() if p.startswith("data/mambience/ma_materials/") and p.endswith(".json")}
    mapping={};counts=Counter()
    for suggested,ids in groups.items():
        # An empty suggestion is intentional silence; null means no matching
        # sound group. Use the native stone material only for undefined groups.
        selected="stone" if suggested=="null" else suggested
        if selected and not set(selected.split(","))<=materials:raise ValueError("Unknown sound material "+selected)
        for ident in ids:
            if ident in mapping:raise ValueError("Duplicate block "+ident)
            mapping[ident]=selected
        counts[suggested]+=len(ids)
    assert len(mapping)==8294 and counts["null"]==275 and counts[""]==10
    # Keep original definitions and armor mappings; the mod merges replace=false.
    overlap=set(mapping)&set(builtin["blocks"])
    overlay={k:v for k,v in mapping.items() if k not in overlap}
    combined=dict(builtin["blocks"]);combined.update(overlay)
    assert set(mapping)<=set(combined)
    doc={"replace":False,"blocks":overlay,"armor":{}}
    return doc,{"reported_unique_blocks":len(mapping),"added":len(overlay),"already_defined":len(overlap),"fallback_stone":counts["null"],"intentional_silence":counts[""],"native_blocks":len(builtin["blocks"]),"native_armor":len(builtin["armor"]),"materials_verified":len(materials)}

def myths_patch(myths,cob):
    current={p.rsplit("/",1)[-1][:-5]:json.loads(cob.read(p)) for p in cob.namelist() if "/spawn_detail_presets/" in p and p.endswith(".json")}
    if MISSING.intersection(current):raise ValueError("Upstream presets unexpectedly changed")
    assert current["water"]["condition"]["fluid"]=="#minecraft:water"
    assert "neededNearbyBlocks" in current["foliage"]["condition"]
    # Native water predicate works with the original surface/submerged context.
    # The old freshwater label was combined with underwater on ocean-only
    # encounters; keep those explicit ocean biomes rather than making them
    # mutually exclusive. Flower/river retain local environmental constraints.
    renames={"water_surface":"water","freshwater":"water","underwater":"water","flowers":"cobblehorizons_flower_nearby","river":"cobblehorizons_river_bank"}
    overlays={
      "data/cobblemon/spawn_detail_presets/cobblehorizons_flower_nearby.json":{"condition":{"neededNearbyBlocks":["#minecraft:flowers"]}},
      "data/cobblemon/spawn_detail_presets/cobblehorizons_river_bank.json":{"condition":{"neededNearbyBlocks":["minecraft:water"]}},
    }
    changes=[];refs=0
    for n in myths.namelist():
        if "/spawn_pool_world/" not in n or not n.endswith(".json"):continue
        before=json.loads(myths.read(n));after=copy.deepcopy(before)
        for b,a in zip(before.get("spawns",[]),after.get("spawns",[])):
            old=b.get("presets",[])
            missing=MISSING.intersection(old)
            if not missing:continue
            if "water_surface" in missing and b.get("context")!="surface":raise ValueError("Unexpected surface context "+n)
            if {"freshwater","underwater"}&missing and b.get("context")!="submerged":raise ValueError("Unexpected underwater context "+n)
            if "freshwater" in missing and ("underwater" not in old or not any("ocean" in x for x in b.get("condition",{}).get("biomes",[]))):raise ValueError("Freshwater/ocean assumption not met "+n)
            if {"flowers","river"}&missing and b.get("context")!="grounded":raise ValueError("Unexpected grounded context "+n)
            a["presets"]=list(dict.fromkeys(renames.get(k,k) for k in old))
            restored=copy.deepcopy(a);restored["presets"]=old
            assert restored==b
            refs+=sum(x in MISSING for x in old);changes.append({"id":b["id"],"before":old,"after":a["presets"]})
        if after!=before:overlays[n]=after
    assert len(changes)==17 and refs==23, (len(changes),refs)
    known=set(current)|{"cobblehorizons_flower_nearby","cobblehorizons_river_bank"}
    for n,v in overlays.items():
        if "/spawn_pool_world/" in n:
            for spawn in v.get("spawns",[]):
                assert set(spawn.get("presets",[]))<=known,(n,spawn.get("presets"))
    return overlays,{"definitions":len(changes),"obsolete_references":refs,"changes":changes,"note":"Original spawn IDs, contexts, weights, levels, biome filters, key items and other conditions preserved. Flower/river nearby constraints are targeted compatibility replacements; encounter runtime still needs observation."}

def village_patch(lm):
    doc=json.loads(lm.read(WORLDGEN));pool=json.loads(lm.read(VILLAGE_POOL))
    targets=[]
    for item in pool["elements"]:
        loc=item["element"].get("location")
        if not isinstance(loc,str):raise ValueError("Unexpected village pool element")
        ns,path=loc.split(":",1);targets.append("data/"+ns+"/structure/"+path+".nbt")
    # This variant's referenced template is missing from the pinned JAR.
    # Do not delete the structure registry ID or alter the existing world's chunks.
    missing=[n for n in targets if n not in lm.namelist()]
    if len(missing)!=len(targets) or not targets:raise ValueError("Village template evidence changed; inspect NBT before proceeding")
    old=doc["biomes"];doc["biomes"]="#cobblehorizons:stability/disabled_traditional_village"
    return {WORLDGEN:doc,"data/cobblehorizons/tags/worldgen/biome/stability/disabled_traditional_village.json":{"replace":False,"values":[]}},{"missing_templates":missing,"original_biomes":old,"generation":"disabled for the broken nonlegendary variant only; existing chunks and structure ID retained"}

def apply(entries,manifest,source):
    files=manifest["files"]
    # Only one optional shader with a reported unresolved expression is removed.
    # Keep Iris, Sodium, Complementary and BSL exactly as before.
    assert sum(f["path"]==SHADER for f in files)==1
    manifest["files"]=[f for f in files if f["path"]!=SHADER]
    manifest["versionId"]="1.3.1-rc.1";manifest["name"]="CobbleHorizons 1.3.1 RC1 — Stability Hotfix"
    manifest["summary"]="Integrated stability candidate: restored quests, safer encounters, sound mappings and configuration fixes."
    entries["modrinth.index.json"]=jbytes(manifest)
    for path in ["config/waystones-common.toml","config/global_packs.toml","config/defaultoptions/options.txt","config/modernfix-mixins.properties","config/drippyloadingscreen/options.txt"]:
        entries["overrides/"+path]=(source/path).read_bytes()
    # Keep the same tested pack order in both Default Options profiles.
    extra="overrides/config/defaultoptions/extra/options.txt"
    main=entries["overrides/config/defaultoptions/options.txt"].decode()
    packs=next(l for l in main.splitlines() if l.startswith("resourcePacks:"))
    if extra in entries:
        text=entries[extra].decode();entries[extra]=re.sub(r"(?m)^resourcePacks:.*$",packs,text).encode()
    # ETF already fell back to defaults in the passing player test. Do not
    # distribute a stale JSON that the exact version rejected.
    entries.pop("overrides/config/entity_texture_features.json",None)
    assert tomllib.loads(entries["overrides/config/global_packs.toml"].decode())["resourcepacks"]["required"]==[]
    assert tomllib.loads(entries["overrides/config/global_packs.toml"].decode())["datapacks"]["required"]==["datapacks/"]
    prefixes=["Mambience-","waystones-","MythsAndLegends-","Cobblemon-fabric-","legendarymonuments-"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        ma,way,myths,cob,lm=list(pool.map(verified_jar,[next(f for f in files if f["path"].startswith("mods/"+prefix)) for prefix in prefixes]))
    foot,foot_report=footstep_patch(ma,source)
    # MAmbience loads its own clientside datapacks separately, even in a local
    # client. Global Packs installs the same overlay on the integrated server.
    entries[COMPAT+DATA]=jbytes(foot)
    client="overrides/config/mambience/clientside_datapacks/CobbleHorizons-Footsteps/"
    entries[client+"pack.mcmeta"]=jbytes({"pack":{"pack_format":48,"description":"CobbleHorizons block material mappings"}})
    entries[client+DATA]=jbytes(foot)
    spawn,spawn_report=myths_patch(myths,cob)
    village,village_report=village_patch(lm)
    for n,v in {**spawn,**village}.items():entries[COMPAT+n]=jbytes(v)
    schema=check_waystones_schema(way,entries["overrides/config/waystones-common.toml"])
    for z in (ma,way,myths,cob,lm):z.close()
    return {"footsteps":foot_report,"myths":spawn_report,"village":village_report,"waystones_schema_fields":schema,
      "removed_shader":SHADER,"etf":"stale bundled override omitted; native defaults on fresh install",
      "resourcepacks":"all four existing files retained; selection delegated to Default Options",
      "modernfix":"vanilla DFU initialization; redundant biome temperature mixin disabled",
      "remaining_limits":["No dedicated server or full campaign certification", "Modded DataFixer registrations are upstream; do not suppress messages", "Other previously reported texture/model and audio warnings lack reproducible current failure; no speculative JAR edits", "Optional shaders and runtime encounter probabilities require graphical/gameplay validation"]}
