# E356R — scoped superorganism replication

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

Fresh-salt replication of E356's scoped rule: a governed 2-of-3 colony is correct under
Byzantine error at matched label cost where a single agent reading only the liar is not.

| salt | colony | single | honest colony | honest single |
|---|---|---|---|---|
| primary | **43/48** | **0/48** | 43/48 | 44/48 |
| replication | **43/48** | **0/48** | 43/48 | 43/48 |

Exact McNemar primary: 43/0, p = 1.14e-13. Scope is narrow: collective correctness under
Byzantine error, not general research superiority and not AGI.

```bash
python3 verify_e356r_offline.py .
```
