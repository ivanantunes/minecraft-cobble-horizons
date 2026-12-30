# RC1 release gates

- Alpha 5 player smoke test: startup, capture, QuestZ, menu, music and ambient sounds passed; Alpha 4 rewards and currency passed.
- Alpha 5 exact 68 JARs and 293 version predicates passed. RC1 freezes those exact files; environment metadata is reviewed separately.
- RC1 CI checks archive, source datapacks, historical IDs, trainer overrides and caps, dependency constraints, prerequisites, economy and native advancement references.
- Outbreaks full configuration successfully encoded and decoded with its exact pinned codec and remapped Minecraft 1.21.1 registries (run 52808245107); event simulation and load not verified.
- Pending: RC1 short smoke test; actual RCT battle/caps, expedition and species negative tests, Mega and legendary completion, Outbreak frequency/load, server startup/join, backed-up 1.2 world migration. These are release gates, not a requirement for the owner to replay every quest. Static checks do not replace them.
- Keep PR #3 draft until approval; no merge or publication. 
