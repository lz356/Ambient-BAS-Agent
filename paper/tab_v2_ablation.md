| Operator variant | World | Weeks | Discomfort (%) | HVAC electricity (%) | Faults repaired | False dispatches | Functional tests | Items handled (%) | Tokens (%) |
|---|---|---|---|---|---|---|---|---|---|
| without functional tests | closed | 5 | −3.3 | +0.5 | 10 vs 9 | 15 vs 13 | 0 vs 19 | – | −2 |
| without site knowledge | closed | 4 | +9.5 | −4.5 | 9 vs 7 | 18 vs 10 | 16 vs 19 | – | 0 |
| without language input | open | 3 | +19.5 | −8.0 | 4 vs 5 | 6 vs 7 | 7 vs 8 | 47 vs 63 | −49 |
| Qwen3.6-27B instead of GLM-5.3-Flash | closed | 18 | +13.5 | −4.5 | 32 vs 35 | 38 vs 33 | 78 vs 69 | – | +31 |
| Qwen3.6-27B instead of GLM-5.3-Flash | open | 9 | +19.9 | −5.4 | 14 vs 17 | 36 vs 25 | 32 vs 37 | 74 vs 74 | +37 |

: Ablations of the LLM operator, each compared with the full operator on the same scenario-seed weeks (relative differences in %, counts as variant vs full operator). {#tbl:ablation}
