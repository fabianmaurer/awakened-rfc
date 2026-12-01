# Passive search comparison — 2026-11-19

Keep the adaptive search as the single `optimize_passives` implementation. It returned higher median eHP on three of four tested builds, and lower median runtime on three. The Elementalist showed a small median eHP regression and the Luminary took slightly longer. This is a small comparison, not evidence of global superiority.

Both searches received a deep preset and at most 48 full candidate evaluations per run, the same saved equipment and configurations, and the same floors within each build. Adaptive used seeds 0 and 1 on the public snapshots, and 0, 1 and 2 on Infernal Blow. The reported adaptive median uses those completed seeds. Local was deterministic. Its Luminary search exhausted its candidate streams after 36 evaluations.

| Build | Local eHP | Adaptive range | Adaptive median | Local time | Adaptive median time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Infernal Blow Chieftain | 85.8k | 102.8–136.8k | 112.3k | 79.3s | 52.9s |
| Herald of Agony Luminary | 71.7k | 72.4–111.5k | 92.0k | 47.8s | 54.8s |
| Charged Dash Juggernaut | 23.5k | 24.8–25.8k | 25.3k | 83.6s | 54.9s |
| Corrupting Fever Elementalist | 393.5k | 381.4–393.9k | 387.7k | 89.5s | 59.0s |

Infernal Blow retained >5M FullDPS, >15k physical maximum hit, >70k eHP, >=80% increased AoE and enough unreserved mana for one use. For the public snapshots, the shared objective was TotalEHP with at least 90% of baseline selected-skill DPS and 95% of every finite damage-type maximum hit. The enemy was Pinnacle; other saved assumptions and flask states were preserved. Mana affordability was required where the baseline had usable mana metrics. These comparisons do not establish sustained flask or resource uptime.

The Elementalist export has 122 regular points at level 98, exceeding the enforced 121-point cap. Its listed baseline eHP is a reference, not a feasible incumbent. Both searches returned trees within the cap; the first adaptive seed traded some eHP to do so.

One initial Juggernaut adaptive seed-0 run failed with a missing temporary PoB response path. An unchanged retry completed with no engine failures; the table uses that completed result. The first Luminary local run overlapped briefly with the end of the Infernal batch, so its timing was replaced with a clean repeat, which reproduced its score. Initial failures and repetitions remain in the raw data.

The public sample consists of author-shared PoB snapshots found alongside public Covens builds, not a uniform random ladder sample. Browser automation was unavailable. A poison Bladefall snapshot was excluded because its tree was 3.29.

Sources:

- [Herald of Agony Luminary](https://pobb.in/TxZDnvuLrVAt), [author's poe.ninja character](https://poe.ninja/poe1/builds/covens/character/kara8991-2821/Nerotox_Blitzschlag).
- [Charged Dash Juggernaut](https://pobb.in/WcbxhESFl5He), [author's source page](https://pobarchives.com/build/VWwnxhCE).
- [Corrupting Fever Elementalist](https://pobb.in/VtGjmQC7OFfj), [author's source page](https://pobarchives.com/build/CUBanEQG).

Raw snapshots, scripts, result JSON, repeats and the compared source-code snapshot are retained under `generated/passive-search-comparison/`. That directory is local and ignored. The historical comparison scripts require the archived source version to reproduce the retired local search; the current MCP exposes one search and no strategy selector.

For new resumable parameter-grid experiments, use the [offline calibration runner](passive-calibration.md). The prepared local four-build suite is `generated/passive-calibration/suite.json`.
