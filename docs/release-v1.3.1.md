# CobbleHorizons 1.3.1 — Stability Hotfix

This maintenance update focuses on stability and compatibility following Living Horizons, preserving the existing campaign and progression.

## Crash and progression fixes
- Temporarily removed Cobblemon Outbreaks 1.1.2 due to a confirmed binary API incompatibility with Cobblemon 1.8.4.
- Repaired eight battle and evolution quest predicates, restoring the affected branches of the Adventure Guide (35 quests in total). All 151 advancement IDs, requirements, rewards and trainer progression are retained.
- Corrected four Legendary Monuments loot tables and the invalid Sprout Tower advancement icon.
- Repaired 23 outdated spawn preset references across 17 Myths & Legends encounters while retaining explicit biome filters, spawn weights, key items and other encounter fields.
- Prevented new generation of the broken nonlegendary Traditional Village variant. Existing chunks and its registry ID are retained.

## Audio, configuration and visuals
- Added 8,294 missing MAmbience block-material mappings, including 275 stone fallbacks and 10 intentionally silent entries. Existing sound settings and armor mappings are preserved.
- Migrated the Waystones configuration without changing teleport costs or rules.
- Removed duplicate resource-pack copy requests and the outdated ETF configuration.
- Corrected the Iris shader selection; removed the optional problematic MakeUp shader. Complementary Reimagined and BSL remain available.
- Disabled overlapping ModernFix biome-cache optimization and restored standard vanilla DataFixer initialization.

## Compatibility and validation
Minecraft 1.21.1, Fabric 0.20.1, Java 21, Cobblemon 1.8.4. Recommended RAM: 6 GB; 8 GB may be appropriate for systems with sufficient available memory. All 67 retained mods remain at their previous exact versions. 150 playable quests and 78 shop offers remain.

The owner approved RC1 singleplayer gameplay; the follow-up logs show successful new-world loading and orderly shutdown, with no recurrence of the original crash, advancement parsing errors, obsolete spawn presets or missing footstep entries. Automated RC1 checks passed 18 unit tests, 67 JAR integrity checks, 287 dependency predicates, eight real Minecraft predicate codec roundtrips and the actual MAmbience loader.

## Known limitations
- Some upstream DataFixer, configuration, model/texture and resource-reload audio messages remain.
- Three upstream dojo/Mustard loot references remain unresolved; their rewards may be incomplete.
- The fresh-world test logged missing/corrupt .old backup files for several Cobblemon player-data stores. Existing-world data preservation is not fully certified. Back up the entire instance and world before upgrading and verify Pokémon, Pokédex, moves and progression. Do not delete save files to resolve these messages.
- Dedicated server support, all late-game encounters and comprehensive migration remain unverified.
- Mass Outbreaks will remain unavailable until a compatible addon is verified.

**Minecraft is the world. Pokémon is the game.**
