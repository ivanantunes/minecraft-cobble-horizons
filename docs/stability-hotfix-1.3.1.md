# 1.3.1 Stability Hotfix — test candidate

Based on the SHA-256-pinned public 1.3.0 archive. One branch and one draft PR; no merge, release, or Modrinth publication.

## Confirmed issues and repairs
- At tick 48,000, Outbreaks 1.1.2 calls the removed BestSpawnerConfig.getBuckets() method, crashing the integrated server. Remove that one addon from the manifest and its bundled configuration temporarily. Retain Cobblemon 1.8.4 and all other versions. No world files or player data are touched.
- Eight Cobblemon battle/evolution criteria rejected object-shaped player predicates. Convert to a loot-context array containing entity_properties with entity=this and the original predicate. Preserve the eight advancement IDs, criterion names, requirements, counts, gates and rewards; 27 dependent quests should load again. Static regression tests reject the old shape. Actual in-game loading still required.
- Four Legendary Monuments loot tables and one Extra Structures advancement reference missing items. The build derives narrow data overrides from hash-verified JARs, preserving loot quantities/weights and advancement triggers. Substitutions: matching apricorn fruit and Tamato Berry; display-only fallback icon Poké Ball. No mod JAR edits.
- Default Iris shader selection referred to an old ZIP. Select the actual bundled Complementary Reimagined version; shaders stay disabled by default.

## Pending and limitations
Traditional Village jigsaw, unidentified spawn preset origins, MakeUp shader expression, audio/resource pack reload issues, model/texture and footstep logs, DataFixer messages: investigate without suppressing errors or making speculative gameplay changes. Outbreaks remains unavailable until a compatible version or verified port is available. Do not advertise dedicated server support. This is a test candidate, not a certified runtime fix.

## Smoke test
Back up the complete existing instance and world. Import as a NEW instance, verify Outbreaks is absent from Mods (an in-place update may leave the old JAR), then copy ONLY a backed-up world. Do not delete player advancements, PC/party or trainer data. Open QuestZ and check that battle/evolution and descendant branches are visible; check latest.log for failed advancement parsing and missing loot IDs. Run past the original crash point on the copied world. Check menu, audio and bundled shaders separately. Send latest.log and any crash report. No full campaign replay required.

## Integrated RC1

- Test 1 was reported working; its follow-up log no longer contains the original crash or advancement/loot parsing failures.
- Map 8,294 unique missing block IDs from the log using MAmbience's own material suggestions, with 275 unknown groups falling back to stone and 10 intentionally silent entries. Include mergeable server and separate clientside datapacks, retain original armor and audio settings. No log filtering.
- Add the missing Waystones boolean and remove its obsolete key. Keep existing teleport rules, costs, cooldowns and generation distances. Audit the config against the exact compiled field schema.
- Stop Global Packs from copying already-installed resource packs onto themselves; preserve Default Options selection and all four pack files. Omit the rejected ETF config so its native defaults are used on a fresh instance.
- Replace 23 missing preset references across 17 Myths & Legends encounters with current water and targeted flower/river constraints. Preserve all other encounter fields, including key items, explicit biomes and weights. This is a compatibility design, not a measured spawn-rate test.
- Prevent new generation of the single nonlegendary Traditional Village variant whose starting template is absent, using an empty biome tag while preserving the structure registry ID. Existing chunks are not edited.
- Remove the optional MakeUp 9.6 shader that logged an unresolved expression; retain Complementary and BSL with shaders off by default. Disable the redundant ModernFix biome cache mixin and use standard vanilla DFU initialization for save upgrades (may use more startup RAM). Mod-added entities may still lack upstream DataFixers; do not suppress their messages.
- No other mod versions changed. All 151 quest definitions, 150 playable quests, original progression and currency rewards preserved. Runtime graphical validation, actual encounter frequencies, all campaign paths and comprehensive old-world migration are not certified by static or isolated-codec tests. Keep PR #5 draft until final player test.

## Final package and RC1 log review

The owner approved gameplay. Two RC1 logs show successful integrated-server startup, player join and orderly shutdown with all dimensions saved. The error-only excerpt contains 189 error messages: 180 DataFixer registrations, one ETF default fallback, four audio streams closed during resource reload and four missing/corrupt .old player-data files (tm_moves, pokedex, cobblemonplayerdata, cobblenav/spawndata). No original crash, failed custom advancement parsing, obsolete spawn-preset messages, Waystones config reset or missing footstep mappings appear. The full log indicates a fresh New World creation; the .old warnings might reflect absent initial backups, but data loss on an existing save cannot be ruled out. Keep backups and verify existing-world player data before public rollout. Three loot references to legendarymonuments:chests/dojo_towers_vaults/tower_reward remain unresolved; dojo and Mustard rewards may be incomplete. Existing config auto-corrections, missing model/texture warnings and other upstream warnings remain. No speculative fixes or suppression added after approved RC1. Full campaign, dedicated server and save migration are not certified.

Final package version 1.3.1, identical to approved RC1 except modrinth.index.json release identity and Drippy loading title. No publication or merge authorized.
