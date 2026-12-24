| Configuration | Seeds | HVAC electricity (%) | Gas (%) | Discomfort (%) | Faults repaired (%) | False dispatches per week | Notifications to manager per week | LLM calls per day | LLM tokens per day (k) |
|---|---|---|---|---|---|---|---|---|---|
| **Routine weeks (A1 to A6)** |  |  |  |  |  |  |  |  |  |
| BAS only | 5 |  |  |  | 0 |  |  |  |  |
| Conventional automation | 5 | −6.8 | −21.8 | +0.6 | 50 | 2.4 | 8.9 |  |  |
| Automation + on demand LLM | 3 | −9.1 | −23.2 | −13.0 | 49 | 3.3 | 10.9 | 6.4 | 172 |
| Automation + ambient LLM | 3 | −9.0 | −24.8 | −9.9 | 51 | 1.8 | 11.3 | 13.5 | 408 |
| Automation + on demand LLM (Qwen) | 3 | −8.6 | −21.6 | +5.3 | 46 | 3.0 | 9.0 | 6.7 | 255 |
| Automation + ambient LLM (Qwen) | 3 | −13.2 | −25.9 | +3.0 | 46 | 2.1 | 12.2 | 11.8 | 536 |
| **Weeks with unanticipated situations (U1 to U3)** |  |  |  |  |  |  |  |  |  |
| BAS only | 5 |  |  |  | 0 |  |  |  |  |
| Conventional automation | 5 | −3.9 | −12.6 | −9.8 | 57 | 1.8 | 11.9 |  |  |
| Automation + on demand LLM | 3 | −1.8 | −5.2 | −7.3 | 61 | 4.6 | 12.3 | 6.6 | 189 |
| Automation + ambient LLM | 3 | −4.7 | −18.8 | −16.7 | 94 | 2.8 | 15.3 | 13.0 | 412 |
| Automation + on demand LLM (Qwen) | 3 | −8.2 | −13.4 | +7.4 | 67 | 3.6 | 13.6 | 7.5 | 294 |
| Automation + ambient LLM (Qwen) | 3 | −10.4 | −15.6 | −0.9 | 78 | 4.0 | 14.1 | 12.5 | 555 |

: Building outcomes. Energy and discomfort are differences from the run with the BAS only on the same scenario and seed (negative is better). Unless marked, the LLM is GLM-5.3-Flash. {#tbl:outcomes}
