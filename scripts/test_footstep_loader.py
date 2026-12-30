#!/usr/bin/env python3
"""Use the exact MAmbience Java loader, not a mock, to verify both data maps."""
import json,pathlib,sys,tempfile,zipfile,subprocess
from build_stability_hotfix import verified_jar,get,COMPAT
from finalize_stability import DATA
JAVA=r'''
import java.nio.file.*;
import com.google.gson.JsonParser;
import com.google.gson.JsonObject;
import me.andre111.mambience.data.loader.FootstepLoader;
public class VerifyFootsteps {
  public static void main(String[] args) throws Exception {
    JsonObject base=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject();
    JsonObject extra=JsonParser.parseString(Files.readString(Path.of(args[1]))).getAsJsonObject();
    FootstepLoader.reset();
    FootstepLoader.loadFootsteps(base);
    int blocks=FootstepLoader.BLOCK_MAP.size(), armor=FootstepLoader.ARMOR_MAP.size();
    FootstepLoader.loadFootsteps(extra);
    if(FootstepLoader.BLOCK_MAP.size()!=blocks+extra.getAsJsonObject("blocks").size()) throw new IllegalStateException("Block mapping count");
    if(FootstepLoader.ARMOR_MAP.size()!=armor) throw new IllegalStateException("Armor changed");
    for(String id:extra.getAsJsonObject("blocks").keySet()) if(!FootstepLoader.BLOCK_MAP.containsKey(id)) throw new IllegalStateException(id);
    System.out.println("LOADER_OK "+blocks+" "+FootstepLoader.BLOCK_MAP.size()+" "+armor);
  }
}
'''
def main():
    with zipfile.ZipFile(sys.argv[1]) as z:
        m=json.loads(z.read("modrinth.index.json"));doc=z.read(COMPAT+DATA)
    f=next(f for f in m["files"] if f["path"].startswith("mods/Mambience-"))
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)
        with verified_jar(f) as z:
            (p/"base.json").write_bytes(z.read(DATA))
            with zipfile.ZipFile(p/"ma.jar","w") as j:
                for n in z.namelist():j.writestr(n,z.read(n))
        (p/"extra.json").write_bytes(doc);(p/"VerifyFootsteps.java").write_text(JAVA)
        (p/"gson.jar").write_bytes(get("https://libraries.minecraft.net/com/google/code/gson/gson/2.10.1/gson-2.10.1.jar"))
        proc=subprocess.run(["java","-cp",str(p/"ma.jar")+":"+str(p/"gson.jar"),str(p/"VerifyFootsteps.java"),str(p/"base.json"),str(p/"extra.json")],capture_output=True,text=True,timeout=60)
        print(proc.stdout);print(proc.stderr)
        if proc.returncode:raise SystemExit(proc.returncode)
        line=next(l for l in proc.stdout.splitlines() if l.startswith("LOADER_OK "))
        a,b,c=map(int,line.split()[1:])
        result={"actual_MAmbience_loader":"passed","original_blocks":a,"combined_blocks":b,"original_armor_preserved":c,"limits":"Validates map loading/keys and material names against JAR resources, not actual sound playback."}
        pathlib.Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
