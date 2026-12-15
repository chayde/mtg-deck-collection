---
name: dti-auditor
description: >-
  Audits and categorizes Commander decks into brackets (1-5) using the DeckCheck
  Threat Index (DTI) framework. MANDATORY whenever creating, categorizing,
  assigning, or tuning a deck to a specific bracket, calculating Velocity and
  Suppression threat vectors, verifying gatekeepers, assembling card ledgers,
  and generating visual DTI HTML reports.
---

# DeckCheck Threat Index (DTI) Deck Auditor

This skill provides the authoritative runbook for evaluating any Magic: The Gathering Commander deck using the **DeckCheck Threat Index (DTI)** framework.

Traditional power-level evaluation failed because it treated power as "distance from cEDH." DTI replaces this with the **Physics of Magic**: an initiative-driven economic race governed by compounding returns, multiplayer friction, and turn clocks.

---

## The 3 Foundational Axioms

1. **Cards are Contextual:** A card only matters for what it does to the resource ledger (mana, cards, life, turn cycles) and the game plan of that specific deck.
2. **Zones and Life are Aliases:** Graveyard and exile are usable resource pools until denied; life is an expendable buffer.
3. **The Turn Clock is a Multiplier:** Decks win either by contracting their own clock (speed/combo) or dilating the table's clock (stax/attrition).

---

## The 12 Universal Benchmarks (5 Domains)

*   **Resources (The Fuel):**
    *   `R1` — Mana Velocity & Sufficiency (Clock, Max 10 pts)
    *   `R2` — Card Flow & Replenishment (Modifier, Max 8 pts)
*   **Access (The Engine):**
    *   `A1` — Selection & Functional Redundancy (Modifier, Max 8 pts)
    *   `A2` — Assembly Velocity (Clock, Max 10 pts)
*   **Pressure (Winning the Game):**
    *   `P1` — Critical Onset & Lethality (Clock, Max 10 pts: S=T1–3, A=T4–5, B=T6–7, C=T8–9, F=T10+)
    *   `P2` — Win Inevitability & Compactness (Clock, Max 10 pts: S=0 untap steps, A=1, B=2, C=3, F=4+)
    *   `P3` — Exposure & Predictability (Modifier, Max 8 pts)
*   **Interaction (Disruption):**
    *   `I1` — Reactive Disruption (Modifier, Max 8 pts)
    *   `I2` — Proactive Restriction & Denial (Modifier, Max 8 pts: S=Asymmetric hard lock/severe early attrition)
*   **Resilience (Defense):**
    *   `S1` — Plan Shielding & Protection (Modifier, Max 8 pts)
    *   `S2` — Engine Recovery (Buffer, Max 4 pts)
    *   `S3` — Independence & Backup Plans (Buffer, Max 4 pts)

---

## Step-by-Step Audit Procedure

### Step 1: Ingest Deck Context & Telemetry
1. Open and read `<deck_dir>/moxfield_import.txt` and the main `.md` deck file to understand the commander, archetype, and key win lines.
2. Check for `<deck_dir>/GOLDFISH_LOG.md`. If a goldfish simulation has been logged, note:
   * **Average Commander Deployment Turn** (grounds `R1` mana tempo).
   * **Opening Hand Keep Stability** (% Gold vs Silver vs Desperation).
   * **Average Engine Readiness Turn** (directly grounds `P1` critical onset turn).

### Step 2: Evaluate the 12 Benchmarks & Assign Tiers
Consult [`DTI_FRAMEWORK.md`](../../../DTI_FRAMEWORK.md) for the exact ladder criteria. Assign a tier (**S, A, B, C, F**) to each benchmark:
* `S` — Format Ceiling / Decisive
* `A` — Compounding Advantage
* `B` — Advantage / High Synergy
* `C` — Parity / Baseline Operation
* `F` — Impaired / Deficit

### Step 3: Construct the Card Ledger
Map every card in the deck to the specific benchmarks it supports. Cards that perform multiple functions appear under multiple benchmarks (e.g. *Esper Sentinel* under `R2`, `I2`, and `A2`).

