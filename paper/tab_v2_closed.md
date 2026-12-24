| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week | Notifications to manager per week | LLM wake-ups per day | LLM tokens per day (k) |
|---|---|---|---|---|---|---|---|---|---|
| BAS only | 5 |  |  |  | 0 |  |  |  |  |
| Conventional automation | 5 | −6.8 | −21.8 | +0.6 | 50 | 2.4 | 8.9 |  |  |
| Automation without functional tests | 5 | −9.9 | −24.7 | +1.0 | 52 | 3.0 | 9.0 |  |  |
| Automation without complaint rule | 5 | −8.8 | −23.0 | −1.8 | 50 | 2.7 | 9.6 |  |  |
| Automation without occupied standby | 5 | −6.8 | −22.0 | +0.4 | 50 | 2.4 | 8.9 |  |  |
| Automation + on demand LLM | 3 | −9.1 | −23.2 | −13.0 | 49 | 3.3 | 10.9 | 6.4 | 172 |
| Automation + ambient LLM | 3 | −9.0 | −24.8 | −9.9 | 51 | 1.8 | 11.3 | 13.5 | 408 |

: Routine weeks (A1 to A6), with the variants of the conventional automation. Energy and discomfort are differences from the run with the BAS only on the same scenario and seed (negative is better). {#tbl:closed}
