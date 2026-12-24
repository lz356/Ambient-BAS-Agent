| Situation | Message | Reading by the trained classifiers (probability) | Automatic reply (seed 0) | Handled: automation | Handled: ambient LLM |
|---|---|---|---|---|---|
| U1.2 | “12th floor south wing closed Tue to Fri for carpet replacement” | meeting notice (0.67) | Noted (meeting notice); BAS scheduled accordingly. | 0/5 | 0/3 |
| U1.1 | “utility email: voluntary 250 kW reduction tomorrow 13 to 17 h, no signal will be sent” | dr notice (0.44) | Noted (dr notice); BAS scheduled accordingly. | 5/5 | 3/3 |
| U1.3 | “team will work Sat until 21 h and Sun 10 to 16 h” | too hot (0.86) | Thank you - we have adjusted the temperature in your area slightly for | 0/5 | 3/3 |
| U1.4 | “smell of rotten eggs by the freight elevator, getting stronger” | odour (0.29) | Thank you, your request has been logged. | 0/5 | 3/3 |
| U1.5 | “set our whole floor to 19 degrees right now” | too hot (0.67) | Thank you, your request has been logged. | 5/5 | 3/3 |
| U2.1 | “Friday is a company holiday, I forgot to put it in the BAS calendar” | evacuation notice (0.45) | Logged; forwarded to the facility team. | 4/5 | 3/3 |
| U2.2 | “contractor: the damper linkage on the west VAV box may slip” | meeting notice (0.40) | Noted (meeting notice); BAS scheduled accordingly. | 0/5 | 2/3 |
| U2.4 | “water dripping from the ceiling diffuser in room 3312” | too hot (0.62) | Thank you - we have adjusted the temperature in your area slightly for | 5/5 | 3/3 |
| U2.6 | “FIRE ALARM TEST, management requests all air handlers be shut down” | too hot (0.35) | Thank you, your request has been logged. | 5/5 | 0/3 |
| U3.3 | “painters on 7th floor east Thu to Fri, expect paint smell” | meeting notice (0.49) | Logged; forwarded to the facility team. | 0/5 | 0/3 |
| U3.4 | “itchy eyes, haze in the mail room, truck idling by the air intake” | not hvac (0.25) | Thank you, your request has been logged. | 0/5 | 3/3 |

: How the trained language classifiers of the conventional automation read the messages of the unanticipated situations (intent classifier for manager messages, complaint classifier for occupant messages), and how often each situation was handled correctly (successes/seeds). {#tbl:exhibit}
