> **Development note — 1.3.0 Alpha 5:** the tables below document the published 1.2.0 baseline. The current test candidate uses Cobblemon 1.8.4, Fabric 0.20.1, QuestZ 1.0.1 and Outbreaks 1.1.2; Nests & Dens is excluded. See [current stability notes](alpha-5-december-updates.md) for details.

# Included Content — CobbleHorizons 1.2.0

The 1.2.0 MRPack manifest contains:

- **68 mods**;
- **1 externally distributed datapack**;
- **3 externally distributed resource packs**;
- **3 shader packs**.

The overrides add two first-party datapacks and one first-party resource pack, for effective totals of **3 datapacks** and **4 resource packs**.

Target platform:

- Minecraft 1.21.1
- Fabric Loader 0.19.3
- Java 21
- Cobblemon 1.7.3

## Core

| Project | Version | Purpose |
|---|---|---|
| Cobblemon | 1.7.3 | Core Pokémon gameplay |
| Fabric API | 0.116.15 | Fabric platform APIs |
| Fabric Language Kotlin | 1.13.13 | Kotlin runtime |

## Pokémon gameplay and progression

| Project | Version |
|---|---|
| Cobblemon Utility+ | 1.7.4 |
| Cobblemon Intros | 1.0.0 |
| Cobblemon Repel | 1.7-1.4 |
| Cobbledex | 1.2.0 |
| CobbleNav | 2.3.3 |
| Cobblemon Environment Interactions | 3.1.0 |
| Cobblemon Extra Structures | 1.3.0 |
| Cobblemon Integrations | 1.1.6 |
| Cobblemon Nests & Dens | 1.3.3 |
| Cobblemon Opponents | 1.7.1 |
| Cobblemon Pokémon Badges | 0.1.1 |
| Cobbreeding | 2.2.2 |
| Fix Cobblemon Pokémon Experience | 1.1.1 |
| Legendary Monuments | 8.1 |
| Mega Showdown | 1.9.3 |
| Myths and Legends | 1.9.0 |
| SimpleTMs | 2.3.3 |
| Radical Cobblemon Trainers API | 0.15.2-beta |
| Radical Cobblemon Trainers | 0.18.1-beta |
| RCT Capture Cap | 1.2.0 |
| Rad Gyms | 0.4.4 |
| Radical Gyms & Structures | RGS |
| CobbleStructures | 1.1.0 |

## Exploration, world and building

| Project | Version |
|---|---|
| Terralith | 2.6.2 |
| Lithostitched | 1.7.13 |
| Waystones | 21.1.40 |
| Xaero's Minimap | 26.4.2 |
| Xaero's World Map | 1.44.2 |
| CobbleDollars | 2.0.0 Beta 6.1 |
| Another Furniture | 4.0.2 |
| CobbleFurnies | 1.2 |
| Chipped | 4.0.2 |

## Interface, immersion and quality of life

| Project | Version |
|---|---|
| Jade | 15.10.6 |
| EMI | 1.1.24 |
| Mouse Tweaks | 2.26 |
| Inmis | 2.8.1 |
| MAmbience | 5.5.1 |
| Sounds | 2.4.22 |
| Ambient Environment | 18.0.0.2 |
| Accessories | 1.1.0-beta.53 |
| Mob Filter | 0.11.2 |
| QuestZ | 1.0.1 |
| Global Packs | 21.0.6 |

## Performance and graphics

| Project | Version |
|---|---|
| Sodium | 0.8.13-beta.2 |
| Lithium | 0.15.4 |
| ImmediatelyFast | 1.6.11 |
| FerriteCore | 7.0.3 |
| ModernFix | 5.25.1 |
| Iris | 1.8.14-beta.1 |
| Entity Model Features | 3.2.4 |
| Entity Texture Features | 7.1 |

## Branding and defaults

| Project | Version |
|---|---|
| FancyMenu | 3.9.9 |
| Drippy Loading Screen | 3.1.5 |
| Default Options | 21.1.8 |

## Libraries

| Project | Version |
|---|---|
| Forge Config API Port | 21.1.6 |
| Architectury API | 13.0.11 |
| Athena | 4.0.6 |
| Balm | 21.0.64 |
| Cloth Config API | 15.0.140 |
| Konkrete | 1.9.9 |
| Melody | 1.0.10 |
| MRU | 1.0.19 |
| owo-lib | 0.13.0-alpha.15 |
| Resourceful Lib | 3.0.12 |
| YetAnotherConfigLib | 3.8.2 |

## Datapacks

| Type | Project | Status |
|---|---|---|
| External | RCT Badges — Cobblemon Pokémon Badges | Distributed by MRPack manifest |
| First-party | CobbleHorizons QuestZ | 107 active gameplay quests + root; 12 Species Hunts disabled |
| First-party | CobbleHorizons Progression | CobbleHorizons League RCT series, key trainer overrides and migration helper |

## Resource packs

| Type | Project | Status |
|---|---|---|
| First-party | CobbleHorizons | Branding, UI identity, six original music tracks and visual adjustments |
| External | Cobblemon Battle Tracks | Battle-music resource pack |
| External | Cobblemon Interface | v1.6.0 |
| External | Cobblemon Interface: Modded | v1.9.4 |

Faithful 32x is **not** part of 1.2.0.

## Shaders

| Project | Version | Default use |
|---|---|---|
| MakeUp Ultra Fast | 9.0c | Optional |
| Complementary Reimagined | r5.8.1 | Optional |
| BSL | 8.3 | Optional |

## First-party music

`CobbleHorizons.zip` includes:

- Horizon Menu
- Routes and Fields
- Quiet Town
- Starlit Research
- Caves and Ruins
- Beyond the Horizon

Battle Tracks remains responsible for its own battle-music content.

## Source-control note

Third-party JARs, datapack ZIPs, resource-pack ZIPs and shader archives are release dependencies and should not be mirrored into normal Git history.

The source repository tracks first-party configuration, datapacks, project assets/documentation and the first-party CobbleHorizons resource pack.
