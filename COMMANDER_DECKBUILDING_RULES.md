# Commander Deckbuilding Rules



## Commander Brackets

> **See [`BRACKETS.md`](BRACKETS.md) for the full bracket definitions**, including philosophy, expected game pace, and detailed per-bracket restrictions. Always consult that file when assigning a bracket to a new deck or evaluating whether a card is legal at a given power level.

### Quick Reference (Updated Dec 14, 2026)

| Bracket | Label | Mindset | Earliest Win / Setup | Game Changers | Permanent Fast Mana | 2-Card Combos | Extra Turns | MLD |
|---|---|---|---|---|---|---|---|---|
| 1 | Exhibition | Casual / Thematic | ~9 turns setup (T10+) | None | None | No | No intent for multiple | No |
| 2 | Battlecruiser | Casual / Focused | ~8 turns setup (T9+) | None | None | No | No intent for multiple | No |
| 3 | Clash | Casual / Tuned | ~7 turns setup (T7+) | Up to 3 | None (0) | No | No intent for multiple | No |
| 4 | High-Power | Explosive / Tuned | ~5 turns setup (T5+) | Up to 6 | Up to 3 | Yes | Yes | No |
| 5 | Unlimited | Competitive / Any | Any turn | Unlimited | Unlimited | Yes | Yes | Yes |

> **2027 CFP Check-In Dates:** March 8, 2027 | June 21, 2027 | October 4, 2027 | December 13, 2027

For detailed bracket definitions, restrictions, and decision guidance, read **[`BRACKETS.md`](BRACKETS.md)** before assigning or changing a deck's bracket.

---

## DeckCheck Threat Index (DTI) Framework

> **Authoritative Specification:** See [`DTI_FRAMEWORK.md`](DTI_FRAMEWORK.md) for the full framework rules, scoring matrices, and 12-benchmark rubrics.

While the official WotC bracket rules (Game Changers, Permanent Fast Mana, 2-card combos, mass land denial, extra turns) establish the statutory **floor** for a deck, the repository employs the **DeckCheck Threat Index (DTI)** to catch decks that the card lists miss:
*   **Axiom:** Magic is an economic and initiative race governed by compounding returns and the turn clock.
*   **12 Benchmarks (5 Domains):** Resources (`R1, R2`), Access (`A1, A2`), Pressure (`P1, P2, P3`), Interaction (`I1, I2`), Resilience (`S1, S2, S3`).
*   **Threat Score (0-96):** Calibrated score bands (B1: <16 w/ restriction, B2: 16-31, B3: 32-41, B4: 42-67, B5: 68-96).
*   **The Hard Gates (Statutory + Mechanical):**
    1. *Statutory Bracket Gates:*
       - Any Game Changer -> Min B3 (Clash).
       - Any Permanent Fast Mana GC, any 2-card combo, intentional multiple extra turns, 4-6 GCs, or 2-3 Permanent Fast Mana GCs -> Min B4 (High-Power).
       - 7+ GCs, 4+ Permanent Fast Mana GCs, or Mass Land Denial (MLD) -> Min B5 (Unlimited).
    2. *Velocity Gate (>= 28 -> Min B4):* `Velocity = R1 + A2 + P1 + P2 + S1`.
    3. *Early Finish Gate (-> Min B4):* Eliminates opponents or locks out table by Turn 5 (`P1 in {S, A}`).
    4. *Suppression Gate (-> Min B4):* Early severe asymmetric denial or stax (`I2 = S` by Turn 6).
    5. *Unlimited / cEDH Gate (-> Min B5):* Peak vector >= 40, `P1 in {S, A}`, and 0-untap win (`P2 = S`).
*   **Rule:** The DTI can **only push a deck UP, never down**. If WotC rules say Bracket 4, it is Bracket 4. If WotC rules say Bracket 3 but DTI or any Gate mandates Bracket 4, the deck is promoted to Bracket 4.
*   **Tooling:** Run `python scripts/dti_evaluator.py "<path/to/deck>"` to audit any deck and generate `<deck>/dti_report.html`.

---

## Game Changers List (59 Cards - 5 Categories)

