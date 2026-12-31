#!/usr/bin/env python3
"""Inspect pinned jar resources and legacy presets; no game/save writes."""
import io, json, zipfile, sys, pathlib, subprocess, tempfile
from build_stability_hotfix import verified_jar, get
from concurrent.futures import ThreadPoolExecutor
def main():
    with zipfile.ZipFile(sys.argv[1]) as z:m=json.loads(z.read("modrinth.index.json"))
    mods=[f for f in m["files"] if f["path"].startswith("mods/")]; names=["Mambience-","waystones-","balm-","entity_texture_features-","legendarymonuments-","MythsAndLegends-","globalpacks-"]
    with ThreadPoolExecutor(max_workers=7) as pool: jars=list(pool.map(verified_jar,[next(f for f in mods if f["path"].startswith("mods/"+n)) for n in names]))
    report={}
    for n,z in zip(names,jars):
        matches=[p for p in z.namelist() if p.endswith(".class") and (("Config" in p and ("waystones/config/" in p or "ETFConfig" in p or "balm/api/config/" in p)) or (n=="Mambience-" and any(k in p for k in ["FootstepLoader","DataLoader","MaterialLoader","Config.class"])))]; report[n]={"classes":matches}
        if n=="Mambience-":
            report[n]["data_files"]=[p for p in z.namelist() if "ma_footsteps" in p or "/ma_materials/" in p]
            report[n]["footstep_sample"]={k:len(v) if isinstance(v,dict) else v for k,v in json.loads(z.read("data/mambience/ma_footsteps.json")).items()}
        if n=="legendarymonuments-":report[n]["village_files"]=[p for p in z.namelist() if "traditional_village/nonlegendary" in p and p.endswith((".nbt",".json"))]
        if n=="MythsAndLegends-":report[n]["spawn_paths"]=[p for p in z.namelist() if "/spawn_pool_world/" in p]
        if n in {"waystones-","entity_texture_features-","Mambience-"}:
            with tempfile.TemporaryDirectory() as td:
                jar=pathlib.Path(td)/"mod.jar"
                # Reconstruct archive from already verified bytes for javap inspection.
                with zipfile.ZipFile(jar,"w") as j:
                    for path in z.namelist():j.writestr(path,z.read(path))
                for c in matches:
                    if n=="waystones-" and not (c.endswith("WaystonesConfig.class") or "$" in c):continue
                    if n=="entity_texture_features-" and not ("ETFConfig.class" in c or "$" in c):continue
                    proc=subprocess.run(["javap","-p","-c","-classpath",str(jar),c[:-6].replace("/",".")],capture_output=True,text=True)
                    if proc.returncode==0:
                        lines=[l for l in proc.stdout.splitlines() if " // String " in l or "putfield" in l or "public " in l or "private " in l]
                        report[n].setdefault("bytecode",{})[c]=lines[:180]
    # Restore exact old preset definitions as evidence; do not guess their conditions.
    old=get("https://github.com/ivanantunes/minecraft-cobble-horizons/releases/download/v1.2.0/CobbleHorizons.1.2.0.mrpack")
    import hashlib
    assert hashlib.sha256(old).hexdigest()=="fccfeb290946191c30f6c5e2783fc90e3564e04b36d3794d8c666d73ce57a40a"
    with zipfile.ZipFile(io.BytesIO(old)) as z:m=json.loads(z.read("modrinth.index.json"))
    with verified_jar(next(f for f in m["files"] if f["path"].startswith("mods/Cobblemon-fabric-"))) as z:
        report["legacy_presets"]={p:json.loads(z.read(p)) for p in z.namelist() if "/spawn_detail_presets/" in p and p.rsplit("/",1)[-1] in {"water_surface.json","freshwater.json","underwater.json","flowers.json","river.json"}}
    pathlib.Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+"\n")
    print("EVIDENCE "+json.dumps({k:v if k=="legacy_presets" else {a:b for a,b in v.items() if a not in {"bytecode","data_files","spawn_paths","classes","village_files"}} for k,v in report.items()}))
    print("VILLAGE "+json.dumps(report["legendarymonuments-"]["village_files"]))
if __name__=="__main__":main()
