# Magic: The Gathering Deck Project

This repository manages deck lists, analysis, and upgrade plans for both Paper Magic (Commander/EDH) and MTG Arena. It tracks deck evolution, power level compliance, and collection data.

## 🛠️ Key Project Features

*   **Commander Bracket System:** All Commander decks are categorized into 5 Brackets (Exhibition to cEDH) to ensure balanced gameplay.
*   **Game Changers Tracking:** Monitoring high-impact staples as defined in `COMMANDER_DECKBUILDING_RULES.md`.
*   **Deck Changelogs:** Every deck maintains a chronological history of card changes and the reasoning behind them.
*   **Arena Optimization:** Leveraging Untapped.gg data and Wildcard management to maintain Tier 1 performance.

---

## 📂 Project Structure

### 📜 Root Files
*   **`COMMANDER_DECKBUILDING_RULES.md`**: The source of truth for power level brackets and "Game Changers".
*   **`COMMANDER_TEMPLATE.md`**: "New Era" baseline card ratios (38 lands, 10 ramp, 12 draw, 12 removal, 6 sweepers, 31 plan).
*   **`DeckShapeReferenceGuide.md`**: Authoritative guide on internal deck geometry (Generators, Amplifiers, Payoffs, Advantage Pillars) and the Commander Subtraction Principle to engineer high-synergy Bracket 3/4 powerhouses.
*   **`DeckShapeReferenceGuide.html`**: Interactive visual dashboard for Deck Shape Theory with shape diagrams, card galleries, and the 7-step deck auditor.
*   **`FetchableLandsReferenceGuide.md`**: Authoritative reference guide ranking fetch lands, Revised duals, crowd lands, and all fetchable duals/triomes by tempo and downside for Commander.
*   **`FetchableLandsReferenceGuide.html`**: Interactive dark-mode visual catalog of all 97 fetchable lands with card images, quick filters, and sticky navigation.
*   **`BudgetCommanderLands.md`**: Comprehensive reference guide for budget Commander lands and mana base packages.
*   **`BoardWipesReferenceGuide.md`**: Tactical reference guide for the top 20 MTG board wipes and mass disruption options.
*   **`GEMINI.md`**: Context and instructions for AI agents.
*   **`history.md`**: Chronological log of major decisions and match history.
*   **`collection.csv`**: Database of card collection data.

### 🛡️ `/commander_decks`
Organized by ownership status and project type.