### Step 4: Write or Update `<deck_dir>/dti_eval.json`
Save the evaluation data matching this JSON schema:
```json
{
  "deck_name": "DeckName",
  "thematic_restriction": false,
  "archetype": "Archetype Name",
  "threat_onset": "turn X",
  "engine_ready": "turn Y",
  "response_cycles": 1,
  "overview": "Tactical summary of the deck's primary progression...",
  "primer": {
    "core_strategy": ["Step 1...", "Step 2..."],
    "mulligan_priorities": {
      "keep": "Hands with...",
      "avoid": "Hands missing..."
    },
    "key_tips": ["Tip 1...", "Tip 2..."]
  },
  "weaknesses": {
    "critical": ["Exile sweepers..."],
    "moderate": ["Rule of law stax..."],
    "minor": ["Life loss from lands..."]
  },
  "key_cards": [
    {"card": "Card Name", "note": "Primary function..."}
  ],
  "grades": {
    "r1": "A", "r2": "B", "a1": "B", "a2": "A",
    "p1": "B", "p2": "A", "p3": "B", "i1": "C",
    "i2": "F", "s1": "A", "s2": "C", "s3": "C"
  },
  "justifications": {
    "r1": "High density of fast mana dorks and cost reducers.",
    ...
  },
  "card_ledger": {
    "r1": [{"card": "Sol Ring", "role": "Positive mana rock"}],
    ...
  }
}
```

### Step 5: Execute the Deterministic Engine
Run the evaluator script from the repository root:
```bash
python scripts/dti_evaluator.py "<deck_dir>"
```

### Step 6: Review the Hard Gatekeepers & WotC Statutory Floor
Check the output report to ensure no gatekeeper was unintentionally tripped:
1. **Velocity Gate ($\text{Velocity} = R1 + A2 + P1 + P2 + S1 \ge 28$):** Mandates **Bracket 4 (High-Power)** regardless of total score.
2. **Early Finish Gate (Zero-Untap Override / Table Elimination by Turn 5):** Triggered when $P1 = S$, or $P1/A2 \in \{S, A\}$ with $P2 = S$ (zero untap steps) -> Mandates **Bracket 4 (High-Power)**.
3. **Suppression Gate ($I2 = S$):** Deploys hard asymmetric locks / stax (*Winter Orb*, *Static Orb*, *Stasis*) -> Mandates **Bracket 4 (High-Power)** (or **Bracket 5 (Unlimited)** if classified as Mass Land Denial). Note: High-attrition decks ($I2: A$) remain in Bracket 3 if overall score is `<= 41/96`.
4. **Unlimited / cEDH Gate (Peak Vector $\ge 40$, $P1 \in \{S, A\}$, $P2 = S$):** Mandates **Bracket 5 (Unlimited)**.
5. **WotC Statutory Floor (Dec 14, 2026):**
   - **B1-2:** 0 Game Changers, no 2-card combos, no intent for multiple extra turns, no MLD.
   - **B3 (Clash):** Up to 3 Game Changers, **0 Permanent Fast Mana GCs**, **no 2-card combos**, no intent for multiple extra turns, no MLD.
   - **B4 (High-Power):** Up to 6 Game Changers (max 3 Permanent Fast Mana GCs), combos & extra turns allowed, no MLD.
   - **B5 (Unlimited):** No restrictions (7+ GCs, 4+ Fast Mana GCs, or MLD). *Remember: DTI only pushes UP, never down.*

### Step 7: Deliver the Results
Provide the user with:
* The Threat Index score (out of 96) and Final Bracket placement.
* The Velocity (clock speed) and Suppression (denial) vector scores.
* Gatekeeper audit status (passed or triggered).
* Direct links to [`<deck_dir>/dti_audit.md`](./) and the interactive visual dashboard [`<deck_dir>/dti_report.html`](./).

---

## Calibrated Empirical Anchor Decks (Official DeckCheck Baselines)

Use these calibrated decks to ground every future evaluation:

