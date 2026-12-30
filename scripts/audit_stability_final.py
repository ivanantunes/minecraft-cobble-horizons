#!/usr/bin/env python3
"""Check the actual final archive against the immutable released baseline."""
import json,sys,zipfile,hashlib,pathlib,tomllib
from build_stability_hotfix import Q,QUESTS,COMPAT,REMOVED
from finalize_stability import DATA,SHADER,MISSING,WORLDGEN
def main():
    with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile(sys.argv[2]) as new:
        assert new.testzip() is None
        a=json.loads(old.read("modrinth.index.json"));b=json.loads(new.read("modrinth.index.json"))
        assert b["versionId"]=="1.3.1-rc.1"
        assert b["files"]==[f for f in a["files"] if f["path"] not in {REMOVED,SHADER}]
        assert a["dependencies"]==b["dependencies"] and len(b["files"])==73
        ids=[n for n in old.namelist() if n.startswith("overrides/"+Q) and n.endswith(".json")]
        assert len(ids)==151 and set(ids)=={n for n in new.namelist() if n.startswith("overrides/"+Q) and n.endswith(".json")}
        changed=[]
        for n in ids:
            if old.read(n)!=new.read(n):
                before=json.loads(old.read(n));after=json.loads(new.read(n))
                for c in after["criteria"].values():
                    if c["trigger"] in {"cobblemon:battles_won","cobblemon:pokemon_evolved"}:c["conditions"]["player"]=c["conditions"]["player"][0]["predicate"]
                assert before==after,n;changed.append(n.rsplit("/",1)[-1][:-5])
        assert set(changed)==set(QUESTS)
        for n in old.namelist():
            if n.startswith(("overrides/datapacks/CobbleHorizons-Progression/","overrides/datapacks/CobbleHorizons-QuestZ/data/cobblehorizons/function/","overrides/resourcepacks/","overrides/config/cobbledollars/")):
                assert new.read(n)==old.read(n),n
        foot=json.loads(new.read(COMPAT+DATA))
        assert foot==json.loads(new.read("overrides/config/mambience/clientside_datapacks/CobbleHorizons-Footsteps/"+DATA))
        assert foot["replace"] is False and foot["armor"]=={} and len(foot["blocks"])==8294
        assert "null" not in foot["blocks"].values()
        assert len([v for v in foot["blocks"].values() if v==""])==10
        files=[n for n in new.namelist() if n.startswith(COMPAT) and "/spawn_pool_world/" in n]
        assert files
        for n in files:
            for s in json.loads(new.read(n))["spawns"]:assert not MISSING.intersection(s.get("presets",[]))
        assert json.loads(new.read(COMPAT+WORLDGEN))["biomes"]=="#cobblehorizons:stability/disabled_traditional_village"
        assert json.loads(new.read(COMPAT+"data/cobblehorizons/tags/worldgen/biome/stability/disabled_traditional_village.json"))["values"]==[]
        assert "overrides/config/entity_texture_features.json" not in new.namelist()
        assert "overrides/config/cobblemon_outbreaks.json" not in new.namelist()
        assert not any(n.startswith(("overrides/saves/","overrides/world/")) for n in new.namelist())
        report={"campaign_ids_preserved":len(ids),"semantic_quest_changes":len(changed),"retained_manifest_records":len(b["files"]),"mods":sum(f["path"].startswith("mods/") for f in b["files"]),"footstep_block_entries":len(foot["blocks"]),"patched_spawn_files":len(files),"sha256":hashlib.sha256(pathlib.Path(sys.argv[2]).read_bytes()).hexdigest(),"errors":[],"limits":"No world migration, GPU rendering or live spawn simulation in this audit"}
        pathlib.Path(sys.argv[3]).write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
