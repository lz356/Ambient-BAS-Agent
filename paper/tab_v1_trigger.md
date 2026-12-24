| Configuration | Seeds | Faults repaired | False dispatches | HVAC electricity saved (%) | Discomfort reduced (%) | LLM calls per day | Tokens per day (k) | Median reply (min) |
|---|---|---|---|---|---|---|---|---|
| BAS only | 5 |  |  |  |  |  |  |  |
| Rules, no LLM | 5 | 50/115 (43%) | 54 | +3.6 | −0.9 |  |  | 0 |
| On demand LLM | 2 | 19/46 (41%) | 103 | +5.5 | +13.3 | 7.2 | 191 | 20 |
| LLM on a 2 h clock | 2 | 26/46 (57%) | 71 | +12.6 | +12.4 | 12.0 | 302 | 60 |
| Ambient LLM (woken by events) | 2 | 30/46 (65%) | 92 | +11.6 | +9.4 | 12.7 | 344 | 20 |

: First experiment: the same LLM woken in three ways, and a rule set, on a BAS without Guideline 36 and without the conventional analytics (scenarios A1 to A6). Savings are relative to the run with the BAS only on the same scenario and seed. {#tbl:v1}
