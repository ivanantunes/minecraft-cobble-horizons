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
