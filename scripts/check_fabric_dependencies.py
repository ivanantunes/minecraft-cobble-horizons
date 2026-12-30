#!/usr/bin/env python3
"""Verify exact hashes and top-level declared Fabric predicates (including nested providers).
Uses Fabric Loader's own VersionPredicate API, not a hand-written semver comparator.
Static check only; not mixin, registry, or runtime validation.
"""
import argparse, collections, concurrent.futures, hashlib, io, json, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path

def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"CobbleHorizons/1.3 QA (+https://github.com/ivanantunes/minecraft-cobble-horizons)"})
    with urllib.request.urlopen(req,timeout=120) as r: return r.read()
def read_metadata(data, filename, depth=0):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        meta=json.loads(z.read("fabric.mod.json"),strict=False)
        out=[(filename,depth,meta)]
        for entry in meta.get("jars",[]):
            name=entry["file"]
            out.extend(read_metadata(z.read(name),filename+"!"+name,depth+1))
        return out
def inspect(entry):
    data=get(entry["downloads"][0])
    if len(data)!=entry["fileSize"] or hashlib.sha512(data).hexdigest()!=entry["hashes"]["sha512"] or hashlib.sha1(data).hexdigest()!=entry["hashes"]["sha1"]:
        raise ValueError("Hash/size mismatch: "+entry["path"])
    return read_metadata(data,entry["path"])
JAVA = r'''
import java.nio.file.*;
import net.fabricmc.loader.api.Version;
import net.fabricmc.loader.api.metadata.version.VersionPredicate;
public class CheckPredicates {
  public static void main(String[] args) throws Exception {
    for (String row : Files.readAllLines(Path.of(args[0]))) {
      String[] x=row.split("\\t",-1);
      try {
        boolean valid=VersionPredicate.parse(x[1]).test(Version.parse(x[2]));
        System.out.println(x[0]+"\t"+(valid?"true":"false"));
      } catch(Exception e){ System.out.println(x[0]+"\tERROR:"+e.getMessage()); }
    }
  }
}
'''
# Java string escapes above must represent tabs, not a literal backslash and t.
def main():
    p=argparse.ArgumentParser()
    p.add_argument("pack",type=Path);p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    with zipfile.ZipFile(a.pack) as z: m=json.loads(z.read("modrinth.index.json"))
    files=[f for f in m["files"] if f["path"].startswith("mods/")]
    loader=m["dependencies"]["fabric-loader"]
    available=json.loads(get("https://meta.fabricmc.net/v2/versions/loader/"+m["dependencies"]["minecraft"]))
    if not any(v["loader"]["version"]==loader and v["loader"]["stable"] for v in available):
        raise ValueError("Requested stable Fabric Loader not in official metadata")
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(inspect,files))
    metas=[r for group in results for r in group]
    providers=collections.defaultdict(set)
    for name,version in (("minecraft",m["dependencies"]["minecraft"]),("fabricloader",loader),("java","21")):
        providers[name].add(version)
    roots=[]
    for filename,depth,meta in metas:
        version=meta["version"]
        if not isinstance(version,str): raise ValueError("Unexpected version in "+filename)
        providers[meta["id"]].add(version)
        for alias in meta.get("provides",[]):
            providers[alias].add(version)
        if depth==0: roots.append((filename,meta))
    checks=[]; groups=[]; errors=[]
    for filename,meta in roots:
        for kind in ("depends","breaks"):
            for dep,constraints in meta.get(kind,{}).items():
                if isinstance(constraints,str): constraints=[constraints]
                candidates=sorted(providers.get(dep,[]))
                if not candidates:
                    if kind=="depends": errors.append(f"{filename}: missing {dep} {constraints}")
                    continue
                indices=[]
                for v in candidates:
                    for constraint in constraints:
                        idx=len(checks)
                        checks.append(f"{idx}\t{constraint}\t{v}")
                        indices.append(idx)
                groups.append((filename,kind,dep,constraints,candidates,indices))
    with tempfile.TemporaryDirectory() as temp:
        td=Path(temp)
        jar=td/"loader.jar"
        jar.write_bytes(get(f"https://maven.fabricmc.net/net/fabricmc/fabric-loader/{loader}/fabric-loader-{loader}.jar"))
        (td/"CheckPredicates.java").write_text(JAVA)
        (td/"checks.tsv").write_text("\n".join(checks)+"\n")
        result=subprocess.run(["java","-cp",str(jar),str(td/"CheckPredicates.java"),str(td/"checks.tsv")],capture_output=True,text=True,check=True)
    answers={}
    for line in result.stdout.splitlines():
        i,ans=line.split("\t",1); answers[int(i)]=ans
    if len(answers)!=len(checks): raise ValueError("Incomplete Fabric predicate results")
    for filename,kind,dep,constraints,candidates,indices in groups:
        vals=[answers[i] for i in indices]
        if any(v.startswith("ERROR") for v in vals):
            errors.append(f"{filename}: cannot parse {dep} {constraints}: {vals}")
        elif kind=="depends" and "true" not in vals:
            errors.append(f"{filename}: requires {dep} {constraints}, found {candidates}")
        elif kind=="breaks" and "true" in vals:
            errors.append(f"{filename}: breaks {dep} {constraints}, found {candidates}")
    # Validate server provider availability independently from client-only files.
    server_paths={f["path"] for f in files if f.get("env",{}).get("server")!="unsupported"}
    # Optional providers may be absent on a dedicated install; required top-level
    # dependencies should not depend solely on excluded/optional providers.
    required_paths={f["path"] for f in files if f.get("env",{}).get("server")=="required"}
    server_providers={"minecraft","fabricloader","java"}
    for filename,depth,meta in metas:
        parent=filename.split("!",1)[0]
        if parent in required_paths and meta.get("environment","*")!="client":
            server_providers.add(meta["id"])
            server_providers.update(meta.get("provides",[]))
    server_missing=[]
    for filename,meta in roots:
        if filename in required_paths and meta.get("environment","*")!="client":
            for dep in meta.get("depends",{}):
                if dep not in server_providers:
                    server_missing.append(f"{filename}: server required provider missing {dep}")
    errors.extend(server_missing)
    report={"server_required_files":len(required_paths),"server_eligible_files":len(server_paths),"server_required_provider_errors":server_missing,"verified_jars":len(files),"nested_metadata_records":len(metas)-len(files),"predicates":len(checks),"loader":loader,"errors":errors,"limitations":"top-level required and breaks predicates against available providers; nested selection, environments, mixins and runtime are not simulated"}
    a.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    raise SystemExit(bool(errors))
if __name__=="__main__": main()