#### 📁 `/Owned`
Decks physically built and ready for play.
*   **The Hive (Slivers):** 5-Color tribal (The First Sliver).
*   **Karametra Angels:** Selesnya ramp and tribal synergy.
*   **Captain America:** Jeskai Equipment Voltron.
*   **Meren Reanimator:** Golgari graveyard value.
*   **Sauron Midrange:** Grixis Amass and Ring Temptation.
*   **Incredible Hulk (Gamma Smash):** Temur +1/+1 counters / Gamma Tribal (Bruce Banner // The Incredible Hulk). Bracket 3.
*   **The Ur-Dragon (Kibler's Flight):** 5-Color Dragon Tribal. Bracket 2 Mid-Budget version.
*   **Henzie Blitz:** Jund Blitz & Value Reanimation Engine (Henzie "Toolbox" Torre). Bracket 3.
*   **Rocco, Street Chef:** Naya Impulse Gastronomy & Food Tokens ("The Street Chef's Kitchen"). Bracket 3.
*   **The Great Goblin:** Rakdos Goblins / +1/+1 Counters & Aristocrats Burn ("The Goblin King's Court").
*   **Smaug the Impenetrable:** Rakdos Dragon Masochism / Self-Damage Treasures & Artifact Aristocrats ("The Golden Hoard"). Bracket 3.
*   **The Borg Queen:** Esper ({W}{U}{B}) Artifact Creature Swarm, Double Strike & Assimilate Midrange ("Phase 1 Bracket 3 Upgrade"). Bracket 3 (38/96 DTI · 44.0% 100-Game ForgeSim Pod Win Rate).
*   **Valgavoth, Harrower of Souls:** Rakdos ({B}{R}) Group Slug, Triggered Life Loss & Card Advantage Engine ("Phase 1 Bracket 3 Overhaul"). Bracket 3 (1/3 Game Changers).
*   **Preconstructed Decks:** Original and modified PreCons (Ashling, Bello, Disa, Ulalek, etc.).

#### 📁 `/External`
Completed decks built for family and friends.
*   **John:**
    *   **Rafiq Voltron:** Bant Exalted/Commander damage.
*   **Christina:**
    *   **Alela Faerie Rogues:** Dimir "Flash" shell (Cunning Conqueror).

#### 📁 `/Planning`
Decks under development, research, or being optimized.
*   **Potential Future Commanders:** A list of ideas for **Jamie** (Wife) and **Mark**.
*   **Omnath Landfall:** 4-Color value engine (Locus of Creation).
*   **Thalia & Gitrog:** Abzan Landfall & Hatebears.
*   **Yidris Cascade:** 4-Color "Value Cascade".
*   **Ulamog Ramp:** Colorless high-power ramp.
*   **Zimone Engine:** Simic Landfall for **Christina**.
*   **Ramses, Assassin Lord:** Dimir Assassin Tribal alt-win condition (Shadow Brotherhood).
*   **Nekusar, the Mindrazer:** Grixis Group Slug & Forced Draw / Wheels (Lethal Library).
*   **Ulalek, Fused Atrocity:** 5-Color Devoid / Eldrazi Tribal & Stack Duplication (Eldrazi Stack Incursion). Bracket 3.
*   **Mahadi, Emporium Master:** Rakdos Treasure Aristocrats & Sacrifice Control ("The Blood Market"). Bracket 3.
*   **Svella, Ice Shaper:** Gruul Big-Mana Activated Ability & Topdeck Stompy ("The Icy Forge"). Bracket 3.
*   **Sygg, River Cutthroat:** Dimir Group Slug, Goad & End-Step Attrition Control ("The Toll of the River"). Bracket 3.
*   **The Necrobloom:** Abzan ({W}{B}{G}) Go-Wide Zombie Apocalypse & Landfall Swarm Engine ("Abzan Zombie Apocalypse") [Reference/Archived]. Bracket 3.
*   **Gisa, the Hellraiser:** Mono-Black ({B}) Zombie Horde Apocalypse & Instant-Speed Crime Swarm Engine ("The Hellraiser's Horde"). Bracket 3.
*   **Caesar, Legion's Emperor:** Mardu Tokens, Aristocrats & Burn Swarm Engine ("The Legion's Swarm"). Bracket 3.
*   **Atraxa, Praetors' Voice:** Non-Red (WUBG) Superfriends, Proliferate Value Engine & Asymmetric Board Control ("The Superfriends Sovereign"). Bracket 3.
*   **Krenko, Mob Boss:** Mono-Red Goblin Tribal / Swarm Aggro & Untap Combos ("Exponential Swarm & Untap Combos"). Bracket 3.
*   **Krenko Bracket 3:** Mono-Red Goblin Tribal / Swarm Aggro, Infinite Untap Combos & Stack Protection ("Pragmatic High-Power Swarm & Untap Combos"). Bracket 3.
*   **Jin Sakai, Ghost of Tsushima:** Esper Three-Front Saboteur Control & Double-Strike Value Engine ("The Three-Front Standoff"). Low Bracket 3 (33/96 DTI, 0 Game Changers).
*   **Obeka, Splitter of Seconds:** Grixis Combat-Triggered Upkeep Multiplier, Monarch Courts & Initiative Value Engine ("The Chronomancer's Courts"). Bracket 3 (40/96 DTI, 1/3 Game Changers).
*   **Azlask, the Swelling Scourge:** 5-Color Experience Counter Synergy & Eldrazi Spawn/Scion Midrange ("Azlask - EXP Farm"). Bracket 2 (19/96 DTI, 0 Game Changers).


### 🎮 `/arena_decks`
Optimized lists for MTG Arena formats (Standard, Brawl, Timeless).
*   **Dimir Midrange:** Current Tier 1 Standard engine.
*   **The First Sliver:** Various Brawl and Combo builds.
*   **Glarb Brawl:** Sultai value.
*   **Thalia and The Gitrog Monster:** Abzan Landfall, Stax & Graveyard Midrange Brawl.
*   **Omniscience Combo:** Simic and Temur variations.
*   **Golgari Foundations & Jeskai Artifacts:** Synergy-focused builds.

---

## 🤖 AI-Assisted Deck Building: Card Research Workflow

### Background

Deck building sessions in this project are collaborative — Mark describes what he needs, and Claude researches and recommends cards. The original workflow relied on Claude's training knowledge to suggest card names, then verified them afterward using `scripts/scryfall_lookup.py`. This works but has one structural weakness: Claude can occasionally hallucinate a card name that sounds plausible but doesn't exist, and verification only catches it after the suggestion has already been made.

### The ID-Based Recommendation Workflow (Added 2026-05-01)

A new script — `scripts/scryfall_recommend.py` — was added as an **optional, experimental** alternative for the card discovery phase. It was inspired by a technique used in the [deckbuilder-rag](https://github.com/Rgaliant/deckbuilder-rag) project, adapted for this repo's human-in-the-loop, cross-machine workflow.

**The core idea:** Instead of asking Claude to name cards from memory, Claude runs a Scryfall search first, which returns a numbered list of verified real cards. Claude then selects by ID number only. A second resolve step confirms every chosen ID maps to an actual card before anything is added to a deck. Hallucination becomes structurally impossible — Claude can only pick from what Scryfall returned.

**The workflow from Mark's perspective is unchanged.** You describe what you need in plain English ("find me ramp cards for Grolnok under $2"). Claude writes the Scryfall query, runs the search, picks IDs, resolves them, and presents confirmed cards with reasoning. You never touch the terminal or write a query.

### How It Works — Step by Step

```
You:   "Find me self-mill creatures for Grolnok, budget, green or blue"

Claude runs:
  python3 scripts/scryfall_recommend.py \
    --search "o:mill id<=UBG commander:legal t:creature cmc<=4" \
    --label "Grolnok self-mill creatures" \
    --limit 30

  → Scryfall returns up to 30 real cards
  → Each gets a temp ID: R001, R002, R003...
  → Session saved to cache/recommend_session.json

Claude reads the list, picks the best fits:
  "I'd go with R004 (Aftermath Analyst), R016 (Blanchwood Prowler),
   R018 (Blossoming Tortoise) — here's why for each..."

Claude runs:
  python3 scripts/scryfall_recommend.py --resolve R004 R016 R018

  → Full card details printed and confirmed
  → Any invalid ID flagged as [WARNING] — hallucination guard fires

Claude presents confirmed cards, you approve, Triple Update proceeds.
```

### Session File

Each search overwrites `cache/recommend_session.json` with the current candidate list. Like all other cache files, this is committed to the repo and shared across machines — `git pull` on a different computer restores the session. Resolve IDs from a search before running a new one if you need results from both.

### Relationship to Existing Scripts

| Script | Role | Status |
|--------|------|--------|
| `scripts/scryfall_lookup.py` | Named lookups, oracle text verification, batch lookups | **Unchanged — still primary** |
| `scripts/swap_matrix.py` | Visual swap matrix, delta math, rules watchdog & atomic apply (with auto Forge sync) | **Primary for deck swaps** |
| `scripts/sync_to_forge.py` | Direct MTG Forge `.dck` export & automated synchronization | **Primary for Forge testing** |
| `scripts/minnow_prep.py` | Elephant-Minnow (EMM) blind spec packer, cross-file drift detector & `minnow_report.html` renderer | **New — primary for EMM cold reviews** |
| `scripts/scryfall_recommend.py` | Card discovery via ID-based search | **Optional experiment** |
| `scripts/manapool_price_deck.py` | Deck pricing via Manapool | **Unchanged** |

`scryfall_recommend.py` imports `scryfall_lookup.py` as a library. It adds no new API dependencies and uses the same rate limiting, caching, and retry logic.

### How to Revert to the Old Workflow

If the ID-based workflow turns out to be slower, more cumbersome, or less useful than the original approach, reverting is simple — nothing in the old workflow was changed:

1. **Stop using `scryfall_recommend.py`** — just don't run it. `scryfall_lookup.py` and all existing scripts are completely untouched.
2. **Tell Claude to go back to the old approach** — say "stop using the recommend script, just look up cards the old way." Claude will revert to suggesting cards from training knowledge and verifying with `scryfall_lookup.py` afterward.
3. **Optionally remove the script** — delete `scripts/scryfall_recommend.py` and `cache/recommend_session.json`, and remove the entries added to `CLAUDE.md` and `API_REFERENCE.md` in the "ID-Based Card Recommendation" sections. The rest of both files is unaffected.

No deck files, no Moxfield imports, no goldfish scripts, and no history was changed as part of this addition.

---

## 🔄 Maintenance & Synchronization

**CRITICAL:** All changes made to this project must be committed and pushed to the [GitHub repository](https://github.com/chayde/mtg-deck-collection) to maintain synchronization across environments.

When updating decks, ensure:
1.  **Changelog is updated** with the date and reason for changes.
2.  **Bracket compliance** is verified against the ruleset.
3.  **Moxfield Import** sections are updated for easy export.