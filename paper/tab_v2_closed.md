| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week | Notifications to manager per week | LLM wake-ups per day | LLM tokens per day (k) |
|---|---|---|---|---|---|---|---|---|---|
| G36 BAS only | 5 | – | – | – | 0 | – | – | – | – |
| Conventional stack | 5 | −6.8 | −21.8 | +0.6 | 50 | 2.4 | 8.9 | – | – |
| Stack without functional tests | 5 | −9.9 | −24.7 | +1.0 | 52 | 3.0 | 9.0 | – | – |
| Stack without complaint reflex | 5 | −8.8 | −23.0 | −1.8 | 50 | 2.7 | 9.6 | – | – |
| Stack without occupied standby | 5 | −6.8 | −22.0 | +0.4 | 50 | 2.4 | 8.9 | – | – |
| Stack + LLM copilot | 3 | −9.1 | −23.2 | −13.0 | 49 | 3.3 | 10.9 | 6.4 | 172 |
| Stack + LLM operator | 3 | −9.0 | −24.8 | −9.9 | 51 | 1.8 | 11.3 | 13.5 | 408 |

: Closed world (S1–S6). Energy and discomfort are differences from the G36 BAS-only run of the same scenario and seed (negative is better). {#tbl:closed}
