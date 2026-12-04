| Configuration | Seeds | Faults repaired | False dispatches | HVAC electricity saved (%) | Discomfort reduced (%) | Wake-ups per day | Tokens per day (k) | Median reply (min) |
|---|---|---|---|---|---|---|---|---|
| BAS only | 5 | – | – | – | – | – | – | – |
| Legacy rules, no LLM | 5 | 50/115 (43%) | 54 | +3.6 | −0.9 | – | – | 0 |
| Reactive LLM copilot | 2 | 19/46 (41%) | 103 | +5.5 | +13.3 | 7.2 | 191 | 20 |
| LLM agent, 2-h clock | 2 | 26/46 (57%) | 71 | +12.6 | +12.4 | 12.0 | 302 | 60 |
| LLM agent, event-driven | 2 | 30/46 (65%) | 92 | +11.6 | +9.4 | 12.7 | 344 | 20 |

: First matrix (trigger question, RQ1): LLM agents and legacy rules on a conventional BAS without the stack, scenarios S1–S6. Savings relative to the BAS-only run of the same scenario and seed. {#tbl:v1}