### Anchor 1: TheHive (Sliver Tribal Aggro-Cascade) — Bracket 3 Apex
*   **Threat Score:** **50 / 96** (Bracket 3 ceiling, 32–51 band)
*   **Vectors:** Velocity: **24 / 48** | Suppression: **16 / 40**
*   **Clock:** Onset Turn 5 ($P1: A$), Ready Turn 4 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 6 table elimination.
*   **Benchmarks:** $R1: A, R2: S, A1: S, A2: A, P1: A, P2: A, P3: B, I1: B, I2: B, S1: A, S2: A, S3: A$.
*   **Calibration Principle:** High-synergy cascade and cycling provide S-tier access and flow, but fair interaction ($I2: B$) and 1 untap cycle for combat damage keep it safely in Bracket 3.

### Anchor 2: HenzieBlitz (Jund Blitz Reanimator) — Bracket 3 Apex (Ceiling)
*   **Threat Score:** **50 / 96** (Apex Ceiling of Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **24 / 48** | Suppression: **20 / 40**
*   **Clock:** Onset Turn 4 ($P1: A$), Ready Turn 3 ($A2: S$), Response Cycles: 2 ($P2: B$).
*   **Benchmarks:** $R1: A, R2: S, A1: A, A2: S, P1: A, P2: B, P3: B, I1: A, I2: A, S1: B, S2: A, S3: A$.
*   **Calibration Principle:** Empirically proves the exact 50/52 boundary between Bracket 3 and Bracket 4. With Myojin of Night's Reach (mass hand discard), the deck scored 52/96 ($P3: A$) landing on the B4 floor. Replacing Myojin with Gruff Triplets shifted Exposure to $P3: B$ (combat window with blockers/removal), dropping the Threat Score to 50/96 into solid Bracket 3 alongside *TheHive*. Crucially demonstrates that Tier A Proactive Denial ($I2: A$, Suppression 20/40 via Maha, Massacre Wurm, and Archon) is 100% legal in Bracket 3 and does not trip the Suppression Gate.

### Anchor 3: RoccoStreetChef (Naya Food & Exile Midrange) — Bracket 3 Solid Engine
*   **Threat Score:** **46 / 96** (Solid Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **24 / 48** | Suppression: **16 / 40**
*   **Clock:** Onset Turn 5 ($P1: A$), Ready Turn 3 ($A2: S$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 7 kill.
*   **Benchmarks:** $R1: A, R2: S, A1: B, A2: S, P1: A, P2: B, P3: B, I1: A, I2: F, S1: B, S2: S, S3: A$.
*   **Calibration Principle:** Extremely fast Turn 3 engine readiness ($A2: S$), S-tier card flow ($R2: S$), and S-tier recovery ($S2: S$ via permanent Food tokens) are kept safely in mid-Bracket 3 by having zero stax or denial ($I2: F$), granting symmetrical cards, and affording opponents 2 response cycles.

### Anchor 4: HearthhullTheWorldseed (Jund Lands Precon) — Bracket 3 High-Synergy Precon Baseline
*   **Threat Score:** **40 / 96** (Precon Floor of Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **18 / 48** | Suppression: **13 / 40**
*   **Clock:** Onset Turn 6 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 7 kill.
*   **Benchmarks:** $R1: A, R2: S, A1: A, A2: A, P1: B, P2: A, P3: B, I1: B, I2: B, S1: C, S2: A, S3: A$.
*   **Calibration Principle:** Modern synergy precons land at the 40/96 floor of Bracket 3: their clocks are slower (Turn 4 engine, Turn 6 threat onset, 18/48 velocity) and protection is fragile ($S1: C$), but massive card draw ($R2: S$) and land recursion ($S2: A$) comfortably lift them above the Bracket 2 ceiling (31).

### Anchor 5: YshtolaNightsBlessed (Esper Spellslinger Precon) — Bracket 2 Apex (Ceiling)
*   **Threat Score:** **31 / 96** (Exact ceiling of Bracket 2, 16–31 band)
*   **Vectors:** Velocity: **13 / 48** | Suppression: **12 / 40**
*   **Clock:** Onset Turn 7 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 9 kill.
*   **Benchmarks:** $R1: B, R2: A, A1: B, A2: A, P1: B, P2: B, P3: B, I1: A, I2: B, S1: B, S2: A, S3: A$.
*   **Calibration Principle:** Defines the boundary line between Bracket 2 and Bracket 3: a slower Turn 7 onset, 2 untap cycles ($P2: B$), and lower mana/velocity (13/48) cap the deck at 31/96 despite running premier Esper control interaction ($I1: A$) and reliable card draw ($R2: A$).

### Anchor 6: EtaliConqueror (Gruul Stompy / ETB Clone Ramp) — Bracket 3 Explosive Stompy
*   **Threat Score:** **40 / 96** (Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **18 / 48** | Suppression: **12 / 40**
*   **Clock:** Onset Turn 4 ($P1: A$), Ready Turn 4 ($A2: A$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 6 kill.
*   **Benchmarks:** $R1: A, R2: S, A1: S, A2: A, P1: A, P2: B, P3: B, I1: C, I2: F, S1: C, S2: A, S3: B$.
*   **Calibration Principle:** Demonstrates why an explosive Turn 4 threat onset ($P1: A$) does not automatically promote a deck to Bracket 4: concluding the game takes 2 untap cycles ($P2: B$, Turn 6 kill), shielding is fragile ($S1: C$), and interaction is near zero ($I1: C, I2: F$), cleanly validating Gate 2's Zero-Untap Override.

### Anchor 7: IncredibleHulk (Temur Stompy & Combat Combo) — Bracket 3 Exact Floor
*   **Threat Score:** **32 / 96** (Exact floor of Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **18 / 48** | Suppression: **14 / 40**
*   **Clock:** Onset Turn 5 ($P1: A$), Ready Turn 5 ($A2: A$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 7 kill.
*   **Benchmarks:** $R1: A, R2: A, A1: B, A2: A, P1: A, P2: B, P3: B, I1: B, I2: F, S1: C, S2: A, S3: A$.
*   **Calibration Principle:** Defines the exact floor threshold of Bracket 3 (32/96): paired with Caltrops soft infinite combat loop, heavy green ramp and 8/8 trample onset establish the 32 threshold immediately above the Bracket 2 ceiling (31/96).

### Anchor 8: Karametra (Selesnya Angels & Landfall) — Bracket 3 Exact Floor
*   **Threat Score:** **32 / 96** (Exact floor of Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **18 / 48** | Suppression: **13 / 40**
*   **Clock:** Onset Turn 6 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 8 kill.
*   **Benchmarks:** $R1: A, R2: B, A1: B, A2: A, P1: B, P2: B, P3: B, I1: B, I2: B, S1: A, S2: A, S3: A$.
*   **Calibration Principle:** Re-confirms the exact 32/96 floor of Bracket 3 alongside Hulk: despite running 4 Game Changers and Aura Shards denial ($I2: B$), its Turn 4 engine, Turn 6 onset ($P1: B$), and 2 untap cycles anchor it firmly at 32/96.

### Anchor 9: Marchesa (Grixis Aristocrats & Loops) — Bracket 3 Solid
*   **Threat Score:** **37 / 96** (Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **19 / 48** | Suppression: **13 / 40**
*   **Clock:** Onset Turn 6 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 7 kill.
*   **Benchmarks:** $R1: A, R2: A, A1: A, A2: A, P1: B, P2: A, P3: B, I1: B, I2: B, S1: B, S2: A, S3: A$.
*   **Calibration Principle:** Illustrates the impact of high compactness and redundancy: with 10 fast rocks ($R1: A$), high redundancy ($A1: A$), and infinite persist loops ($P2: A$), it finishes in 1 response cycle and lands squarely at 37/96 in mid-Bracket 3.

### Anchor 10: The Great Goblin (Rakdos Swarm & Aristocrats) — Bracket 3 Solid
*   **Threat Score:** **41 / 96** (Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **19 / 48** | Suppression: **13 / 40**
*   **Clock:** Onset Turn 6 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 7 kill.
*   **Benchmarks:** $R1: A, R2: S, A1: A, A2: A, P1: B, P2: A, P3: B, I1: B, I2: B, S1: B, S2: A, S3: A$.
*   **Calibration Principle:** Demonstrates the power of S-tier card flow ($R2: S$) coupled with 1-cycle compactness ($P2: A$): continuous impulse draw off dying Goblins combined with the Putrid Goblin infinite persist loop lifts it cleanly to 41/96 in mid-Bracket 3.

### Anchor 11: Gisa the Hellraiser (Mono-Black Zombie Crimes) — Bracket 3 Game Changer Floor
*   **Threat Score:** **31 / 96** (Score Floor: Bracket 2 [16–31], Promoted to Bracket 3 via 3 Game Changers)
*   **Vectors:** Velocity: **13 / 48** | Suppression: **12 / 40**
*   **Clock:** Onset Turn 6 ($P1: B$), Ready Turn 4 ($A2: A$), Response Cycles: 2 ($P2: B$) $\rightarrow$ Turn 8 kill.
*   **Benchmarks:** $R1: B, R2: A, A1: B, A2: A, P1: B, P2: B, P3: B, I1: A, I2: B, S1: B, S2: A, S3: A$.
*   **Calibration Principle:** Crucial empirical discovery confirming the statutory WotC Game Changer Floor ($DTI \ge \text{WotC Floor}$): while its physical clock and engine threat score is 31/96 (identical to Y'shtola at the apex ceiling of Bracket 2), running 3 official Game Changers (*Bolas's Citadel*, *Field of the Dead*, *The One Ring*) establishes a hard statutory floor of Bracket 3 (Upgraded Casual).

### Anchor 12: Krenko (Mono-Red Goblin Aggro-Combo) — Bracket 4 WotC MLD Floor
*   **Threat Score:** **42 / 96** (Score Floor: Bracket 3 [32–51], Promoted to Bracket 4 via Blood Moon MLD)
*   **Vectors:** Velocity: **24 / 48** | Suppression: **16 / 40**
*   **Clock:** Onset Turn 5 ($P1: A$), Ready Turn 4 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 6 kill.
*   **Benchmarks:** $R1: A, R2: A, A1: A, A2: A, P1: A, P2: A, P3: B, I1: B, I2: B, S1: A, S2: A, S3: A$.
*   **Calibration Principle:** Crucial empirical discovery confirming DeckCheck's strict enforcement of WotC Mass Land Denial (MLD) rules: despite scoring 42/96 (solid Bracket 3) and running zero Game Changers (0/3) and zero 2-card combos, running Blood Moon (classified as Mass Land Denial) triggers a hard statutory floor of Bracket 4 (MLD not allowed in Bracket 3). Removing Blood Moon immediately returns the deck to Bracket 3 (Upgraded Casual).

### Anchor 13: Smaug the Impenetrable (Rakdos Dragon Masochism) — Bracket 3 Solid Engine
*   **Threat Score:** **39 / 96** (Solid Bracket 3, 32–51 band)
*   **Vectors:** Velocity: **22 / 48** | Suppression: **15 / 40**
*   **Clock:** Onset Turn 5 ($P1: A$), Ready Turn 5 ($A2: A$), Response Cycles: 1 ($P2: A$) $\rightarrow$ Turn 6 kill.
*   **Benchmarks:** $R1: A, R2: B, A1: A, A2: A, P1: A, P2: A, P3: A, I1: B, I2: B, S1: B, S2: A, S3: B$.
*   **Calibration Principle:** Empirically demonstrates how an explosive 7-CMC masochism engine commander with self-damage triggers, 16–20 Treasure bursts, and 1-cycle win compactness lands at 39/96 in solid Bracket 3 without tripping Bracket 4 gates. Fast rituals and looting accelerate Smaug to Turn 5, where noncombat damage triggers (Cut Propulsion, Blasphemous Act) convert into lethal aristocrat drain within 1 response cycle.










