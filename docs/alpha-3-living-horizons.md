# Alpha 3 — Living Horizons

Test candidate, same branch and PR #3. No changes to Minecraft, Fabric, Cobblemon or mod versions from player-tested Alpha 2.2 (68 mods, 75 manifest files).

## New quests (14)
- **Horizon Expeditions** after Field Pokédex: Woodland, Drylands, Highlands, Coast, Caverns and Frost surveys; Horizon Atlas requires all six. Vanilla biome IDs and Minecraft 1.21.1 location predicates; no worldgen changes. Rewards are currency and vanilla XP, not items.
- **Horizon Research** after Horizon Elite: first Alpha capture, three Alpha captures, three Shiny captures, 100 battle victories, 150 captures, 30 evolutions and a mastery milestone requiring all five advanced objectives. Wording describes cumulative milestones, not a guaranteed fresh-event count since unlocking. No prior IDs are removed.

Alpha capture uses the native trigger added in Cobblemon 1.8.0; verify runtime condition behavior in-game. Biome arrays use the vanilla location predicate; verify with actual world generation. Sources:
- https://wiki.cobblemon.com/index.php?title=1.8.0
- https://wiki.cobblemon.com/index.php?title=Advancements
- https://mcasset.cloud/1.21.1/data/minecraft/advancement/adventure/adventuring_time.json

## Deferred for verification
- Twelve Species Hunts remain disabled; a generic capture must never satisfy a specific species hunt. Need source-level evidence and positive/negative gameplay tests.
- Mega and legendary-specific objectives require exact addon event/item verification; no generic objective falsely labeled as a Mega evolution or legendary capture.
- Outbreak defaults are unchanged pending actual wave and performance tests; no invented config schema.
- Shop prices are retained pending the user's currency and trainer test. New quests pay provisional currency.
- Visual branding, additional structures, dedicated-server and save migration are later tasks.

## Acceptance
136 advancement definitions (123 active gameplay quests, one root, 12 disabled). Static build checks do not prove Minecraft event timing. Alpha 2.2 initial gameplay passed 7/10 checks; economy, trainers and cap still pending. Do not publish or merge before runtime verification.
