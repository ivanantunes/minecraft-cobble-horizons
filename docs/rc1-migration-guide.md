# Upgrade from CobbleHorizons 1.2.0

1. Export/back up the entire 1.2.0 instance and world (saves, configs, player data, advancements and mod data); do not overwrite the only copy.
2. Import the 1.3.0 MRPack as a separate instance using Java 21. Do not select Update All.
3. Launch and create a disposable world first. Confirm menu, QuestZ, capture, currency and sound.
4. Shut the game down. Copy the old world to the new instance and open the copy only. Keep the original intact. The pack retains the CobbleHorizons RCT series and historical advancement IDs, but this is not proof of save compatibility. Do not run the old migrate_1_2_all_online function just to upgrade 1.2 to 1.3.
5. Verify party/PC, inventory, existing structures, QuestZ and RCT progression. Nests & Dens was removed: its blocks/entities may be missing. SimpleTMs is retained to preserve its old items. RGS 0.8 worldgen affects new chunks; existing structures may not be converted. Do not downgrade a migrated save.
6. Stop if logs show missing registries, failed datapack loads or loss of player data. Preserve latest.log and the backup.

## Dedicated server
Server metadata is reviewed, not a runtime certification. Use a disposable server, Java 21, the exact manifest versions and server-eligible mods (including Athena, required by CobbleFurnies). Accept Mojang's EULA yourself before starting a server. Check server console for datapack and registry errors; confirm client joins, RCT and currencies. Do not publish a separate server pack or claim server support until verified.
