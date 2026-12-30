#!/usr/bin/env python3
"""Audit RC identity, legacy IDs, economy and native quest references.
The JAR asset inventory is evidence, not a runtime registry or battle simulation.
"""
import argparse, collections, hashlib, io, json, re, tomllib, zipfile
from pathlib import Path
from check_fabric_dependencies import get
Q="overrides/datapacks/CobbleHorizons-QuestZ/data/cobblehorizons/"
P="overrides/datapacks/CobbleHorizons-Progression/"
CACHE={"overrides/config/fancymenu/user_variables.db","overrides/config/jade/usernamecache.json","overrides/config/sodium-fingerprint.json","overrides/config/etf_warnings.json","overrides/config/xaeropatreon.txt"}
def quests(z):
    return {"cobblehorizons:"+n[len(Q+"advancement/"):-5]:json.loads(z.read(n)) for n in z.namelist() if n.startswith(Q+"advancement/questz/") and n.endswith(".json")}
def audit(pack,baseline):
    errors=[];warnings=[]
    with zipfile.ZipFile(pack) as z,zipfile.ZipFile(baseline) as old:
        q=quests(z);prior=quests(old)
        if not set(prior)<=set(q):errors.append("Legacy advancement IDs lost")
        if len(q)!=151:errors.append("Wrong campaign size")
        for n in old.namelist():
            if n.startswith(P) and not n.endswith("/") and n.endswith((".json",".mcfunction")) and (n not in z.namelist() or old.read(n)!=z.read(n)):
                errors.append("Legacy progression changed: "+n)
        cfg=tomllib.loads(z.read("overrides/config/rctmod-server.toml").decode())
        for k,v in {"initialLevelCap":15,"relativeLevelCap":0,"initialSeries":"cobblehorizons","allowOverLeveling":False}.items():
            if cfg["Players"].get(k)!=v:errors.append(f"RCT {k} changed")
        shop=json.loads(z.read("overrides/config/cobbledollars/default_shop.json"))
        offers={o["item"]:int(o["price"]) for g in shop for o in g["offers"]}
        if len(offers)!=78 or sum(len(g["offers"]) for g in shop)!=78 or any(x<=0 for x in offers.values()):errors.append("Invalid shop")
        econ=json.loads(z.read("overrides/config/cobbledollars/common.json"))
        if not econ.get("earnCobbleDollarsFromNPC") or econ.get("earnCobbleDollarsFromWildPokemon") or econ.get("cobbleDollarsIncomeMultiplier")!=1.0:errors.append("Unexpected income policy")
        m=json.loads(z.read("modrinth.index.json"))
        paths={f["path"]:f for f in m["files"]}
        if m["versionId"]!="1.3.0" or len(paths)!=75:errors.append("Incorrect RC manifest")
        if CACHE.intersection(z.namelist()):errors.append("Runtime cache bundled")
        if any(p.startswith("shaderpacks/") and f["env"]["server"]!="unsupported" for p,f in paths.items()):errors.append("Shader distribution mismatch")
        ext=set();itemrefs=set(offers);graph={};rewards=collections.Counter()
        for id,d in q.items():
            refs=set()
            for c in d["criteria"].values():
                cond=c.get("conditions",{})
                refs.update(cond.get("player",{}).get("type_specific",{}).get("advancements",{}))
                for item in cond.get("items",[]):
                    v=item.get("items",[])
                    itemrefs.update([v] if isinstance(v,str) else v)
            if d.get("parent"):refs.add(d["parent"])
            graph[id]={r for r in refs if r.startswith("cobblehorizons:")}
            ext.update(r for r in refs if not r.startswith("cobblehorizons:"))
            itemrefs.add(d["display"]["icon"]["id"])
            fn=d.get("rewards",{}).get("function")
            if fn:
                text=z.read(Q+"function/"+fn.split(":",1)[1]+".mcfunction").decode()
                grants=re.findall(r"(?m)^cobbledollars give @s (\d+)\s*$",text)
                if len(grants)>1:errors.append("Multiple currency payouts: "+id)
                rewards[id.split("/")[-1].split("_")[0]]+=sum(map(int,grants))
                itemrefs.update(re.findall(r"(?m)^give @s ([a-z0-9_.:/-]+)",text))
        visited=set();active=set()
        def visit(id):
            if id in active:errors.append("Prerequisite cycle: "+id);return
            if id in visited:return
            if id not in graph:errors.append("Missing prerequisite: "+id);return
            active.add(id)
            for x in graph[id]:visit(x)
            active.remove(id);visited.add(id)
        for id in graph:visit(id)
        external_found=set();asset_evidence=set();unresolved=[]
        for prefix in ("mods/Cobblemon-fabric-","mods/mega_showdown-fabric-","mods/legendarymonuments-fabric-"):
            f=next(v for k,v in paths.items() if k.startswith(prefix))
            data=get(f["downloads"][0])
            if hashlib.sha512(data).hexdigest()!=f["hashes"]["sha512"]:raise ValueError("JAR hash mismatch")
            with zipfile.ZipFile(io.BytesIO(data)) as jar:
                for n in jar.namelist():
                    if re.match(r"data/[^/]+/advancement/.*\.json$",n):
                        parts=n.split("/");external_found.add(parts[1]+":"+"/".join(parts[3:])[:-5])
                    if re.match(r"assets/[^/]+/models/item/.*\.json$",n):
                        parts=n.split("/");asset_evidence.add(parts[1]+":"+"/".join(parts[4:])[:-5])
                    if re.match(r"assets/[^/]+/lang/en_us\.json$",n):
                        for k in json.loads(jar.read(n)):
                            if k.startswith(("item.","block.")):
                                parts=k.split(".",2)
                                if len(parts)==3:asset_evidence.add(parts[1]+":"+parts[2])
        if ext-external_found:errors.append("Missing native advancements: "+str(sorted(ext-external_found)))
        for item in sorted(itemrefs):
            if item.split(":")[0] in {"cobblemon","mega_showdown","legendarymonuments"} and item not in asset_evidence:unresolved.append(item)
        if unresolved:warnings.append("No matching asset/translation evidence; registry check required: "+str(unresolved))
        result={"advancements":len(q),"legacy_advancement_ids_preserved":len(prior),"shop_offers":len(offers),"quest_currency_total":sum(rewards.values()),"currency_by_branch":dict(rewards),"external_advancements_checked":sorted(ext),"item_references":len(itemrefs),"item_asset_evidence_missing":unresolved,"errors":errors,"warnings":warnings,"limits":"No battle or cumulative-event simulation; asset evidence is not runtime registry validation. Dedicated server and comprehensive save migration remain unverified."}
        return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("pack",type=Path);p.add_argument("--baseline",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    report=audit(a.pack,a.baseline)
    a.report.write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));raise SystemExit(bool(report["errors"]))
