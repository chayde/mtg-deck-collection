# Goldfish Simulation Log: Azlask, the Swelling Scourge ("Azlask - EXP Farm")

## 2026-12-01 — Initial Baseline Pod Goldfish (20 sims, T10 turns, Bracket 2)

**Command:**
```
python scripts/multiplayer_goldfish.py "commander_decks/Planning/AzlaskExpFarm/moxfield_import.txt" --sims 20 --turns 10 --bracket 2
```

**Results:**
```text
--------------------------------------------------------------------
AGGREGATE DEPLOYMENT & MULLIGAN PROFILE
--------------------------------------------------------------------
  Commander cast rate: 79/80 (99%)
  Commander Cast Range: T2 - T9
  Commander Cast Avg:   T4.3
  Commander Cast Distribution:
    T 2: ##### (5)
    T 3: ################### (19)
    T 4: ######################### (25)
    T 5: ############## (14)
    T 6: ############# (13)
    T 7: # (1)
    T 8: # (1)
    T 9: # (1)

  Opening Hand Quality Breakdown (80 hands evaluated):
    Gold Keep (Mana + Ramp + Enabler):   55/80 (69%)
    Silver Keep (Mana + Curve):          24/80 (30%)
    Desperation Keep (Mulligan to <=5):   1/80 (1%)
    Average Starting Hand Size:          6.95 cards

--------------------------------------------------------------------
BRACKET READINESS (Bracket 2 (Core) — Target T9)
--------------------------------------------------------------------
  Target Window Readiness Rate (T<=9): 78/80 (98%)
  Engine Readiness Avg:  T4.7
  Engine Readiness Distribution:
    T 3: ######### (9)
    T 4: ########################### (27)
    T 5: ######################## (24)
    T 6: ################ (16)
    T 7: # (1)
    T 9: # (1)

  [BRACKET COMPLIANCE CHECK] Status: WARNING (Hyper-Fast Engine)
  Deck deploys its engine by T4.7 (hyper-fast for Bracket 2 (Core)). Check if early explosive mana or combo tutors leak into a higher bracket.
```

**Notes:**
- **Mana & Mulligan Stability:** Exceptional opening hand consistency (`69%` Gold Keeps, `30%` Silver Keeps, `6.95` avg hand size) powered by the full 10-fetch / 10-shock / 5-rainbow mana base. **Azlask** deploys reliably at `T4.3` avg (`99%` cast rate).
- **Bracket Tension:** While the deck runs **0 Game Changers** and is heavily constrained by playing all 16 Experience Counter legends, its fetch/shock mana base, *Sol Ring*, *Sylvan Library*, *Black Market Connections*, and tutors (*Eladamri's Call*, *Bring to Light*, *Lively Dirge*) push its engine readiness to **T4.7**, triggering a Bracket 2 hyper-fast warning.
