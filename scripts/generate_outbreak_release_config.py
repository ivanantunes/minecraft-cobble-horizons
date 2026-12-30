#!/usr/bin/env python3
"""Generate the real pinned Outbreaks config using its codec and remapped vanilla runtime.
No Minecraft world is started; no EULA acceptance or game JAR redistribution.
"""
import hashlib, io, json, subprocess, tempfile, zipfile
from pathlib import Path
from check_fabric_dependencies import get
from tune_outbreak_profile import tune

def verify(data, digest, algorithm="sha1"):
    if hashlib.new(algorithm,data).hexdigest()!=digest: raise ValueError("Download hash mismatch")
    return data

def main():
    with tempfile.TemporaryDirectory() as temp:
        td=Path(temp)
        v=json.loads(get("https://api.modrinth.com/v2/version/Rlt9c9kz"))
        f=next(x for x in v["files"] if x["primary"])
        addon=td/"outbreaks.jar"; addon.write_bytes(verify(get(f["url"]),f["hashes"]["sha512"],"sha512"))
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
        cp=":".join([str(addon),str(remapped),*libs])
        java=td/"CheckOutbreaks.java"
        java.write_text('''import cobblemon.outbreaks.config.OutbreakConfig;
import com.mojang.serialization.JsonOps;
import com.google.gson.JsonParser;
import java.nio.file.*;
public class CheckOutbreaks {
 public static void main(String[] args) throws Exception {
  net.minecraft.class_155.method_36208();
  net.minecraft.class_2966.method_12851();
  var cfg=args.length==0 ? OutbreakConfig.defaultInstance() :
      OutbreakConfig.CODEC.parse(JsonOps.INSTANCE,JsonParser.parseString(Files.readString(Path.of(args[0])))).result().orElseThrow();
  System.out.println("CONFIG_JSON "+OutbreakConfig.CODEC.encodeStart(JsonOps.INSTANCE,cfg).result().orElseThrow());
 }
}''')
        def codec(*args):
            p=subprocess.run(["java","-cp",cp,str(java),*args],capture_output=True,text=True,timeout=60)
            if p.returncode: raise RuntimeError(p.stdout+"\n"+p.stderr)
            return json.loads(next(l.split("CONFIG_JSON ",1)[1] for l in p.stdout.splitlines() if "CONFIG_JSON " in l))
        original=codec()
        profile=tune(json.loads(json.dumps(original)))
        path=td/"profile.json";path.write_text(json.dumps(profile))
        decoded=codec(str(path))
        if decoded!=profile:raise ValueError("Codec roundtrip changed profile")
        dest=Path("dist");dest.mkdir(exist_ok=True)
        (dest/"cobblemon_outbreaks.json").write_text(json.dumps(decoded,indent=2)+"\n")
        print("VERIFIED PROFILE "+json.dumps(decoded))
if __name__=="__main__":main()
