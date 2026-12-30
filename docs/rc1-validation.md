# RC1 release gates

- Alpha 5 player smoke test: startup, capture, QuestZ, menu, music and ambient sounds passed; Alpha 4 rewards and currency passed.
- Alpha 5 exact 68 JARs and 293 version predicates passed. RC1 freezes those exact files; environment metadata is reviewed separately.
- RC1 CI checks archive, source datapacks, historical IDs, trainer overrides and caps, dependency constraints, prerequisites, economy and native advancement references.
- Outbreaks full configuration successfully encoded and decoded with its exact pinned codec and remapped Minecraft 1.21.1 registries (run 52808245107); event simulation and load not verified.
- 2026-12-30: owner reports RC1 quick gameplay and initial old-world test passed. No dedicated server available. Full campaign, RCT caps, postgame, event behavior and comprehensive migration were not independently exercised.
- Prepare a singleplayer-focused release with explicit limitations; no claim of dedicated server validation. The final package changes only the manifest release identity and loading-window version text. Publication requires owner approval.
- Keep PR #3 draft until approval; no merge or publication. 
