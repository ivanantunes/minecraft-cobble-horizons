#!/usr/bin/env python3
"""Validate the strict player predicates with the real Minecraft 1.21.1 codec. No world is started."""
import hashlib, io, json, subprocess, tempfile, zipfile
from pathlib import Path
from check_fabric_dependencies import get
from build_stability_hotfix import Q, QUESTS
import sys

def verify(data, digest, algorithm="sha1"):
    if hashlib.new(algorithm,data).hexdigest()!=digest: raise ValueError("Download hash mismatch")
    return data

def main():
    with tempfile.TemporaryDirectory() as temp:
        td=Path(temp)
        index=json.loads(get("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))
        entry=next(x for x in index["versions"] if x["id"]=="1.21.1")
        game=json.loads(verify(get(entry["url"]),entry["sha1"]))
        server=game["downloads"]["server"]
        bundle=verify(get(server["url"]),server["sha1"])
        with zipfile.ZipFile(io.BytesIO(bundle)) as z:
            vline=z.read("META-INF/versions.list").decode().strip().split("\t")
            mc=td/"official.jar";mc.write_bytes(verify(z.read("META-INF/versions/"+vline[2]),vline[0],"sha256"))
            libs=[]
            for line in z.read("META-INF/libraries.list").decode().splitlines():
                h,_,name=line.split("\t")
                dest=td/Path(name).name
                dest.write_bytes(verify(z.read("META-INF/libraries/"+name),h,"sha256"));libs.append(str(dest))
        mappings=get("https://maven.fabricmc.net/net/fabricmc/intermediary/1.21.1/intermediary-1.21.1-v2.jar")
        with zipfile.ZipFile(io.BytesIO(mappings)) as z: (td/"mappings.tiny").write_bytes(z.read("mappings/mappings.tiny"))
        remap=td/"remapper.jar"
        remap.write_bytes(get("https://maven.fabricmc.net/net/fabricmc/tiny-remapper/0.10.4/tiny-remapper-0.10.4-fat.jar"))
        remapped=td/"intermediary.jar"
        subprocess.run(["java","-Xmx2G","-jar",str(remap),str(mc),str(remapped),str(td/"mappings.tiny"),"official","intermediary",*libs],check=True,timeout=180)
        cp=":".join([str(remapped),*libs])
        java=td/"CheckPredicates.java"
        java.write_text('''import com.mojang.serialization.JsonOps;
import com.google.gson.JsonParser;
import java.nio.file.*;
public class CheckPredicates {
 public static void main(String[] args) throws Exception {
  net.minecraft.class_155.method_36208();
  net.minecraft.class_2966.method_12851();
  var codec=net.minecraft.class_5258.field_47234;
  var cases=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonArray();
  for(var entry:cases) {
    var c=entry.getAsJsonObject();
    var before=codec.parse(JsonOps.INSTANCE,c.get("before"));
    if(before.result().isPresent()) throw new IllegalStateException("Old shape unexpectedly accepted: "+c.get("id"));
    var after=codec.parse(JsonOps.INSTANCE,c.get("after"));
    if(after.result().isEmpty()) throw new IllegalStateException(c.get("id")+": "+after.error());
    var encoded=codec.encodeStart(JsonOps.INSTANCE,after.result().orElseThrow()).result().orElseThrow();
    if(codec.parse(JsonOps.INSTANCE,encoded).result().isEmpty()) throw new IllegalStateException("Roundtrip failed: "+c.get("id"));
    System.out.println("PASSED "+c.get("id"));
  }
 }
}''')
        cases=[]
        with zipfile.ZipFile(sys.argv[1]) as z:
            for name in QUESTS:
                doc=json.loads(z.read("overrides/"+Q+name+".json"))
                for c in doc["criteria"].values():
                    if c["trigger"] in {"cobblemon:battles_won","cobblemon:pokemon_evolved"}:
                        a=c["conditions"]["player"]
                        cases.append({"id":name,"before":a[0]["predicate"],"after":a})
        assert len(cases)==8
        path=td/"cases.json";path.write_text(json.dumps(cases))
        result=subprocess.run(["java","-cp",cp,str(java),str(path)],capture_output=True,text=True,timeout=90)
        print(result.stdout);print(result.stderr)
        if result.returncode:raise SystemExit(result.returncode)
        assert result.stdout.count("PASSED ")==8
        Path(sys.argv[2]).write_text(json.dumps({"tested":len(cases),"old_shapes_rejected":8,"fixed_shapes_decoded":8,"codec":"Minecraft 1.21.1 LootContextPredicate","limits":"Vanilla strict player predicate codec only; not Cobblemon trigger execution or full advancement registry"},indent=2)+"\n")
if __name__=="__main__":main()
