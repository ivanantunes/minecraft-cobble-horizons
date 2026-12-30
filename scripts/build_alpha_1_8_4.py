#!/usr/bin/env python3
"""Build a test-only CobbleHorizons 1.3 alpha for Cobblemon 1.8.4.

Rebuilds from the SHA-pinned published 1.2.0 MRPack, the 69 exact Modrinth
mod version IDs in the user-provided upgrade inventory, and the first-party
datapack/shop sources in this same branch. No JARs or saves are bundled.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.parse
import urllib.request
import urllib.error
import concurrent.futures
import time
import zipfile
from pathlib import Path, PurePosixPath

from build_alpha_mrpack import first_party_overlays
import subprocess
import re
from restore_v1_2_sources import V12_SHA256

API = "https://api.modrinth.com/v2"
INVENTORY = "docs/migration-1.8.4-upload-inventory.json"
NESTS_VERSION = "e4li5aWm"
QUESTZ_NEW_VERSION = "v0nd0uqn"
QUESTZ_PROJECT = "q1Xo6imm"
ALPHA_VERSION = "1.3.0-rc.1"
FROZEN_FILES_SHA256 = "687a2452a230113ec8f7a2c2e9a35327e1871b2d91e81fa753fd33f1e2451873"
FABRIC_LOADER = "0.20.1"
OUTBREAKS_PROJECT = "nxE2RfXE"
DROP_CONFIGS = {
    "overrides/config/cobblemonnestsdens.json",
    "overrides/config/cobblemonnestsdens-client.json",
    "overrides/config/fancymenu/user_variables.db",
    "overrides/config/jade/usernamecache.json",
    "overrides/config/sodium-fingerprint.json",
    "overrides/config/etf_warnings.json",
    "overrides/config/xaeropatreon.txt",
}
HEADERS = {"User-Agent": "CobbleHorizons/1.3.0-alpha.2 (+https://github.com/ivanantunes/minecraft-cobble-horizons)"}


def project_from_url(item: dict) -> str | None:
    for url in item.get("downloads", []):
        split = urllib.parse.urlsplit(url)
        parts = split.path.strip("/").split("/")
        if split.hostname == "cdn.modrinth.com" and len(parts) >= 4 and parts[0] == "data":
            return parts[1]
    return None


def fetch_versions(ids: list[str]) -> dict[str, dict]:
    # Fetch individual immutable version IDs: batch endpoint can return HTTP 500.
    def resolve(vid):
        for attempt in range(3):
            try:
                req = urllib.request.Request(f"{API}/version/{vid}", headers=HEADERS)
                with urllib.request.urlopen(req, timeout=45) as response:
                    return json.load(response)
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        versions = {v["id"]: v for v in pool.map(resolve, ids)}
    if set(ids) != set(versions):
        raise ValueError(f"Missing published Modrinth versions: {set(ids)-set(versions)}")
    return versions


def mod_entries(versions: dict[str, dict], ids: list[str], baseline: dict) -> list[dict]:
    existing = {}
    for item in baseline["files"]:
        if not item["path"].startswith("mods/"):
            continue
        pid = project_from_url(item)
        if pid:
            existing[pid] = item
    output = []
    missing = []
    for vid in ids:
        if vid == NESTS_VERSION:
            continue
        if vid == QUESTZ_NEW_VERSION:
            legacy = existing.get(QUESTZ_PROJECT)
            if not legacy or legacy.get("path") != "mods/questz-1.0.1.jar":
                raise ValueError("Verified baseline QuestZ 1.0.1 missing")
            output.append(legacy)
            continue
        version = versions[vid]
        if "1.21.1" not in version.get("game_versions", []) or "fabric" not in version.get("loaders", []):
            raise ValueError(f"Not a Fabric 1.21.1 release: {vid}")
        pid = version["project_id"]
        files = version.get("files", [])
        file = next((f for f in files if f.get("primary")), files[0] if files else None)
        if not file or not file.get("filename", "").endswith(".jar"):
            raise ValueError(f"Missing official JAR for {vid}")
        filename = file["filename"]
        if "/" in filename or "\\" in filename:
            raise ValueError(f"Unsafe addon filename: {filename}")
        url = file.get("url", "")
        if not url.startswith(f"https://cdn.modrinth.com/data/{pid}/versions/{vid}/"):
            raise ValueError(f"Unexpected CDN URL for {vid}: {url}")
        hashes = file.get("hashes", {})
        if len(hashes.get("sha512", "")) != 128 or len(hashes.get("sha1", "")) != 40:
            raise ValueError(f"Missing hashes for {vid}")
        env = existing.get(pid, {}).get("env")
        if env is None and pid == OUTBREAKS_PROJECT:
            env = {"client": "required", "server": "required"}
        if env is None:
            missing.append({"project_id": pid, "version_id": vid, "filename": filename})
            continue
        output.append({"path": "mods/" + filename, "hashes": hashes,
                       "env": env, "downloads": [url], "fileSize": file["size"]})
    if missing:
        raise ValueError(f"No baseline env for updated projects (review manually): {missing}")
    if len(output) != 68 or len({x["path"] for x in output}) != 68:
        raise ValueError(f"Expected 68 distinct compatible mods, found {len(output)}")
    if not any(x["path"].startswith("mods/Cobblemon-fabric-1.8.4+") for x in output):
        raise ValueError("Cobblemon 1.8.4 is missing")
    if not any("fabric-language-kotlin-1.14.4" in x["path"] for x in output):
        raise ValueError("Fabric Language Kotlin 1.14.4 missing")
    if any("cobblemonnestsdens" in x["path"].lower() for x in output):
        raise ValueError("Incompatible Nests & Dens is still present")
    return output


def build(baseline: Path, repo: Path, target: Path) -> dict:
    if target.resolve() == baseline.resolve():
        raise ValueError("Never overwrite the baseline")
    if hashlib.sha256(baseline.read_bytes()).hexdigest() != V12_SHA256:
        raise ValueError("Incorrect v1.2.0 baseline SHA-256")
    inventory = json.loads((repo / INVENTORY).read_text())
    version_ids = inventory["modrinth_mod_version_ids"].split()
    if len(version_ids) != 69 or len(set(version_ids)) != 69 or NESTS_VERSION not in version_ids:
        raise ValueError("Unexpected source version inventory")
    pins = json.loads((repo / "docs/alpha5-mod-pins.json").read_text())
    replacements = {r["old"]: r["id"] for r in pins["replacements"]}
    if not set(replacements) <= set(version_ids):
        raise ValueError("Pinned update does not match historical inventory")
    version_ids = [replacements.get(v, v) for v in version_ids]
    versions = fetch_versions(version_ids)
    firstparty = first_party_overlays(repo)
    # Include versioned configuration, not runtime/cache files. The verified
    # baseline supplies untracked resources and other unchanged overrides.
    excluded = {"config/fancymenu/user_variables.db", "config/jade/usernamecache.json",
                "config/sodium-fingerprint.json", "config/etf_warnings.json",
                "config/xaeropatreon.txt"}
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "config"], cwd=repo).decode().split("\0")
    # Git returns NUL-separated paths, not literal backslash-zero.
    for relative in tracked:
        if not relative or relative in excluded or f"overrides/{relative}" in DROP_CONFIGS:
            continue
        path = repo / relative
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing or unsafe tracked config: {relative}")
        firstparty[f"overrides/{relative}"] = path.read_bytes()
    with zipfile.ZipFile(baseline) as src:
        if src.testzip() or len(src.namelist()) != len(set(src.namelist())):
            raise ValueError("Corrupt or duplicate baseline entries")
        manifest = json.loads(src.read("modrinth.index.json"))
        if manifest["dependencies"] != {"minecraft": "1.21.1", "fabric-loader": "0.19.3"}:
            raise ValueError("Unexpected baseline version")
        non_mods = [f for f in manifest["files"] if not f["path"].startswith("mods/")]
        # Preserve the user's ALREADY-TESTED updated shader versions rather
        # than silently restoring v1.2-era shader packs.
        shader_data = json.loads((repo / "docs/alpha2-shaderpack-pins.json").read_text())
        shader_pins = shader_data["shaderpacks"]
        if len(shader_pins) != 3 or len({p["path"] for p in shader_pins}) != 3:
            raise ValueError("Expected exactly three pinned alpha.2 shaderpacks")
        for pin in shader_pins:
            if not pin["path"].startswith("shaderpacks/"):
                raise ValueError("Invalid pinned shader path")
            if not pin["downloads"][0].startswith("https://cdn.modrinth.com/data/"):
                raise ValueError("Invalid pinned shader download URL")
            if len(pin["hashes"]["sha512"]) != 128:
                raise ValueError("Missing SHA-512 in shader pins")
        non_mods = [f for f in non_mods if not f["path"].startswith("shaderpacks/")]
        non_mods.extend(shader_pins)
        manifest["files"] = non_mods + mod_entries(versions, version_ids, manifest)
        if len(manifest["files"]) != 75:
            raise ValueError("Expected 75 Modrinth entries (68 mods + 7 resources)")
        # Freeze every distribution path, URL, hash and file size to the Alpha 5
        # that passed the player's smoke test. Environment metadata may be corrected.
        frozen = sorted(({k:v for k,v in f.items() if k != "env"} for f in manifest["files"]), key=lambda f:f["path"])
        if hashlib.sha256(json.dumps(frozen,sort_keys=True,separators=(",",":")).encode()).hexdigest() != FROZEN_FILES_SHA256:
            raise ValueError("Dependency freeze changed; review against tested Alpha 5")
        for f in manifest["files"]:
            path = f["path"]
            if path.startswith("shaderpacks/"):
                f["env"] = {"client":"required","server":"unsupported"}
            elif path.startswith("resourcepacks/"):
                # Global Packs also references these files; retain on server until verified.
                pass
            elif path.startswith("mods/athena-"):
                # Exact CobbleFurnies 1.2.1 JAR requires Athena; its Fabric environment is *.
                f["env"]["server"] = "required"
            elif path.startswith(("mods/xaeroworldmap-","mods/xaerominimap-","mods/emi-","mods/fancymenu_")):
                f["env"]["server"] = "optional"
        manifest["dependencies"]["fabric-loader"] = FABRIC_LOADER
        manifest["name"] = "CobbleHorizons 1.3.0 RC1 — Living Horizons"
        manifest["versionId"] = ALPHA_VERSION
        manifest["summary"] = "Living Horizons release candidate: League, research, expeditions and a refreshed PokéMart."
        included = set(src.namelist())
        for old in included:
            if old.startswith("overrides/datapacks/CobbleHorizons-") and not old.endswith("/") and old not in firstparty:
                raise ValueError(f"Tracked first-party file missing from branch: {old}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as out:
            for info in src.infolist():
                if info.filename in DROP_CONFIGS:
                    continue
                if info.filename == "modrinth.index.json":
                    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
                elif info.is_dir():
                    data = b""
                else:
                    data = firstparty.get(info.filename, src.read(info.filename))
                out.writestr(info, data)
            for path in sorted(firstparty.keys() - included):
                if path not in DROP_CONFIGS:
                    info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(info, firstparty[path])
    with zipfile.ZipFile(target) as z:
        if z.testzip():
            raise ValueError("Generated package failed CRC")
        if len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("Duplicate ZIP entries")
        actual = json.loads(z.read("modrinth.index.json"))
        if [f["path"] for f in actual["files"] if f["path"].lower().startswith("mods/questz-")] != ["mods/questz-1.0.1.jar"]:
            raise ValueError("QuestZ legacy pin was lost")
        if len(actual["files"]) != 75 or actual["dependencies"]["fabric-loader"] != FABRIC_LOADER:
            raise ValueError("Bad RC1 manifest")
        return {"output": str(target), "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "entries": len(z.namelist()), "mods": 68, "manifest_files": 75,
                "loader": FABRIC_LOADER, "cobblemon": "1.8.4",
                "source_updated_mod_versions": len(version_ids),
                "nests_dens_removed": True, "questz": "1.0.1", "version": ALPHA_VERSION,
                "minecraft_runtime_tested": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report", type=Path, default=Path("dist/rc1-build-report.json"))
    args = parser.parse_args()
    result = build(args.baseline, args.repo.resolve(), args.output)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