> **Authoritative Source:** Commander Brackets Beta Update (December 14, 2026).
> **Dynamic Scryfall Verification:**
> Scryfall tracks Game Changers via `is:gamechanger` (note: local scripts override stale Scryfall flags with the authoritative 59-card list when needed):
> - **Verify Single Card (Fastest):** `python scripts/scryfall_lookup.py "Card Name"`
> - **CLI (By Color Identity):** `python scripts/scryfall_lookup.py --search "is:gamechanger id<=WUBRG"`
> - **CLI (All Game Changers):** `python scripts/scryfall_lookup.py --search "is:gamechanger"`
> - **Web:** [Scryfall Game Changers Search](https://scryfall.com/search?as=grid&order=color&q=is:gamechanger)

##### Disruption (17)

* Aura Shards
* Braids, Cabal Minion
* Cyclonic Rift
* Drannith Magistrate
* Farewell
* Fierce Guardianship
* Force of Will
* Glacial Chasm
* Grand Arbiter Augustin IV
* Humility
* Narset, Parter of Veils
* Notion Thief
* Opposition Agent
* Orcish Bowmasters
* Teferi's Protection
* Tergrid, God of Fright
* The Tabernacle at Pendrell Vale

##### Tutors (15)

* Crop Rotation
* Demonic Consultation
* Demonic Tutor
* Enlightened Tutor
* Entomb
* Gamble
* Gifts Ungiven
* Imperial Seal
* Intuition
* Mystical Tutor
* Natural Order
* Survival of the Fittest
* Tainted Pact
* Vampiric Tutor
* Worldly Tutor

##### Resource Advantage (11)

* Bolas's Citadel
* Field of the Dead
* Griselbrand
* Jeska's Will
* Mana Drain
* Necropotence
* Rhystic Study
* Seedborn Muse
* Smothering Tithe
* Sylvan Primordial
* The One Ring

##### Permanent Fast Mana (12 - Banned in B1-B3; Max 3 in B4)

* Ancient Tomb
* Chrome Mox
* Gaea's Cradle
* Gemstone Caverns
* Grim Monolith
* Lion's Eye Diamond
* Mana Vault
* Mishra's Workshop
* Mox Amber
* Mox Diamond
* Mox Opal
* Serra's Sanctum

> **Sol Ring Exception:** Sol Ring remains legal as 1 per deck across all brackets (1-5) and is **not** counted as Permanent Fast Mana.

##### Combo Pieces (4)

* Ad Nauseam
* Displacer Kitten
* Thassa's Oracle
* Underworld Breach

*(Removed on Dec 14, 2026: Biorhythm, Coalition Victory, Consecrated Sphinx, Panoptic Mirror.)*

---

## Banned List

The following is the official banned list for Commander games. These cards are not legal to play without prior agreement from the other players in the game, and may steer your playgroup to avoid other, similar cards. For the underlying philosophy that drives the banlist, see the Format Philosophy section below.

*(Unbanned on Dec 14, 2026 and moved to Game Changers: Griselbrand, Sylvan Primordial.)*

All cards that refer to the ante mechanic (full list [here](https://gatherer.wizards.com/Pages/Search/Default.aspx?action=advanced&text=+%5b%22%20ante.%22%5d))

All cards that Wizards has removed from constructed formats (full list [here](https://magic.wizards.com/en/articles/archive/news/depictions-racism-magic-2020-06-10))

All cards with the Conspiracy card type (full list [here](https://gatherer.wizards.com/Pages/Search/Default.aspx?action=advanced&special=true&type=+%5b%22Conspiracy%22%5d))

* Ancestral Recall
* Balance
* Black Lotus
* Channel
* Chaos Orb
* Dockside Extortionist
* Emrakul, the Aeon's Torn
* Erayo, Soratami Ascendant
* Falling Star
* Fastbond
* Flash
* Golos, Tireless Pilgrim
* Hullbreacher
* Iona, Shield of Emeria
* Jeweled Lotus
* Karakas
* Leovold, Emissary of Trest
* Library of Alexandria
* Limited Resources
* Lutri, the Spellchaser
* Mana Crypt
* Mox Emerald
* Mox Jet
* Mox Pearl
* Mox Ruby
* Mox Sapphire
* Nadu, Winged Wisdom
* Paradox Engine
* Primeval Titan
* Prophet of Kruphix
* Recurring Nightmare
* Rofellos, Llanowar Emissary
* Shahrazad
* Sundering Titan
* Time Vault
* Time Walk
* Tinker
* Tolarian Academy
* Trade Secrets
* Upheaval
* Yawgmoth's Bargain




## The Philosophy of Commander (as defined by Wizards of the Coast)



Commander is not a traditional format of Magic: the Gathering. Where other formats are managed to create an environment where continuous improvement and zero-sum gameplay are desirable and incentivized, Commander offers an environment where those goals are not the only things to aspire to. The Commander Rules Committee's decisions are informed by a gameplay philosophy that is expressed and reinforced by its rules and ban list. 



This philosophy is defined by three principles:



##### Social

Commander is **social**. Each game is a journey the players share, where every player is considerate of the experiences of everyone involved. Magic is a competition in the same sense that all games are competitions, but whenever the act of competing comes into conflict with a social atmosphere, Commander prioritizes and protects the social atmosphere. Format management decisions are intended to:



* Encourage positive, communal experiences where people can bond over the shared experience of gaming
* Help players communicate their preferences and arrive at a shared set of expectations



##### Creative

Commander is a format for **creative expression**. It's the format where players can use nearly the entire catalogue of Magic's history to build decks rooted in lore, showcasing art, or telling stories. It is also a place where players engage with the mechanical aspects of the cards like a puzzle, discovering novel and exciting configurations as they explore. Format management decisions are intended to:



* Promote an environment where players are not pressured to conform to any specific method of deckbuilding
* Maximize the available card pool
* Incorporate new official Magic content into the format as it is created



Stable

Commander is **stable**. Commander players become emotionally invested in their decks through play and personalization, and that bond is an important part of the experience. Players who build Commander decks should be confident they will be able to play with them over long periods of time. Format management decisions are intended to:



* When necessary, make changes, even large ones, but not for the purpose of defining a metagame, "shaking things up," or in reaction to the hot topic of the day 
* Minimize changes that require players to actively maintain their decks



**The role of the Commander Rules Committee is to preserve these principles when they come into conflict with other goals or philosophies, and balance them against each other when a possible decision requires prioritization.**
