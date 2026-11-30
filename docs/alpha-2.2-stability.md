# Alpha 2.2 — Progression & Stability

All work stays in `feature/1.3.0-living-horizons` and PR #3. Published
1.2.0 and master remain unchanged.

## Decisions and evidence

- Cobblemon 1.8.4, Fabric Loader 0.19.5, QuestZ 1.0.1, existing 68 mods.
- QuestZ is selected from the SHA-pinned 1.2 baseline directly in the builder,
  not installed and then patched. Exact Modrinth version IDs and shader
  pins are retained; versioned configs are overlaid, excluding runtime caches
  and Nests & Dens configs. Historical scripts are retained as reference.
- All 122 advancement IDs and reward function IDs are preserved. 12 disabled
  species hunts stay disabled until species-specific behavior is tested.
- The first capture description now identifies the eight-Apricorn prerequisite.
- Level 15 rewards 2,000 CobbleDollars instead of two Small Exp. Candies, so
  that reward cannot accidentally satisfy the next inventory milestone.
- The 14 RCT defeat objectives preserve their cumulative defeat + mandatory
  prerequisite semantics. They do not promise that the actual historical
  battle happened after the parent. Previously recorded criteria are not reset.
- SimpleTMs remains installed to preserve old item IDs; random legacy TM/TR
  drops are disabled as an initial duplication mitigation. Recipe coexistence
  and native TM behavior still need gameplay tests.
- Nests & Dens 1.3.3 remains excluded; no proven drop-in compatible migration
  has been identified. No replacement is added before testing. Old saves must
  be copied and backed up before opening.

## Automated checks

The package audit checks the documented trigger and condition names across
all advancement definitions, RCT trainer override references, mandatory
prerequisites, direct reward-to-child and full-threshold cross-tree inventory overlaps, and manifest
hash/size fields. It does not emulate Minecraft, cumulative statistics,
inventory changes, registry validation or saved-world migration.

References:
- https://wiki.cobblemon.com/index.php?title=Advancements
- https://srcmc.gitlab.io/rct/docs/latest/configuration/data_pack/advancements/
- https://modrinth.com/mod/questz/version/1.0.1%2B1.21.1

## Runtime gates (not verified)

New instance, Java 21: open the actual QuestZ book (check Controls for
QuestZ binding; vanilla Advancements is not the QuestZ book), select starter,
collect eight Red Apricorns, capture a Pokémon, test trainer and level cap,
then rewards and the rest of the League. Test postgame event timing, TMs,
Outbreaks and PokéMart. Dedicated server and backed-up 1.2 world migration
remain required. No release or merge before these checks.

## Reward follow-up

Six additional rewards (Friendly Capture Kit, Master Capture Protocol, A Different Color, Wild Battle Specialist, Wild Battle Veteran and Evolution Expert) now pay provisional CobbleDollars instead of directly granting the complete inventory requirement of another quest. Prices are deliberately conservative and are not yet balanced in playtests. Smaller grants across independent branches remain valid sources of items, as do purchases; the validator does not simulate accumulated inventory. No advancement IDs or already-earned rewards are reset.
