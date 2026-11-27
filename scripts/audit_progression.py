#!/usr/bin/env python3
"""Audit the actual packed campaign; structural checks, not Minecraft simulation."""
import argparse
import collections
import json
import re
import zipfile
from pathlib import Path

TRIGGERS = {
    "minecraft:tick": set(), "minecraft:impossible": set(),
    "minecraft:inventory_changed": {"items", "slots"},
    "cobblemon:pick_starter": {"species", "properties"},
    "cobblemon:catch_pokemon": {"count", "type", "species"},
    "cobblemon:catch_shiny_pokemon": {"count"},
    "cobblemon:battles_won": {"count", "battle_types"},
    "cobblemon:pokemon_defeated": {"count"},
    "cobblemon:pokemon_evolved": {"count", "species", "evolution"},
    "cobblemon:level_up": {"level", "has_evolved"},
    "cobblemon:reel_in_pokemon": {"species", "baitId"},
    "rctmod:defeat_count": {"count", "trainer_ids", "trainer_id", "trainer_type"},
}
Q = "overrides/datapacks/CobbleHorizons-QuestZ/data/cobblehorizons/"

def items_for(criterion):
    for item in criterion.get("conditions", {}).get("items", []):
        values = item.get("items", [])
        if isinstance(values, str):
            values = [values]
        for value in values:
            yield value

def audit(file):
    errors, notes = [], []
    with zipfile.ZipFile(file) as z:
        quests = {n[len(Q+"advancement/"): -5]: json.loads(z.read(n))
                  for n in z.namelist() if n.startswith(Q+"advancement/questz/") and n.endswith(".json")}
        triggers = collections.Counter()
        for name, doc in quests.items():
            for key, c in doc["criteria"].items():
                trigger = c["trigger"]
                triggers[trigger] += 1
                cond = c.get("conditions", {})
                if trigger not in TRIGGERS:
                    errors.append(f"{name}/{key}: unknown trigger {trigger}")
                elif set(cond) - TRIGGERS[trigger] - {"player"}:
                    errors.append(f"{name}/{key}: unknown condition keys {set(cond) - TRIGGERS[trigger] - {'player'}}")
                if trigger == "rctmod:defeat_count":
                    # Defeats are cumulative historical milestones. Require
                    # separate mandatory defeat and parent criteria, never OR.
                    groups = doc["requirements"]
                    if [key] not in groups or ["prerequisite"] not in groups:
                        errors.append(f"{name}: RCT defeat and prerequisite must both be mandatory")
                    ids = cond.get("trainer_ids", [])
                    for tid in ids:
                        matches = [n for n in z.namelist() if n.startswith("overrides/datapacks/CobbleHorizons-Progression/") and n.endswith("/"+tid+".json")]
                        if not matches:
                            errors.append(f"{name}: trainer override missing {tid}")
            reward = doc.get("rewards", {}).get("function")
            if not reward:
                continue
            path = Q+"function/"+reward.split(":",1)[1]+".mcfunction"
            if path not in z.namelist():
                errors.append(f"{name}: reward missing {path}")
                continue
            grants = set(re.findall(r"(?m)^give @s ([a-z0-9_.:/-]+)(?: |$)", z.read(path).decode()))
            for child, target in quests.items():
                if target.get("parent") != "cobblehorizons:"+name:
                    continue
                required = {i for c in target["criteria"].values() if c["trigger"] == "minecraft:inventory_changed" for i in items_for(c)}
                if grants & required:
                    errors.append(f"{name} -> {child}: reward overlaps child inventory: {sorted(grants & required)}")
        if len(quests) != 122:
            errors.append(f"Expected current campaign of 122 definitions, got {len(quests)}")
        manifest = json.loads(z.read("modrinth.index.json"))
        if manifest["dependencies"] != {"minecraft":"1.21.1","fabric-loader":"0.19.5"}:
            errors.append("Unexpected base dependencies")
        paths = [f["path"] for f in manifest["files"]]
        if "mods/questz-1.0.1.jar" not in paths or any("nestsdens" in p.lower() for p in paths):
            errors.append("QuestZ or Nests & Dens compatibility regression")
        if "overrides/config/questz.json" not in z.namelist():
            errors.append("Missing legacy QuestZ config")
        for f in manifest["files"]:
            if not re.fullmatch(r"[0-9a-f]{128}", f.get("hashes", {}).get("sha512", "")) or not re.fullmatch(r"[0-9a-f]{40}", f.get("hashes", {}).get("sha1", "")):
                errors.append(f"Invalid manifest hashes: {f['path']}")
            if not isinstance(f.get("fileSize"), int) or f["fileSize"] <= 0:
                errors.append(f"Invalid file size: {f['path']}")
        notes.extend(["RCT defeat milestones are cumulative; existing saved criteria are not reset.",
                      "Inventory overlap check is limited to direct child quests and literal give commands.",
                      "Trigger keys checked against documentation; exact registry, reward execution and event timing require Minecraft tests."])
    return {"quests":len(quests),"triggers":dict(triggers),"errors":errors,"notes":notes}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("pack",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    result=audit(a.pack)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    raise SystemExit(bool(result["errors"]))
