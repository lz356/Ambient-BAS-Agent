| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week | Notifications to manager per week | LLM wake-ups per day | LLM tokens per day (k) |
|---|---|---|---|---|---|---|---|---|---|
| BAS only | 5 |  |  |  | 0 |  |  |  |  |
| Conventional automation | 5 | −3.9 | −12.6 | −9.8 | 57 | 1.8 | 11.9 |  |  |
| Automation without functional tests | 5 | −5.1 | −15.1 | −10.9 | 77 | 3.6 | 11.9 |  |  |
| Automation without complaint rule | 5 | −6.8 | −13.2 | −0.8 | 57 | 2.1 | 11.7 |  |  |
| Automation without occupied standby | 5 | −3.1 | −12.5 | −8.8 | 57 | 1.7 | 11.7 |  |  |
| Automation + on demand LLM | 3 | −1.8 | −5.2 | −7.3 | 61 | 4.6 | 12.3 | 6.6 | 189 |
| Automation + ambient LLM | 3 | −4.7 | −18.8 | −16.7 | 94 | 2.8 | 15.3 | 13.0 | 412 |

: Weeks with unanticipated situations (U1 to U3), with the variants of the conventional automation. Energy and discomfort are differences from the run with the BAS only on the same scenario and seed (negative is better). {#tbl:open}
