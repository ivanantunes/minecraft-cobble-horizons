# Alpha 4 — Integrated Living Horizons

Same 68 mods, same PR #3, no new branch. 1.2.0 remains public. 151 advancement definitions, 150 active gameplay quests, root.

## Verified evidence and changes
- Exact official JARs (SHA-512 checked) inspected in Actions runs 46443008992, 46443222525 and 46443436942. Cobblemon 1.8.4 CaughtPokemonCriterion codec accepts player, type and count only and matches type, not species. PartyCheckCriterion compares species resource IDs and matching count. Twelve Species Hunts renamed Species Records and reactivated with original IDs and exact one-target party predicate. Existing Pokemon, capture, trade or PC transfer count; no false capture-only claims. Move duplicate target species to PC.
- Mega Showdown JAR has get_any_mega_bracelet, get_any_mega_stone and mega_evolve native advancements. Three quests check native advancements and Horizon Elite.
- Five Legendary Monuments summon advancements confirmed in exact JAR: Mew, Ho-Oh, Heatran, Darkrai, Cresselia. Individual milestones and mastery use those records, not generic captures. Previously earned native milestones count after Horizon Elite.
- Three structure expeditions, Archaeologist, Species Atlas and Living Horizons Master. New and restored quests pay currency. Medicine and stone prices reduced; ten held/training items added, old Pokeball and EXP prices unchanged. No badge locks claimed. Loading window title and datapack descriptions refreshed; existing artwork/menu layout unchanged.
- No new mods or world generation; Alpha 2.2 early gameplay passed, new content needs integrated tests.

## Outbreaks
Pinned JAR confirms required root sections and settings. Standalone codec serialization failed due to missing remapped Minecraft class net/minecraft/class_3542; incomplete config would cause default fallback. Keep the generated full config, then apply proposed profile with scripts/tune_outbreak_profile.py. This is not shipped as active config. Confirm decode and gameplay.

## Release blockers
Integrated QA: fresh import, startup, QuestZ, currencies, trainer and cap, new quests and negative cases, Outbreaks, backed-up migration and dedicated server. Visual art refresh, badge-gated shops, repeatable events and exact capture-only species tracking remain deferred. No publication or merge before acceptance.
