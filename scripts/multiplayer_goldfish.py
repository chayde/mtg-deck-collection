#!/usr/bin/env python3
"""
Multiplayer Goldfish Simulator — Scryfall-powered, deck-agnostic

This script simulates a 4-player Commander game (a "pod") to see how fast 
a deck can gold-fish its commander. It uses the Scryfall API to automatically
understand what cards do (ramp, rocks, dorks, etc.) so you don't have to 
manually tag them.

Usage:
  python3 scripts/multiplayer_goldfish.py <deck_file> [--sims N] [--turns N] [--tapped F]
"""

import os, random, re, sys, time, json, argparse, urllib.request, urllib.parse
from pathlib import Path
from dataclasses import dataclass, field
from collections import defaultdict
from typing import List, Optional

# --- Configuration & Constants ---
CACHE_FILE = Path('cache') / 'scryfall_cards.json' # Stores card data so we don't spam the API
SCRYFALL_BASE = 'https://api.scryfall.com/cards/named'
API_DELAY = 0.5    # Scryfall asks for no more than 2-10 requests per second
CARD_CACHE_TTL = 365 * 24 * 3600   # Cache cards for 1 year (Oracle text rarely changes)

HELLKITE = 'Hellkite Courser'   # A specific card that needs special logic to "cheat" the commander


# ---------------------------------------------------------------------------
# Card Data Structure
# ---------------------------------------------------------------------------

@dataclass
class CardData:
    """
    This is a 'blueprint' for a card. Instead of just a name, we store 
    specific attributes the simulator needs to calculate mana and timing.
    If you want the simulator to track a new mechanic (like 'Ward' or 'Stax'),
    you would start by adding a field here.
    """
    name: str
    cmc: int = 0
    pips: dict = field(default_factory=dict)       # colored mana needs, e.g. {'R':1,'G':1}

    # Land logic
    is_land: bool = False
    land_produces: List[str] = field(default_factory=list)  # ['R','G'] or ['EXOTIC']
    land_tapped: bool = False
    land_amount: int = 1                            # Usually 1, but 2 for "Bounce Lands"
    is_pure_filter: bool = False                    # True for Odyssey-style filter lands requiring {1} to activate

    # Mana permanent logic (Mana Dorks, Mana Rocks, Enchantments like Wild Growth)
    is_mana_perm: bool = False
    perm_produces: List[str] = field(default_factory=list)
    perm_amount: int = 1
    perm_needs_untap: bool = False                  # True for creatures (summoning sickness)
    perm_reducer: bool = False                      # Does it make spells cheaper (e.g. Goblin Anarchomancer)
    perm_is_filter: bool = False                    # True for Signet-style filter rocks requiring {1} to activate

    # Creature info (Used for scaling cards like Priest of Titania)
    is_creature: bool = False                       
    is_titania: bool = False                        # Taps for G per Elf
    is_marwyn_card: bool = False                    # Taps for G equal to power

    # Ramp logic (Spells that put lands into play from library)
    is_ramp: bool = False
    ramp_tapped: int = 0
    ramp_untapped: int = 0

    # Burst mana logic (One-time mana like Seething Song or Mana Geyser)
    is_burst: bool = False
    burst_produces: List[str] = field(default_factory=list)
    burst_amount: int = 0
    burst_opp_tapped: bool = False                  # Scales with opponent lands (Mana Geyser)

    # Modal Double-Faced Cards (MDFCs)
    is_mdfc_land: bool = False                      # Can be played as a land if needed
    mdfc_produces: List[str] = field(default_factory=list)
    mdfc_tapped: bool = False

    # Enabler and Payoff logic
    is_enabler: bool = False                        # Low CMC draw, tutor, filter, or key engine setup
    is_payoff: bool = False                         # High CMC or win-condition payoff

    # Transform / flip DFCs where the back is a non-land face
    # (e.g. Bruce Banner // The Incredible Hulk). The cheap front is what the sim
    # casts by default, but the meaningful deployment is often the back face —
    # reached by hard-casting it or paying a flip/transform activation cost.
    is_flip_dfc: bool = False
    back_cost_str: str = ''                         # Back face mana cost, e.g. '{2}{R}{R}{G}{G}'
    flip_cost_str: str = ''                         # Activation cost to transform from the front, if any


# ---------------------------------------------------------------------------
# Scryfall API + Local Caching
# ---------------------------------------------------------------------------

_cache: dict = {}

def _load_cache():
    """Reads the local JSON cache into memory at the start of the script."""
    global _cache
    if CACHE_FILE.exists():
        try:
            _cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            _cache = {}

def _save_cache():
    """Writes the current memory cache to the JSON file to save API results."""
    try:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(_cache, indent=2), encoding="utf-8")
    except Exception:
        pass

def _fetch_scryfall(name: str) -> Optional[dict]:
    """
    Actually makes the network call to Scryfall. 
    It uses a custom User-Agent as requested by Scryfall's API rules.
    """
    url = SCRYFALL_BASE + '?exact=' + urllib.parse.quote(name)
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'MTGGoldfishSim/2.0',
            'Accept': 'application/json',
        })
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception:
        return None

def get_scryfall(name: str) -> Optional[dict]:
    """
    The main entry point for getting card data. 
    It checks the cache first. If missing or old, it calls the API.
    """
    key = name.lower()
    entry = _cache.get(key)
    # Check if we have it and if it's not expired
    if entry and (time.time() - entry.get('cached_at', 0)) < CARD_CACHE_TTL:
        return entry['data']
    
    # Respect API rate limits
    time.sleep(API_DELAY)
    data = _fetch_scryfall(name)
    
    # Update cache
    _cache[key] = {'data': data, 'cached_at': time.time()}
    _save_cache()
    return data


# ---------------------------------------------------------------------------
# Text Parsing Helpers (The Regex Engine)
# ---------------------------------------------------------------------------

def parse_mana_cost(cost_str: str):
    """
    Turns a string like '{2}{R}{G}' into (CMC: 4, Pips: {'R':1, 'G':1}).
    This helps the simulator know if we have the right COLORS to cast a spell.
    """
    if not cost_str:
        return 0, {}
    pips = {}
    cmc = 0
    # Find everything inside curly braces {}
    for tok in re.findall(r'\{([^}]+)\}', cost_str):
        if tok.isdigit():
            cmc += int(tok)
        elif tok in 'RGWUBC':
            pips[tok] = pips.get(tok, 0) + 1
            cmc += 1
        elif '/' in tok: # Handle hybrid mana like {G/P} or {B/G}
            c = tok[0]
            if c in 'RGWUBC':
                pips[c] = pips.get(c, 0) + 1
                cmc += 1
    return cmc, pips


def _parse_mana_production(oracle: str):
    """
    Reads the 'Oracle Text' (card rules) to figure out if it produces mana.
    It looks for phrases like '{T}: Add {G}' or 'Add one mana of any color'.
    """
    # Special Check: Mana Geyser (scales with opponents)
    if re.search(r'[Aa]dd \{[RGWUBC]\}.*for each tapped land your opponents', oracle):
        m = re.search(r'[Aa]dd \{([RGWUBC])\}', oracle)
        return ([m.group(1)] if m else ['R']), 0, True

    # Split text into sentences and check each one
    for sentence in re.split(r'(?<=[.!])\s', oracle):
        if not re.search(r'\bAdd\b', sentence, re.I):
            continue
        
        # Avoid false positives like "Add a +1/+1 counter"
        if re.search(r'add a |add an? |\badd \+', sentence, re.I):
            if not re.search(r'add.*\{[RGWUBC]\}|add.*mana', sentence, re.I):
                continue

        # "Add one mana of any color"
        if re.search(r'one mana of any color', sentence, re.I):
            return ['R', 'G', 'W', 'U', 'B'], 1, False

        # "Add {R} or {G}" — choice between colors
        choice_m = re.search(r'[Aa]dd \{([RGWUBC])\} or \{([RGWUBC])\}', sentence)
        if choice_m:
            return [choice_m.group(1), choice_m.group(2)], 1, False

        # "Add {G}{G}{G}" — multiple of same or different colors
        multi_m = re.search(r'[Aa]dd ((?:\{[RGWUBCS]\})+)', sentence)
        if multi_m:
            tokens = re.findall(r'\{([RGWUBC])\}', multi_m.group(1))
            snow   = re.findall(r'\{S\}', multi_m.group(1)) # Snow mana counts as Colorless
            colors = tokens + (['C'] * len(snow))
            if colors:
                return colors, len(colors), False

    return [], 0, False


def _parse_ramp(oracle: str):
    """
    Checks if a card is a 'Ramp' spell (Cultivate, Rampant Growth, etc.).
    Returns (how many enter tapped, how many enter untapped).
    """
    has_search = re.search(r'search your library', oracle, re.I)
    has_put    = re.search(r'put.*land.*onto the battlefield|put.*onto the battlefield.*land', oracle, re.I)
    if not has_search and not has_put:
        return 0, 0

    # Determine quantity (default 1)
    count = 1
    if re.search(r'up to two|two basic land|two land', oracle, re.I):
        count = 2
    elif re.search(r'up to three|three basic land', oracle, re.I):
        count = 3

    # Determine if they enter tapped
    if re.search(r'onto the battlefield tapped', oracle, re.I):
        return count, 0
    elif re.search(r'onto the battlefield', oracle, re.I):
        return 0, count
    
    return count, 0   # Default to tapped if unspecified


# ---------------------------------------------------------------------------
# Card Classification (The "Brain")
# ---------------------------------------------------------------------------

def classify_card(name: str) -> CardData:
    """
    This is the core logic that transforms a Scryfall JSON response into 
    our internal CardData object. It uses the parsing helpers above.
    """
    card = CardData(name=name)
    data = get_scryfall(name)

    if not data or data.get('object') == 'error':
        return card   # If we can't find it, treat it as a dead card

    faces     = data.get('card_faces')
    oracle    = data.get('oracle_text', '')
    type_line = data.get('type_line', '')
    mana_cost = data.get('mana_cost', '')

    # Handle Double-Faced Cards (Transforms or MDFCs)
    if faces:
        face0 = faces[0]
        face1 = faces[1] if len(faces) > 1 else {}
        oracle    = face0.get('oracle_text', '')
        type_line = face0.get('type_line', '')
        mana_cost = face0.get('mana_cost', '') or mana_cost

        # MDFC Logic: Check if the back face is a Land (like Glasspool Mimic)
        if 'Land' in face1.get('type_line', '') and 'Land' not in type_line:
            card.is_mdfc_land = True
            land_oracle = face1.get('oracle_text', '')
            prod = data.get('produced_mana', [])
            card.mdfc_produces = prod if prod else ['C']
            card.mdfc_tapped   = bool(re.search(r'enters.*tapped', land_oracle, re.I))
            card.cmc, card.pips = parse_mana_cost(mana_cost)
            
            # Check if the front face is ALSO a ramp spell (uncommon but possible)
            rt, ru = _parse_ramp(oracle)
            if rt + ru > 0:
                card.is_ramp = True
                card.ramp_tapped   = rt
                card.ramp_untapped = ru
            return card

        # Transform DFC with a non-land back face (e.g. Bruce Banner // The Incredible Hulk).
        # Record the back face's cost and any "{cost}: Transform" flip cost so the sim / its
        # caller can optionally measure the back-face deployment instead of the cheap front.
        back_cost = face1.get('mana_cost', '')
        if back_cost and 'Land' not in face1.get('type_line', ''):
            card.is_flip_dfc = True
            card.back_cost_str = back_cost
            m = re.search(r'(\{[^:]+\})\s*:\s*Transform', oracle)
            if m:
                card.flip_cost_str = m.group(1).strip()

    # Standard card processing
    card.cmc, card.pips = parse_mana_cost(mana_cost)
    card.is_creature = 'Creature' in type_line

    # Special handling for cards with dynamic mana scaling
    if name == 'Priest of Titania':
        card.is_titania = True
    elif name == 'Marwyn, the Nurturer':
        card.is_marwyn_card = True
    elif name == 'Everflowing Chalice':
        card.cmc = 4
        card.is_mana_perm = True
        card.perm_amount = 2
        card.perm_produces = ['C']
        return card

    # --- Land Classification ---
    if 'Land' in type_line:
        card.is_land = True
        prod = data.get('produced_mana', [])
        card.land_produces = prod if prod else ['C']

        # Special Case: Exotic Orchard (needs opponent info)
        if name == 'Exotic Orchard' or re.search(
                r'could produce.*opponents|opponents.*could produce', oracle, re.I):
            card.land_produces = ['EXOTIC']

        # Special Case: Fetch lands (e.g. Scalding Tarn, Flooded Strand, Prismatic Vista, etc.)
        if re.search(r'search your library for.*land', oracle, re.I):
            fetched = []
            if re.search(r'Plains', oracle, re.I):   fetched.append('W')
            if re.search(r'Island', oracle, re.I):   fetched.append('U')
            if re.search(r'Swamp', oracle, re.I):    fetched.append('B')
            if re.search(r'Mountain', oracle, re.I): fetched.append('R')
            if re.search(r'Forest', oracle, re.I):   fetched.append('G')
            if re.search(r'basic land', oracle, re.I):
                fetched.extend(['W', 'U', 'B', 'R', 'G'])
            if fetched:
                card.land_produces = list(dict.fromkeys(fetched))

        card.land_tapped = bool(re.search(
            r'enters the battlefield tapped|enters tapped', oracle, re.I))

        # Check for filter lands vs true 2-mana producing lands (e.g. Ravnica bounce lands)
        is_filter = bool(re.search(r'\{[0-9CWUBRG/]+\},\s*\{T\}:', oracle))
        has_tap_add = bool(re.search(r'(?:^|\n)\{T\}:\s*[Aa]dd', oracle))
        if is_filter and not has_tap_add:
            card.is_pure_filter = True
            card.land_amount = 1
        elif not is_filter and not re.search(r'sacrifice', oracle, re.I) and re.search(r'(?:^|\n)\{T\}:\s*[Aa]dd\s*\{[RGWUBC]\}\{[RGWUBC]\}', oracle):
            card.land_amount = 2

        return card

    # --- Mana Permanent (Dorks/Rocks) Classification ---
    colors, amount, is_opp = _parse_mana_production(oracle)
    if colors and amount >= 0:
        if is_opp:
            # Mana Geyser style (one-time burst)
            card.is_burst = True
            card.burst_produces  = colors
            card.burst_opp_tapped = True
        elif amount > 0:
            card.is_mana_perm    = True
            card.perm_produces   = colors
            card.perm_amount     = amount
            # Check for filter rocks (e.g. Ravnica Signets: {1}, {T}: Add {R}{W})
            if re.search(r'\{[0-9CWUBRG/]+\},\s*\{T\}:\s*[Aa]dd', oracle):
                card.perm_is_filter = True
                card.perm_amount = 1  # Filter rocks net 1 mana, NOT 2!
            # Creatures have summoning sickness
            card.perm_needs_untap = 'Creature' in type_line
            # Check for cost reducers
            if re.search(r'costs? \{1\} less|the first.*spell.*costs? \{1\} less', oracle, re.I):
                card.perm_reducer = True
        return card

    # --- Burst Mana Spell (Rituals) Classification ---
    if 'Instant' in type_line or 'Sorcery' in type_line:
        m = re.search(r'[Aa]dd ((?:\{[RGWUBC]\}){2,})', oracle)
        if m:
            tokens = re.findall(r'\{([RGWUBC])\}', m.group(1))
            if tokens:
                card.is_burst      = True
                card.burst_produces = tokens
                card.burst_amount  = len(tokens)
                return card

    # --- Ramp Spell Classification ---
    rt, ru = _parse_ramp(oracle)
    if rt + ru > 0:
        card.is_ramp       = True
        card.ramp_tapped   = rt
        card.ramp_untapped = ru
        return card

    # --- Enabler & Payoff Classification ---
    if not card.is_land and not card.is_mdfc_land and not card.is_mana_perm and not card.is_ramp and not card.is_burst:
        is_draw_or_tutor = bool(re.search(
            r'draw|search your library|look at the top|scry|surveil|exile.*top.*play|return.*from your graveyard',
            oracle, re.I))
        if card.cmc <= 3 and is_draw_or_tutor:
            card.is_enabler = True
        elif card.cmc >= 4:
            card.is_payoff = True
        elif card.cmc <= 3:
            if re.search(r'whenever|sacrific|token|counter|damage|cost.*less|pinger|target', oracle, re.I):
                card.is_enabler = True

    return card


# ---------------------------------------------------------------------------
# Player State Tracking
# ---------------------------------------------------------------------------

class Player:
    """
    Maintains the state of a single player in the pod.
    Handles mulligans, library, hand, and battlefield.
    """
    def __init__(self, pid: int, deck: List[CardData], commander: CardData):
        self.pid = pid
        lib = deck[:]
        random.shuffle(lib)

        # --- Smart Synergy-Aware Mulligan Logic ---
        def _land_count(hand):
            return sum(1 for c in hand if c.is_land or c.is_mdfc_land)

        def _ramp_count(hand):
            return sum(1 for c in hand if c.is_ramp or c.is_mana_perm or c.is_burst)

        def _enabler_count(hand):
            return sum(1 for c in hand if c.is_enabler)

        def _payoff_count(hand):
            return sum(1 for c in hand if c.is_payoff)

        hand = [lib.pop(0) for _ in range(7)]
        mull_count = 0
        quality = "Silver"

        while mull_count < 4:
            lc = _land_count(hand)
            rc = _ramp_count(hand)
            ec = _enabler_count(hand)
            pc = _payoff_count(hand)

            # Detect Synergy Trap: 3+ lands, 0 ramp, 0 enablers, and 3+ expensive payoffs
            is_trap = (lc >= 3 and rc == 0 and ec == 0 and pc >= 3)

            if 2 <= lc <= 5 and not is_trap:
                if 2 <= lc <= 4 and rc >= 1 and ec >= 1:
                    quality = "Gold"
                else:
                    quality = "Silver"
                break

            lib2 = hand + lib
            random.shuffle(lib2)
            mull_count += 1
            new_size = 7 if mull_count == 1 else max(1, 7 - (mull_count - 1))
            hand = [lib2.pop(0) for _ in range(new_size)]
            lib = lib2

        if mull_count > 0 and quality != "Gold":
            quality = "Desperation" if len(hand) <= 5 else "Silver"

        self.mulligan_count = mull_count
        self.starting_hand_size = len(hand)
        self.hand_quality = quality
        self.hand = hand
        self.kept_hand = [c.name for c in hand]
        self.library: List[CardData] = lib
        self.lands: List[CardData] = []
        self.mana_perms: List[tuple] = []   # Format: (CardData, turn_it_becomes_ready)
        self.reducer_active = False         # Tracks if a cost reducer is on board
        self.turn_log: List[str] = []       # For the verbose output
        self.mana_per_turn: List[int] = []
        
        # Commander zone - always available
        self.commander: CardData = commander
        self.commander_tax: int = 0          
        self.commander_cast_turn: Optional[int] = None
        self.hellkite_cast_turn: Optional[int] = None
        
        # Engine Readiness & Synergy Tracking
        self.enablers_cast: int = 0
        self.cards_drawn: int = 0
        self.engine_readiness_turn: Optional[int] = None

        # Scaling creature tracking
        self.creature_count: int = 0         
        self.marwyn_cast_turn: Optional[int] = None
        self.creatures_after_marwyn: int = 0  

    def draw(self):
        """Draws one card from library to hand."""
        if self.library:
            self.hand.append(self.library.pop(0))
            self.cards_drawn += 1


# ---------------------------------------------------------------------------
# Mana Calculation Engine
# ---------------------------------------------------------------------------

def exotic_colors(opponents: List[Player]) -> List[str]:
    """Determines what colors Exotic Orchard can produce based on opponents' lands."""
    colors = set()
    for opp in opponents:
        for land in opp.lands:
            for c in land.land_produces:
                if c not in ('C', 'EXOTIC'):
                    colors.add(c)
    return list(colors)


def mana_geyser_val(opponents: List[Player], frac: float) -> int:
    """Estimates how much mana 'Mana Geyser' produces based on total opponent lands."""
    # We multiply by 'frac' because not all opponent lands are tapped every turn.
    return int(sum(len(o.lands) for o in opponents) * frac)


def compute_mana(player: Player, turn: int, opponents: List[Player], frac: float):
    """
    Calculates total mana available this turn.
    Returns (total_mana, r, g, w, u, b).
    """
    total = r = g = w = u = b = 0

    # 1. Process Lands
    has_other_mana = (len(player.lands) > 1 or
                      any(turn >= ready for (cd, ready) in player.mana_perms))
    for land in player.lands:
        if land.is_pure_filter and not has_other_mana:
            continue
        amt      = land.land_amount
        produces = land.land_produces
        if 'EXOTIC' in produces:
            ec = exotic_colors(opponents)
            if ec:
                total += amt
                if 'R' in ec: r += amt
                if 'G' in ec: g += amt
                if 'W' in ec: w += amt
                if 'U' in ec: u += amt
                if 'B' in ec: b += amt
        else:
            total += amt
            if 'R' in produces: r += amt
            if 'G' in produces: g += amt
            if 'W' in produces: w += amt
            if 'U' in produces: u += amt
            if 'B' in produces: b += amt

    # 2. Process Ready Permanents (Dorks/Rocks)
    for (cd, ready) in player.mana_perms:
        if turn < ready: # Check for summoning sickness or 'enters tapped' rocks
            continue

        if cd.is_titania:
            amt = player.creature_count # priest taps for elf count
        elif cd.is_marwyn_card:
            amt = 1 + player.creatures_after_marwyn # marwyn taps for power
        else:
            amt = cd.perm_amount

        total += amt
        if 'R' in cd.perm_produces: r += amt
        if 'G' in cd.perm_produces: g += amt
        if 'W' in cd.perm_produces: w += amt
        if 'U' in cd.perm_produces: u += amt
        if 'B' in cd.perm_produces: b += amt

    return total, r, g, w, u, b


def burst_bonus(player: Player, turn: int, opponents: List[Player], frac: float,
                base_total: int, base_r: int, base_g: int, base_w: int, base_u: int,
                base_b: int):
    """
    Checks hand for Rituals (Seething Song, etc.).
    Returns how much extra mana we get if we cast them right now.
    """
    bonus_t = bonus_r = bonus_g = bonus_w = bonus_u = bonus_b = 0
    for cd in player.hand:
        if not cd.is_burst:
            continue

        # Check if we have enough mana to cast the ritual itself
        cur_t = base_total + bonus_t
        cur_r = base_r + bonus_r
        cur_g = base_g + bonus_g
        cur_w = base_w + bonus_w
        cur_u = base_u + bonus_u
        cur_b = base_b + bonus_b
        if not _can_cast(cd, cur_t, cur_r, cur_g, cur_w, cur_u, cur_b, player.reducer_active):
            continue

        if cd.burst_opp_tapped: # Mana Geyser
            produced = mana_geyser_val(opponents, frac)
            net = produced - cd.cmc
            bonus_t += net
            bonus_r += produced
        else: # Standard rituals
            net = cd.burst_amount - cd.cmc
            bonus_t += net
            for c in cd.burst_produces:
                if c == 'R': bonus_r += 1
                elif c == 'G': bonus_g += 1
                elif c == 'W': bonus_w += 1
                elif c == 'U': bonus_u += 1
                elif c == 'B': bonus_b += 1

    return bonus_t, bonus_r, bonus_g, bonus_w, bonus_u, bonus_b


def get_card_pips_list(cd: CardData) -> List[str]:
    pips = []
    for c in 'RGWUBC':
        pips.extend([c] * cd.pips.get(c, 0))
    return pips


def get_card_mana_units(cd: CardData, amount: int, produces: List[str]) -> List[set]:
    """Converts a permanent's production into distinct mana units (each a set of valid colors)."""
    if not produces:
        return [{'C'}] * max(1, amount)
    if amount == 1:
        return [set(produces)]
    if len(produces) == amount:
        return [{c} for c in produces]
    return [set(produces) for _ in range(amount)]


def can_pay_and_consume(available_units: List[set], pips: List[str], generic_cost: int) -> tuple[bool, List[set]]:
    """
    Evaluates whether available mana units can satisfy the exact colored pips
    and generic cost of a spell, and consumes the mana units if successful.
    """
    total_cost = len(pips) + generic_cost
    if len(available_units) < total_cost:
        return False, available_units

    # Match colored pips first using backtracking constraint satisfaction
    def match_pips(pip_idx: int, used_indices: set) -> tuple[bool, set]:
        if pip_idx == len(pips):
            return True, used_indices
        req = pips[pip_idx]
        for i, unit in enumerate(available_units):
            if i not in used_indices:
                if req in unit or 'ANY' in unit:
                    ok, res_used = match_pips(pip_idx + 1, used_indices | {i})
                    if ok:
                        return True, res_used
        return False, set()

    ok, used = match_pips(0, set())
    if not ok:
        return False, available_units

    remaining_indices = [i for i in range(len(available_units)) if i not in used]
    if len(remaining_indices) < generic_cost:
        return False, available_units

    # Sort generic mana consumption so least flexible mana is spent first (e.g. {C} before multi-color)
    def flexibility(idx):
        u = available_units[idx]
        if u == {'C'}: return 0
        return len(u)

    remaining_indices.sort(key=flexibility)
    consumed = used | set(remaining_indices[:generic_cost])
    return True, [u for i, u in enumerate(available_units) if i not in consumed]


def _can_cast(cd: CardData, total: int, r: int, g: int, w: int, u: int, b: int,
              reducer: bool) -> bool:
    """
    The 'Is it Legal?' check.
    Compares card CMC and Pips against available mana.
    """
    cost = max(0, cd.cmc - (1 if reducer else 0))
    if total < cost:
        return False
    if cd.pips.get('R', 0) > r:
        return False
    if cd.pips.get('G', 0) > g:
        return False
    if cd.pips.get('W', 0) > w:
        return False
    if cd.pips.get('U', 0) > u:
        return False
    if cd.pips.get('B', 0) > b:
        return False
    return True


# ---------------------------------------------------------------------------
# Turn Logic Engine (The "Player AI")
# ---------------------------------------------------------------------------

def simulate_turn(player: Player, turn: int, opponents: List[Player],
                  frac: float) -> str:
    """
    Executes a single turn for a player using strict mana consumption tracking:
    1. Draw -> 2. Play Land -> 3. Cast Mana Permanents -> 4. Cast Ramp Spells ->
    5. Hellkite Tech -> 6. Cast Commander -> 7. Spend Remaining Mana
    """
    log = []

    player.draw() 

    # --- 1. Play a Land ---
    # Prioritize: Untapped Duals > Untapped Singles > Tapped Lands
    def land_score(cd: CardData) -> int:
        dual    = sum(1 for c in cd.land_produces if c in 'RGWUB') >= 2
        tapped  = cd.land_tapped
        if dual and not tapped: return 3
        if not tapped:          return 2
        return 1

    land_candidates = [(i, c) for i, c in enumerate(player.hand) if c.is_land]
    mdfc_candidates = [(i, c) for i, c in enumerate(player.hand)
                       if c.is_mdfc_land and not c.is_land]
    
    just_played_land = None
    just_played_tapped = False

    if land_candidates:
        land_candidates.sort(key=lambda x: land_score(x[1]), reverse=True)
        idx, chosen = land_candidates[0]
        player.hand.pop(idx)
        player.lands.append(chosen)
        just_played_land = chosen
        just_played_tapped = chosen.land_tapped
        note = ' (tapped)' if chosen.land_tapped else ''
        log.append(f"Land: {chosen.name}{note}")
    elif mdfc_candidates: # Play MDFC as land if no real lands available
        idx, chosen = mdfc_candidates[0]
        proxy = CardData(name=f"{chosen.name} [land]", is_land=True,
                         land_produces=chosen.mdfc_produces,
                         land_tapped=chosen.mdfc_tapped)
        player.hand.pop(idx)
        player.lands.append(proxy)
        just_played_land = proxy
        just_played_tapped = proxy.land_tapped
        log.append(f"Land: {chosen.name} (back face)")

    # --- Build Available Mana Units for this Turn ---
    available_units: List[set] = []
    pure_filter_lands = []
    for land in player.lands:
        if land is just_played_land and just_played_tapped:
            continue
        if land.is_pure_filter:
            pure_filter_lands.append(land)
            continue
        prods = land.land_produces
        if 'EXOTIC' in prods:
            ec = exotic_colors(opponents)
            prods = ec if ec else ['C']
        available_units.extend(get_card_mana_units(land, land.land_amount, prods))

    for (cd, ready) in player.mana_perms:
        if turn < ready:
            continue
        if cd.perm_is_filter:
            continue  # Handled below via filtering
        if cd.is_titania:
            amt = player.creature_count
            prods = ['G']
        elif cd.is_marwyn_card:
            amt = 1 + player.creatures_after_marwyn
            prods = ['G']
        else:
            amt = cd.perm_amount
            prods = cd.perm_produces
        available_units.extend(get_card_mana_units(cd, amt, prods))

    # Activate pure filter lands (e.g. Odyssey filters) if other mana sources are available
    for fl in pure_filter_lands:
        if available_units:
            available_units.pop(0)
            available_units.extend([{c} for c in fl.land_produces])

    # Activate filter mana perms (e.g. Signets) if other mana sources are available
    for (cd, ready) in player.mana_perms:
        if turn >= ready and cd.perm_is_filter:
            if available_units:
                available_units.pop(0)
                available_units.extend([{c} for c in cd.perm_produces])

    # --- 2. Cast Mana Permanents (Rocks / Dorks) ---
    changed = True
    while changed:
        changed = False
        for i, cd in enumerate(player.hand):
            if not cd.is_mana_perm:
                continue
            pips = get_card_pips_list(cd)
            generic = max(0, cd.cmc - (1 if player.reducer_active else 0) - len(pips))
            can_cast, remaining = can_pay_and_consume(available_units, pips, generic)
            if can_cast:
                player.hand.pop(i)
                available_units = remaining
                ready = turn + (1 if cd.perm_needs_untap else 0)
                player.mana_perms.append((cd, ready))

                # If the permanent enters untapped (e.g. Sol Ring, Signets), check if it can produce mana immediately
                if ready <= turn:
                    if cd.perm_is_filter:
                        # Signets require 1 mana to activate!
                        if available_units:
                            available_units.pop(0)
                            available_units.extend([{c} for c in cd.perm_produces])
                    else:
                        available_units.extend(get_card_mana_units(cd, cd.perm_amount, cd.perm_produces))

                if cd.perm_reducer:
                    player.reducer_active = True
                if cd.perm_needs_untap:
                    player.creature_count += 1
                    if cd.is_marwyn_card:
                        player.marwyn_cast_turn = turn
                    elif player.marwyn_cast_turn is not None:
                        player.creatures_after_marwyn += 1
                log.append(f"Cast: {cd.name}")
                changed = True
                break

    # --- 3. Cast Ramp Spells ---
    changed = True
    while changed:
        changed = False
        for i, cd in enumerate(player.hand):
            if not cd.is_ramp:
                continue
            pips = get_card_pips_list(cd)
            generic = max(0, cd.cmc - (1 if player.reducer_active else 0) - len(pips))
            can_cast, remaining = can_pay_and_consume(available_units, pips, generic)
            if can_cast:
                player.hand.pop(i)
                available_units = remaining
                for _ in range(cd.ramp_untapped):
                    player.lands.append(CardData(name='Forest(ramp)', is_land=True, land_produces=['G']))
                    available_units.append({'G'})
                for _ in range(cd.ramp_tapped):
                    player.lands.append(CardData(name='Forest(ramp,tapped)', is_land=True,
                                                 land_produces=['G'], land_tapped=True))
                extra = cd.ramp_tapped + cd.ramp_untapped
                log.append(f"Cast: {cd.name} (+{extra} land)")
                changed = True
                break

    # --- 4. Hellkite Courser Tech ---
    cmd_name = player.commander.name
    if player.commander_cast_turn is None and player.hellkite_cast_turn is None:
        hk = next((cd for cd in player.hand if cd.name == HELLKITE), None)
        if hk:
            pips = get_card_pips_list(hk)
            generic = max(0, hk.cmc - (1 if player.reducer_active else 0) - len(pips))
            can_cast, remaining = can_pay_and_consume(available_units, pips, generic)
            if can_cast:
                player.hand.remove(hk)
                available_units = remaining
                player.hellkite_cast_turn = turn
                log.append(f"** CAST Hellkite Courser T{turn} -> {cmd_name} enters T{turn+1} **")

    if player.hellkite_cast_turn == turn - 1 and player.commander_cast_turn is None:
        player.commander_cast_turn = turn
        log.append(f"** {cmd_name} ENTERS via Hellkite T{turn} **")

    # --- 5. Cast Commander ---
    if player.commander_cast_turn is None:
        cmd = player.commander
        taxed_cmc = cmd.cmc + player.commander_tax
        pips = get_card_pips_list(cmd)
        generic = max(0, taxed_cmc - (1 if player.reducer_active else 0) - len(pips))

        # Check rituals/burst mana if needed
        for i, cd in enumerate(player.hand):
            if not cd.is_burst:
                continue
            r_pips = get_card_pips_list(cd)
            r_gen = max(0, cd.cmc - (1 if player.reducer_active else 0) - len(r_pips))
            can_r, r_rem = can_pay_and_consume(available_units, r_pips, r_gen)
            if can_r:
                player.hand.pop(i)
                available_units = r_rem
                if cd.burst_opp_tapped:
                    produced = mana_geyser_val(opponents, frac)
                    available_units.extend([{'R'}] * produced)
                    log.append(f"Cast: {cd.name} (+{produced} R burst)")
                else:
                    available_units.extend([{c} for c in cd.burst_produces])
                    log.append(f"Cast: {cd.name} (+{cd.burst_amount} burst)")
                break

        can_cast, remaining = can_pay_and_consume(available_units, pips, generic)
        if can_cast:
            available_units = remaining
            player.commander_cast_turn = turn
            tax_note = f" (tax +{player.commander_tax})" if player.commander_tax else ""
            log.append(f"** CAST {cmd_name} T{turn}{tax_note} **")
            player.commander_tax += 2

    # --- 6. Spend remaining mana on generic spells ---
    changed = True
    while changed:
        changed = False
        for i, cd in enumerate(player.hand):
            if cd.is_land or cd.is_mana_perm or cd.is_ramp or cd.is_burst:
                continue
            if cd.name == HELLKITE or cd.cmc == 0:
                continue
            pips = get_card_pips_list(cd)
            generic = max(0, cd.cmc - (1 if player.reducer_active else 0) - len(pips))
            can_cast, remaining = can_pay_and_consume(available_units, pips, generic)
            if can_cast:
                player.hand.pop(i)
                available_units = remaining
                if cd.is_enabler:
                    player.enablers_cast += 1
                if cd.is_creature:
                    player.creature_count += 1
                    if player.marwyn_cast_turn is not None:
                        player.creatures_after_marwyn += 1
                log.append(f"Cast: {cd.name} (generic)")
                changed = True
                break

    # Record turn-end stats
    t, r, g, w, u, b = compute_mana(player, turn, opponents, frac)
    player.mana_per_turn.append(t)

    # Evaluate Engine Readiness (Commander deployed + Enabler/Draw velocity + Mana >= 5)
    if player.engine_readiness_turn is None:
        cmd_ready = (player.commander_cast_turn is not None and player.commander_cast_turn <= turn)
        has_velocity = (player.enablers_cast >= 1 or player.cards_drawn >= 3)
        if cmd_ready and has_velocity and t >= 5:
            player.engine_readiness_turn = turn

    return f"  T{turn:2d}: " + (" | ".join(log) if log else "(no plays)")


# ---------------------------------------------------------------------------
# Simulation Orchestration
# ---------------------------------------------------------------------------

def _run_one(deck_data: List[CardData], commander: CardData, num_turns: int,
             frac: float, verbose: bool) -> List[Player]:
    """Runs one full 4-player game simulation."""
    players = [Player(i + 1, deck_data, commander) for i in range(4)]
    for turn in range(1, num_turns + 1):
        for i, player in enumerate(players):
            # Pass other players as 'opponents' for Exotic Orchard/Mana Geyser logic
            opps = [p for j, p in enumerate(players) if j != i]
            entry = simulate_turn(player, turn, opps, frac)
            player.turn_log.append(entry)

    if verbose:
        for player in players:
            print(f"{'-'*68}\nPLAYER {player.pid}\n{'-'*68}")
            for entry in player.turn_log:
                print(entry)
            ct = f"T{player.commander_cast_turn}" if player.commander_cast_turn else "NOT CAST"
            print(f"  -> {commander.name}: {ct}  |  Creatures cast: {player.creature_count}\n")

    return players


def diagnose_player_stall(player: Player, commander: CardData, num_turns: int,
                          opponents: List[Player], frac: float) -> str:
    """Diagnoses why a player failed to cast or was severely delayed in casting their commander."""
    if player.commander_cast_turn is None:
        total_mana, r, g, w, u, b = compute_mana(player, num_turns, opponents, frac)
        total_lands = len(player.lands)
        total_perms = len([p for p in player.mana_perms if num_turns >= p[1]])

        # Check severe mana screw
        if total_lands <= 2:
            return f"Severe Mana Screw: Stuck on {total_lands} land{'s' if total_lands != 1 else ''} through Turn {num_turns}"
        elif total_mana < commander.cmc:
            return f"Mana Stalled: Controlled {total_lands} lands and {total_perms} rock(s) (total {total_mana} mana, needed {commander.cmc})"

        # Check color screw
        missing_pips = []
        color_counts = {'R': r, 'G': g, 'W': w, 'U': u, 'B': b}
        color_names = {'R': 'Red {R}', 'G': 'Green {G}', 'W': 'White {W}', 'U': 'Blue {U}', 'B': 'Black {B}'}
        for color, needed in commander.pips.items():
            if color_counts.get(color, 0) < needed:
                missing_pips.append(color_names.get(color, f"{{{color}}}"))
        if missing_pips:
            return f"Color Screwed: Reached {total_mana} mana across {total_lands} lands, but lacked {', '.join(missing_pips)} for {commander.name}"

        return f"Curve / Timing Stall: Reached {total_mana} mana across {total_lands} lands, but could not satisfy pip combination ({' '.join(f'{{{c}}}' for c in commander.pips)}) simultaneously"
    else:
        ct = player.commander_cast_turn
        return f"Late Deployment: Cast on Turn {ct} due to slow early mana acceleration or tapped lands"


BRACKET_TARGET_TURNS = {
    1: 10,
    2: 9,
    3: 7,
    4: 5,
    5: 2
}

BRACKET_NAMES = {
    1: "Bracket 1 (Exhibition)",
    2: "Bracket 2 (Battlecruiser)",
    3: "Bracket 3 (Clash)",
    4: "Bracket 4 (High-Power)",
    5: "Bracket 5 (Unlimited)"
}

def run_sims(deck_data: List[CardData], commander: CardData,
             num_sims: int, num_turns: int, frac: float, bracket: int = 3):
    """
    Runs many simulations and aggregates statistics, including:
    - Commander Cast Rate & Distribution
    - Mulligan / Opening Hand Quality (Gold, Silver, Desperation Keeps)
    - Bracket-Aware Engine Readiness Turn & Compliance Check
    """
    all_turns = []
    all_creature_counts = []
    all_hand_sizes = []
    all_hand_qualities = []
    all_readiness_turns = []
    last_players = []
    sim_records = []
    overall_fastest_p = None
    overall_fastest_sim = None
    overall_worst_p = None
    overall_worst_sim = None

    target_turn = BRACKET_TARGET_TURNS.get(bracket, 7)
    bracket_label = BRACKET_NAMES.get(bracket, f"Bracket {bracket}")

    print(f"\n{'='*68}\nRUNNING {num_sims} × 4-PLAYER SIMULATIONS")
    print(f"Commander: {commander.name} (CMC {commander.cmc})  |  Target: {bracket_label} (Target T{target_turn})\n{'='*68}\n")

    for sim in range(1, num_sims + 1):
        verbose = (num_sims == 1)
        players = _run_one(deck_data, commander, num_turns, frac, verbose)
        last_players = players

        sim_turns = [p.commander_cast_turn for p in players if p.commander_cast_turn]
        sim_creatures = [p.creature_count for p in players]

        for p in players:
            all_hand_sizes.append(p.starting_hand_size)
            all_hand_qualities.append(p.hand_quality)
            if p.engine_readiness_turn:
                all_readiness_turns.append(p.engine_readiness_turn)

        all_turns.extend(sim_turns)
        all_creature_counts.extend(sim_creatures)

        avg_cr = sum(sim_creatures) / len(sim_creatures)
        earliest = min(sim_turns) if sim_turns else None
        earliest_p = None
        if earliest is not None:
            for p in players:
                if p.commander_cast_turn == earliest:
                    earliest_p = p
                    break

        if earliest_p is not None:
            if overall_fastest_p is None or earliest_p.commander_cast_turn < overall_fastest_p.commander_cast_turn:
                overall_fastest_p = earliest_p
                overall_fastest_sim = sim

        # Identify missed / stalled players in this simulation
        missed_players = [p for p in players if p.commander_cast_turn is None]
        missed_p = missed_players[0] if missed_players else None
        missed_diag = None
        if missed_p:
            opps = [p for p in players if p != missed_p]
            missed_diag = diagnose_player_stall(missed_p, commander, num_turns, opps, frac)

        # Track worst-case deployment across all simulations
        for p in players:
            if p.commander_cast_turn is None:
                if overall_worst_p is None or overall_worst_p.commander_cast_turn is not None:
                    overall_worst_p = p
                    overall_worst_sim = sim
                elif len(p.lands) < len(overall_worst_p.lands):
                    overall_worst_p = p
                    overall_worst_sim = sim
            elif overall_worst_p is None:
                overall_worst_p = p
                overall_worst_sim = sim
            elif overall_worst_p.commander_cast_turn is not None and p.commander_cast_turn > overall_worst_p.commander_cast_turn:
                overall_worst_p = p
                overall_worst_sim = sim

        earliest_s = f"T{earliest}" if earliest else "-"
        sim_records.append({
            'sim': sim,
            'cast': len(sim_turns),
            'earliest': earliest,
            'turns': sim_turns,
            'avg_creatures': avg_cr,
            'earliest_seat': earliest_p.pid if earliest_p else None,
            'earliest_hand': earliest_p.kept_hand if earliest_p else [],
            'earliest_quality': earliest_p.hand_quality if earliest_p else None,
            'earliest_size': earliest_p.starting_hand_size if earliest_p else None,
            'earliest_line': [earliest_p.turn_log[t - 1].strip() for t in range(1, earliest_p.commander_cast_turn + 1) if t - 1 < len(earliest_p.turn_log)] if (earliest_p and earliest_p.commander_cast_turn) else [],
            'missed_seat': missed_p.pid if missed_p else None,
            'missed_diag': missed_diag,
            'missed_hand': missed_p.kept_hand if missed_p else [],
        })

        if earliest_p:
            line_parts = [earliest_p.turn_log[t - 1].strip() for t in range(1, earliest_p.commander_cast_turn + 1) if t - 1 < len(earliest_p.turn_log)]
            line_str = " -> ".join(line_parts)
            hand_str = ", ".join(earliest_p.kept_hand)
            print(f"  Sim {sim:2d}: Commander cast {len(sim_turns)}/4  |  "
                  f"Earliest: {earliest_s:4s} (Seat {earliest_p.pid}, {earliest_p.hand_quality} Keep)  |  "
                  f"Turns: {sim_turns or ['none']}  |  Avg creatures: {avg_cr:.1f}")
            print(f"         Hand: [{hand_str}]")
            print(f"         Line: {line_str}")
            if missed_p:
                print(f"         Missed (Seat {missed_p.pid}): {missed_diag}")
        else:
            print(f"  Sim {sim:2d}: Commander cast 0/4  |  "
                  f"Earliest: -     |  Turns: ['none']  |  "
                  f"Avg creatures: {avg_cr:.1f}")
            if missed_p:
                print(f"         Missed (Seat {missed_p.pid}): {missed_diag}")

    # --- Print Aggregate Stats ---
    total_slots = num_sims * 4
    buckets = defaultdict(int)
    for t in all_turns: buckets[t] += 1
    agg_avg_cr = (sum(all_creature_counts) / len(all_creature_counts)) if all_creature_counts else None

    # Mulligan & Hand Quality Metrics
    gold_keeps = sum(1 for q in all_hand_qualities if q == "Gold")
    silver_keeps = sum(1 for q in all_hand_qualities if q == "Silver")
    desp_keeps = sum(1 for q in all_hand_qualities if q == "Desperation")
    avg_hand_size = (sum(all_hand_sizes) / len(all_hand_sizes)) if all_hand_sizes else 7.0

    if overall_fastest_p:
        print(f"\n{'-'*68}\nFASTEST COMMANDER DEPLOYMENT SHOWCASE (Sim {overall_fastest_sim}, Seat {overall_fastest_p.pid})\n{'-'*68}")
        print(f"  Cast Turn:     Turn {overall_fastest_p.commander_cast_turn} ({overall_fastest_p.hand_quality} Keep, {overall_fastest_p.starting_hand_size} cards)")
        print(f"  Opening Hand:  {', '.join(overall_fastest_p.kept_hand)}")
        print("  Deployment Sequence:")
        for t in range(1, overall_fastest_p.commander_cast_turn + 1):
            if t - 1 < len(overall_fastest_p.turn_log):
                print(f"    {overall_fastest_p.turn_log[t - 1].strip()}")

    worst_diag = ""
    if overall_worst_p:
        opps = [p for p in last_players if p != overall_worst_p]
        worst_diag = diagnose_player_stall(overall_worst_p, commander, num_turns, opps, frac)
        status_str = f"FAILED TO CAST (through Turn {num_turns})" if overall_worst_p.commander_cast_turn is None else f"Turn {overall_worst_p.commander_cast_turn} (Late Deployment)"
        print(f"\n{'-'*68}\nWORST-CASE COMMANDER DEPLOYMENT SHOWCASE (Sim {overall_worst_sim}, Seat {overall_worst_p.pid})\n{'-'*68}")
        print(f"  Status:        {status_str}")
        print(f"  Mulligan:      {overall_worst_p.hand_quality} Keep ({overall_worst_p.starting_hand_size} cards)")
        print(f"  Diagnostic:    {worst_diag}")
        print(f"  Opening Hand:  {', '.join(overall_worst_p.kept_hand)}")
        print("  Turn-by-Turn Play Sequence:")
        for entry in overall_worst_p.turn_log:
            print(f"    {entry.strip()}")

    print(f"\n{'-'*68}\nAGGREGATE DEPLOYMENT & MULLIGAN PROFILE\n{'-'*68}")
    print(f"  Commander cast rate: {len(all_turns)}/{total_slots} ({len(all_turns)/total_slots*100:.0f}%)")

    if all_turns:
        print(f"  Commander Cast Range: T{min(all_turns)} - T{max(all_turns)}")
        print(f"  Commander Cast Avg:   T{sum(all_turns)/len(all_turns):.1f}")
        print("  Commander Cast Distribution:")
        for t in sorted(buckets):
            print(f"    T{t:2d}: {'#' * buckets[t]} ({buckets[t]})")

    print(f"\n  Opening Hand Quality Breakdown ({total_slots} hands evaluated):")
    print(f"    Gold Keep (Mana + Ramp + Enabler):   {gold_keeps}/{total_slots} ({gold_keeps/total_slots*100:.0f}%)")
    print(f"    Silver Keep (Mana + Curve):          {silver_keeps}/{total_slots} ({silver_keeps/total_slots*100:.0f}%)")
    print(f"    Desperation Keep (Mulligan to <=5):   {desp_keeps}/{total_slots} ({desp_keeps/total_slots*100:.0f}%)")
    print(f"    Average Starting Hand Size:          {avg_hand_size:.2f} cards")

    # Engine Readiness & Bracket Compliance Metrics
    readiness_buckets = defaultdict(int)
    for rt in all_readiness_turns: readiness_buckets[rt] += 1
    on_target_count = sum(1 for rt in all_readiness_turns if rt <= target_turn)
    readiness_rate = (on_target_count / total_slots * 100) if total_slots else 0.0
    avg_readiness = (sum(all_readiness_turns) / len(all_readiness_turns)) if all_readiness_turns else None

    print(f"\n{'-'*68}\nBRACKET READINESS ({bracket_label} — Target T{target_turn})\n{'-'*68}")
    print(f"  Target Window Readiness Rate (T<={target_turn}): {on_target_count}/{total_slots} ({readiness_rate:.0f}%)")
    if all_readiness_turns:
        print(f"  Engine Readiness Avg:  T{avg_readiness:.1f}")
        print("  Engine Readiness Distribution:")
        for t in sorted(readiness_buckets):
            print(f"    T{t:2d}: {'#' * readiness_buckets[t]} ({readiness_buckets[t]})")

    # Bracket Engine Windows (min_expected_setup, max_expected_setup, win_target)
    # A synergy engine setup on T4-T6 is the EXPECTED precursor to a Turn 7+ win in Bracket 3!
    BRACKET_ENGINE_WINDOWS = {
        1: (6.0, 9.0, 10),
        2: (5.0, 8.0, 9),
        3: (3.5, 6.5, 7),
        4: (2.0, 4.5, 5),
        5: (1.0, 2.5, 2),
    }
    min_setup, max_setup, win_target = BRACKET_ENGINE_WINDOWS.get(bracket, (3.5, 6.5, 7))

    compliance_status = "PASS"
    readiness_str = f"Turn {avg_readiness:.1f}" if avg_readiness is not None else f"Turn {target_turn}"
    compliance_msg = (f"Deck deploys its engine around {readiness_str}, perfectly positioned to execute "
                      f"and threaten a win on {bracket_label}'s target (Turn {win_target}+).")

    if avg_readiness and avg_readiness < min_setup:
        compliance_status = "WARNING (Hyper-Fast Engine)"
        compliance_msg = (f"Deck deploys its engine by T{avg_readiness:.1f} (hyper-fast for {bracket_label}). "
                          f"Check if early explosive mana or combo tutors leak into a higher bracket.")
    elif avg_readiness and avg_readiness > max_setup:
        compliance_status = "NOTICE (Slow Engine Setup)"
        compliance_msg = (f"Deck deploys its engine by T{avg_readiness:.1f} (behind schedule for a T{win_target}+ win target). "
                          f"Consider adding more low-CMC ramp or enablers.")

    print(f"\n  [BRACKET COMPLIANCE CHECK] Status: {compliance_status}")
    print(f"  {compliance_msg}")

    deck_comp = {
        'total': len(deck_data),
        'lands': sum(1 for c in deck_data if c.is_land),
        'mdfcs': sum(1 for c in deck_data if c.is_mdfc_land),
        'mana_perms': sum(1 for c in deck_data if c.is_mana_perm),
        'ramp': sum(1 for c in deck_data if c.is_ramp),
        'burst': sum(1 for c in deck_data if c.is_burst),
        'enablers': sum(1 for c in deck_data if c.is_enabler),
        'payoffs': sum(1 for c in deck_data if c.is_payoff),
        'creatures': sum(1 for c in deck_data if c.is_creature),
    }

    return {
        'commander': commander.name,
        'commander_cmc': commander.cmc,
        'bracket': bracket,
        'bracket_label': bracket_label,
        'target_turn': target_turn,
        'num_sims': num_sims,
        'num_turns': num_turns,
        'total_slots': total_slots,
        'cast_count': len(all_turns),
        'cast_rate': (len(all_turns) / total_slots) if total_slots else 0.0,
        'range': (min(all_turns), max(all_turns)) if all_turns else None,
        'average': (sum(all_turns) / len(all_turns)) if all_turns else None,
        'distribution': dict(buckets),
        'avg_creatures': agg_avg_cr,
        'deck_composition': deck_comp,
        'hand_quality': {
            'gold': gold_keeps,
            'silver': silver_keeps,
            'desperation': desp_keeps,
            'avg_hand_size': avg_hand_size,
        },
        'engine_readiness': {
            'target_rate': readiness_rate,
            'average_turn': avg_readiness,
            'distribution': dict(readiness_buckets),
            'compliance_status': compliance_status,
            'compliance_msg': compliance_msg,
        },
        'sims': sim_records,
        'fastest_deployment': {
            'sim': overall_fastest_sim,
            'seat': overall_fastest_p.pid,
            'turn': overall_fastest_p.commander_cast_turn,
            'hand_quality': overall_fastest_p.hand_quality,
            'hand_size': overall_fastest_p.starting_hand_size,
            'kept_hand': overall_fastest_p.kept_hand,
            'sequence': [overall_fastest_p.turn_log[t - 1].strip() for t in range(1, overall_fastest_p.commander_cast_turn + 1) if t - 1 < len(overall_fastest_p.turn_log)]
        } if overall_fastest_p else None,
        'worst_deployment': {
            'sim': overall_worst_sim,
            'seat': overall_worst_p.pid,
            'turn': overall_worst_p.commander_cast_turn,
            'status': "FAILED TO CAST" if overall_worst_p.commander_cast_turn is None else f"Cast on Turn {overall_worst_p.commander_cast_turn}",
            'diagnostic': worst_diag,
            'hand_quality': overall_worst_p.hand_quality,
            'hand_size': overall_worst_p.starting_hand_size,
            'kept_hand': overall_worst_p.kept_hand,
            'sequence': [entry.strip() for entry in overall_worst_p.turn_log]
        } if overall_worst_p else None,
    }


# ---------------------------------------------------------------------------
# File Loading Logic
# ---------------------------------------------------------------------------

def _parse_card_names(section_text: str) -> List[str]:
    """Helper to extract names from Moxfield-style lists (e.g. '1 Sol Ring')."""
    names = []
    for line in section_text.strip().split('\n'):
        line = line.strip()
        if not line: continue
        match = re.match(r'(\d+)\s+(.+)', line)
        if match:
            count = int(match.group(1))
            name  = match.group(2).strip()
            name = re.sub(r'\s*\*CMDR\*.*$', '', name).strip()
            names.extend([name] * count)
    return names


def parse_deck_file(file_path: str):
    """
    Reads the Markdown or text deck file and extracts the COMMANDER and DECK sections.
    """
    try:
        content = Path(file_path).read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"Error: '{file_path}' not found.")
        return None, None

    # Use Regex to find sections (case-insensitive for Commander/Deck with or without colons)
    cm = re.search(r'(?:COMMANDER|Commander):?\s*(.*?)(?=\n\n|\n[A-Za-z]+:|\Z)', content, re.DOTALL)
    commander_name = _parse_card_names(cm.group(1))[0] if cm else None
    
    dm = re.search(r'(?:DECK|Deck|MAIN DECK|Main Deck):?\s*(.*?)(?=\n\n|\n[A-Za-z]+:|\Z)', content, re.DOTALL)
    if not dm:
        print(f"Error: Could not find DECK: section in {file_path}")
        return None, None

    return commander_name, _parse_card_names(dm.group(1))


def preload_deck(names: List[str]) -> List[CardData]:
    """
    Fetches all unique cards in the deck once before starting simulations.
    This makes the actual simulation run extremely fast.
    """
    unique = list(dict.fromkeys(names))
    uncached = [n for n in unique if n.lower() not in _cache]
    if uncached:
        print(f"Fetching {len(uncached)} cards from Scryfall...")
    
    classified = {}
    for i, name in enumerate(unique):
        classified[name] = classify_card(name)
        if (i + 1) % 10 == 0 and uncached:
            print(f"  {i+1}/{len(unique)} done...")

    # Identify fetch lands and true typed duals (e.g. Island Mountain)
    fetch_lands = []
    typed_duals = []
    for c in classified.values():
        data = get_scryfall(c.name) or {}
        tl = data.get('type_line', '')
        oracle = data.get('oracle_text', '')
        basic_types = sum(1 for bt in ['Plains', 'Island', 'Swamp', 'Mountain', 'Forest'] if bt in tl)
        if c.is_land and basic_types >= 2:
            typed_duals.append(c)
        if c.is_land and re.search(r'search your library for.*land', oracle, re.I):
            fetch_lands.append(c)

    # Only fetch lands expand their produceable colors based on typed duals in the deck
    for f in fetch_lands:
        extra = []
        for dual in typed_duals:
            if any(color in f.land_produces for color in dual.land_produces):
                extra.extend(dual.land_produces)
        if extra:
            f.land_produces = list(dict.fromkeys(f.land_produces + extra))

    return [classified[n] for n in names]


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------

def apply_commander_cost_override(cmd: CardData, commander_cost: Optional[str], use_back: bool):
    """
    Adjusts which cost the sim treats as "casting the commander".

    By default a transform DFC commander is measured by its (often cheap) front face —
    e.g. Bruce Banner // The Incredible Hulk gets goldfished as a {U} 1-drop, which tells
    us nothing about when the Hulk actually lands. This lets the caller measure the
    back-face deployment instead (hard-cast or flip, which cost the same for Bruce).

    Priority: explicit --commander-cost > --commander-back (back face cost) > default.
    If a flip DFC is left on the default front face, print a NOTE so the case is visible.

    Returns a short human label describing which cost was measured (used in reports).
    """
    override, src = None, None
    if commander_cost:
        override, src = commander_cost, 'override'
    elif use_back and cmd.back_cost_str:
        override, src = cmd.back_cost_str, 'back face'

    if override:
        cmd.cmc, cmd.pips = parse_mana_cost(override)
        print(f"[commander] Measuring '{cmd.name}' by {src} cost {override} "
              f"-> CMC {cmd.cmc}, pips {cmd.pips or '{}'}.")
        return f"{src} cost {override} (CMC {cmd.cmc})"
    elif cmd.is_flip_dfc:
        hint = cmd.flip_cost_str or cmd.back_cost_str
        print(f"[commander] NOTE: '{cmd.name}' is a transform DFC — measuring the FRONT face "
              f"(CMC {cmd.cmc}). To measure the back/flip ({hint}), rerun with "
              f"--commander-back or --commander-cost \"{hint}\".")
        return f"front face (CMC {cmd.cmc})"
    return f"CMC {cmd.cmc}"


def write_html_report(path: str, results: dict, meta: dict):
    """
    Renders a comprehensive, self-contained HTML report (inline CSS, dark mode, no external assets)
    containing all CLI statistics, hand quality breakdown, engine readiness distribution,
    deck auto-classification breakdown, and per-simulation logs.
    """
    def esc(s):
        return (str(s).replace('&', '&amp;').replace('<', '&lt;')
                      .replace('>', '&gt;').replace('"', '&quot;'))

    total_slots = results.get('total_slots', 1)

    # 1. Deployment Distribution Rows
    dist = results.get('distribution', {})
    max_deploy = max(dist.values()) if dist else 0
    dist_rows = ''
    for t in sorted(dist):
        n = dist[t]
        pct = (n / max_deploy * 100) if max_deploy else 0
        share = (n / results['cast_count'] * 100) if results.get('cast_count') else 0
        dist_rows += (
            f'<tr><td class="turn">T{t}</td>'
            f'<td class="barcell"><div class="bar deploy" style="width:{pct:.1f}%"></div></td>'
            f'<td class="count">{n} <span class="muted">({share:.0f}%)</span></td></tr>')

    # 2. Engine Readiness Distribution Rows
    er = results.get('engine_readiness', {})
    er_dist = er.get('distribution', {})
    max_er = max(er_dist.values()) if er_dist else 0
    er_total = sum(er_dist.values()) if er_dist else 0
    target_turn = results.get('target_turn', 7)
    er_rows = ''
    for t in sorted(er_dist):
        n = er_dist[t]
        pct = (n / max_er * 100) if max_er else 0
        share = (n / total_slots * 100) if total_slots else 0
        target_tag = '<span class="target-tag">Target Window</span>' if t <= target_turn else ''
        er_rows += (
            f'<tr><td class="turn">T{t} {target_tag}</td>'
            f'<td class="barcell"><div class="bar engine" style="width:{pct:.1f}%"></div></td>'
            f'<td class="count">{n} <span class="muted">({share:.0f}%)</span></td></tr>')

    # 3. Per Simulation Breakdown Rows
    sim_rows = ''
    for s in results.get('sims', []):
        turns = ', '.join(f'T{x}' for x in s['turns']) if s['turns'] else '—'
        earliest = f"T{s['earliest']}" if s['earliest'] else '—'
        miss = ' class="miss"' if s['cast'] < 4 else ''
        details = ''
        if s.get('earliest_seat'):
            hand_abbr = ', '.join(s.get('earliest_hand', []))
            details = f'<br><span class="muted" style="font-size:11px;">Fastest: Seat {s["earliest_seat"]} ({s.get("earliest_quality")}): {esc(hand_abbr)}</span>'
        miss_info = ''
        if s.get('missed_seat'):
            miss_info = f'<br><span style="color:#f87171; font-size:11px; font-weight:600;">Missed: Seat {s["missed_seat"]} &mdash; {esc(s.get("missed_diag", ""))}</span>'
        sim_rows += (
            f'<tr{miss}><td>{s["sim"]}</td><td>{s["cast"]}/4{miss_info}</td>'
            f'<td>{earliest}{details}</td><td class="turns">{turns}</td>'
            f'<td>{s["avg_creatures"]:.1f}</td></tr>')

    fastest_html = ''
    fd = results.get('fastest_deployment')
    if fd:
        seq_items = "".join(f"<li style='margin-bottom:4px;'><code>{esc(step)}</code></li>" for step in fd['sequence'])
        hand_badges = "".join(f"<span style='display:inline-block; background:var(--card-alt); border:1px solid var(--line); border-radius:4px; padding:2px 6px; margin:2px 4px 2px 0; font-size:12px;'>{esc(card)}</span>" for card in fd['kept_hand'])
        fastest_html = f'''
  <h2>🚀 Fastest Commander Deployment Showcase</h2>
  <div class="section-box" style="border-left:4px solid var(--accent);">
    <div style="font-size:16px; font-weight:700; margin-bottom:8px;">
      Sim {fd['sim']}, Seat {fd['seat']} &mdash; Cast on Turn {fd['turn']} 
      <span class="target-tag" style="background:#22c55e33; color:var(--accent); font-size:12px; padding:3px 8px;">{esc(fd['hand_quality'])} Keep ({fd['hand_size']} cards)</span>
    </div>
    <div style="margin-bottom:12px;">
      <div class="k" style="margin-bottom:6px;">Kept Opening Hand:</div>
      <div>{hand_badges}</div>
    </div>
    <div>
      <div class="k" style="margin-bottom:6px;">Turn-by-Turn Deployment Sequence:</div>
      <ol style="margin:0; padding-left:20px; font-size:13px;">
        {seq_items}
      </ol>
    </div>
  </div>'''

    worst_html = ''
    wd = results.get('worst_deployment')
    if wd:
        seq_items = "".join(f"<li style='margin-bottom:4px;'><code>{esc(step)}</code></li>" for step in wd['sequence'])
        hand_badges = "".join(f"<span style='display:inline-block; background:var(--card-alt); border:1px solid var(--line); border-radius:4px; padding:2px 6px; margin:2px 4px 2px 0; font-size:12px;'>{esc(card)}</span>" for card in wd['kept_hand'])
        is_failed = "FAILED" in wd.get('status', '')
        tag_bg = "#ef444433" if is_failed else "#f59e0b33"
        tag_color = "var(--danger)" if is_failed else "var(--warn)"
        border_color = "var(--danger)" if is_failed else "var(--warn)"
        worst_html = f'''
  <h2>⚠️ Worst-Case Commander Deployment Showcase</h2>
  <div class="section-box" style="border-left:4px solid {border_color};">
    <div style="font-size:16px; font-weight:700; margin-bottom:8px;">
      Sim {wd['sim']}, Seat {wd['seat']} &mdash; {esc(wd['status'])}
      <span class="target-tag" style="background:{tag_bg}; color:{tag_color}; font-size:12px; padding:3px 8px;">{esc(wd['hand_quality'])} Keep ({wd['hand_size']} cards)</span>
    </div>
    <div style="margin-bottom:12px; font-size:14px; color:#fca5a5;">
      <strong>Stall Diagnostic:</strong> {esc(wd.get('diagnostic', ''))}
    </div>
    <div style="margin-bottom:12px;">
      <div class="k" style="margin-bottom:6px;">Kept Opening Hand:</div>
      <div>{hand_badges}</div>
    </div>
    <div>
      <div class="k" style="margin-bottom:6px;">Turn-by-Turn Play Sequence:</div>
      <ol style="margin:0; padding-left:20px; font-size:13px;">
        {seq_items}
      </ol>
    </div>
  </div>'''

    # 4. Stat Values
    avg_deploy = f'T{results["average"]:.1f}' if results.get('average') is not None else '—'
    rng_deploy = f'T{results["range"][0]}–T{results["range"][1]}' if results.get('range') else '—'
    avgcr = f'{results["avg_creatures"]:.1f}' if results.get('avg_creatures') is not None else '—'
    rate = f'{results.get("cast_rate", 0)*100:.0f}%'

    hq = results.get('hand_quality', {})
    gold_k = hq.get('gold', 0)
    silver_k = hq.get('silver', 0)
    desp_k = hq.get('desperation', 0)
    gold_pct = f"{(gold_k / total_slots * 100):.0f}%" if total_slots else '—'
    silver_pct = f"{(silver_k / total_slots * 100):.0f}%" if total_slots else '—'
    desp_pct = f"{(desp_k / total_slots * 100):.0f}%" if total_slots else '—'
    avg_hs = f"{hq.get('avg_hand_size', 7.0):.2f}"

    avg_er = f'T{er.get("average_turn", 0):.1f}' if er.get('average_turn') is not None else '—'
    target_rate_str = f"{er.get('target_rate', 0.0):.0f}%"
    comp_status = esc(er.get('compliance_status', 'PASS'))
    comp_msg = esc(er.get('compliance_msg', ''))

    # 5. Deck Composition
    comp = results.get('deck_composition', {})
    comp_html = ''
    if comp:
        comp_html = f'''
  <h2>📦 Deck Auto-Classification (Scryfall Engine)</h2>
  <div class="comp-grid">
    <div class="comp-item"><div class="ck">Lands</div><div class="cv">{comp.get('lands', 0)}</div></div>
    <div class="comp-item"><div class="ck">Mana Dorks &amp; Rocks</div><div class="cv">{comp.get('mana_perms', 0)}</div></div>
    <div class="comp-item"><div class="ck">Ramp Spells</div><div class="cv">{comp.get('ramp', 0)}</div></div>
    <div class="comp-item"><div class="ck">Burst / Rituals</div><div class="cv">{comp.get('burst', 0)}</div></div>
    <div class="comp-item"><div class="ck">Enablers &amp; Draw</div><div class="cv">{comp.get('enablers', 0)}</div></div>
    <div class="comp-item"><div class="ck">High-CMC Payoffs</div><div class="cv">{comp.get('payoffs', 0)}</div></div>
    <div class="comp-item"><div class="ck">MDFCs</div><div class="cv">{comp.get('mdfcs', 0)}</div></div>
    <div class="comp-item"><div class="ck">Creatures</div><div class="cv">{comp.get('creatures', 0)}</div></div>
  </div>'''

    notes_html = ''
    if meta.get('notes'):
        notes_html = f'''
  <div class="stat" style="margin-bottom:24px; border-left:4px solid var(--accent2);">
    <div class="k">Deck Audit Summary &amp; Strategy Analysis</div>
    <div style="margin-top:8px; font-size:14px; white-space:pre-wrap;">{esc(meta['notes'])}</div>
  </div>'''

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Goldfish Audit Report — {esc(results['commander'])}</title>
<style>
  :root {{ --bg:#0f1420; --card:#1a2130; --card-alt:#222c3f; --ink:#e6ebf2; --muted:#8b97ab;
          --accent:#4ade80; --accent2:#38bdf8; --accent3:#a78bfa; --line:#2a3346; --warn:#f59e0b; --danger:#ef4444; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
          font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }}
  .wrap {{ max-width:960px; margin:0 auto; padding:32px 20px 60px; }}
  h1 {{ font-size:26px; margin:0 0 4px; display:flex; align-items:center; gap:8px; }}
  .sub {{ color:var(--muted); margin:0 0 24px; font-size:14px; }}
  .sub code {{ background:#0009; padding:2px 6px; border-radius:5px; color:var(--accent2); }}
  
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr));
            gap:14px; margin-bottom:24px; }}
  .stat {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
           padding:16px 18px; }}
  .stat .k {{ color:var(--muted); font-size:11px; text-transform:uppercase;
              letter-spacing:.05em; }}
  .stat .v {{ font-size:26px; font-weight:700; margin-top:4px; }}
  .stat .v.accent {{ color:var(--accent); }}
  .stat .v.accent2 {{ color:var(--accent2); }}
  .stat .v.accent3 {{ color:var(--accent3); }}
  
  h2 {{ font-size:15px; text-transform:uppercase; letter-spacing:.06em;
        color:var(--muted); border-bottom:1px solid var(--line);
        padding-bottom:8px; margin:32px 0 16px; }}
  
  .badge {{ display:inline-block; padding:8px 14px; border-radius:8px; font-weight:600; font-size:14px; margin-bottom:20px; width:100%; }}
  .badge.pass {{ background:#166534; color:#86efac; border:1px solid #22c55e44; }}
  .badge.warn {{ background:#78350f; color:#fde68a; border:1px solid #f59e0b44; }}
  .badge.notice {{ background:#1e3a8a; color:#bfdbfe; border:1px solid #3b82f644; }}
  
  .comp-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(110px,1fr)); gap:10px; margin-bottom:24px; }}
  .comp-item {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 12px; text-align:center; }}
  .comp-item .ck {{ font-size:11px; color:var(--muted); text-transform:uppercase; }}
  .comp-item .cv {{ font-size:18px; font-weight:700; color:var(--accent2); margin-top:2px; }}

  .section-box {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin-bottom:24px; }}

  table {{ width:100%; border-collapse:collapse; }}
  td, th {{ padding:7px 10px; text-align:left; }}
  
  .dist td {{ border:0; }}
  .dist .turn {{ width:140px; color:var(--muted); font-variant-numeric:tabular-nums; }}
  .dist .barcell {{ width:100%; }}
  .dist .count {{ width:90px; text-align:right; font-variant-numeric:tabular-nums; }}
  .bar {{ height:18px; border-radius:4px; min-width:2px; }}
  .bar.deploy {{ background:linear-gradient(90deg,var(--accent2),var(--accent)); }}
  .bar.engine {{ background:linear-gradient(90deg,var(--accent3),var(--accent2)); }}
  .target-tag {{ font-size:10px; padding:2px 5px; border-radius:4px; background:#38bdf833; color:var(--accent2); margin-left:6px; }}

  .simtable {{ font-size:14px; }}
  .simtable th {{ color:var(--muted); font-weight:600; border-bottom:1px solid var(--line); }}
  .simtable td {{ border-bottom:1px solid #202839; }}
  .simtable tr.miss td {{ color:#f7a08a; }}
  .simtable .turns {{ color:var(--muted); }}
  
  .hq-table td {{ border-bottom:1px solid var(--line); padding:10px 12px; }}
  .hq-table th {{ color:var(--muted); border-bottom:1px solid var(--line); padding:10px 12px; }}
  .hq-bar {{ height:10px; border-radius:3px; }}
  
  .muted {{ color:var(--muted); }}
  footer {{ margin-top:40px; color:var(--muted); font-size:12px; border-top:1px solid var(--line); padding-top:16px; }}
</style></head><body><div class="wrap">
  <h1>🐟 Goldfish Audit Report — {esc(results['commander'])}</h1>
  <p class="sub">Deck: <code>{esc(meta['deck_file'])}</code> &nbsp;·&nbsp;
     Target: <strong>{esc(results.get('bracket_label', 'Bracket 3'))}</strong> &nbsp;·&nbsp;
     Measuring: {esc(meta['measured_label'])} &nbsp;·&nbsp;
     {results['num_sims']} sims × T{results['num_turns']} &nbsp;·&nbsp;
     {esc(meta['timestamp'])}</p>

  {notes_html}

  <div class="badge {'warn' if 'WARNING' in comp_status else ('notice' if 'NOTICE' in comp_status else 'pass')}">
    <strong>Bracket Compliance [{comp_status}]:</strong> {comp_msg}
  </div>

  <div class="cards">
    <div class="stat"><div class="k">Deploy Rate</div><div class="v accent">{rate}</div>
      <div class="muted">{results['cast_count']}/{results['total_slots']} seats</div></div>
    <div class="stat"><div class="k">Avg Cast Turn</div><div class="v">{avg_deploy}</div>
      <div class="muted">Range: {rng_deploy}</div></div>
    <div class="stat"><div class="k">Gold Keep Rate</div><div class="v accent2">{gold_pct}</div>
      <div class="muted">Avg Hand: {avg_hs} cards</div></div>
    <div class="stat"><div class="k">Target Readiness (T&le;{target_turn})</div><div class="v accent3">{target_rate_str}</div>
      <div class="muted">Avg: {avg_er}</div></div>
    <div class="stat"><div class="k">Avg Creatures</div><div class="v">{avgcr}</div>
      <div class="muted">by T{results['num_turns']}</div></div>
  </div>

  {comp_html}

  {fastest_html}

  {worst_html}

  <h2>🃏 Opening Hand Quality &amp; Mulligan Profile ({results['total_slots']} hands evaluated)</h2>
  <div class="section-box" style="padding:0; overflow:hidden;">
    <table class="hq-table">
      <thead><tr><th>Keep Category</th><th>Definition</th><th>Hands</th><th>Share</th></tr></thead>
      <tbody>
        <tr>
          <td><strong style="color:var(--accent);">Gold Keep</strong></td>
          <td>Ideal opening hand: 2–4 lands, &ge;1 ramp piece, &ge;1 engine enabler</td>
          <td><strong>{gold_k}</strong> / {total_slots}</td>
          <td><strong style="color:var(--accent);">{gold_pct}</strong></td>
        </tr>
        <tr>
          <td><strong style="color:var(--accent2);">Silver Keep</strong></td>
          <td>Standard functional hand: 2–5 lands with playable curve</td>
          <td><strong>{silver_k}</strong> / {total_slots}</td>
          <td><strong style="color:var(--accent2);">{silver_pct}</strong></td>
        </tr>
        <tr>
          <td><strong style="color:var(--warn);">Desperation Keep</strong></td>
          <td>Forced keep after multiple mulligans (Hand size &le; 5)</td>
          <td><strong>{desp_k}</strong> / {total_slots}</td>
          <td><strong style="color:var(--warn);">{desp_pct}</strong></td>
        </tr>
        <tr>
          <td colspan="2"><strong>Average Starting Hand Size</strong></td>
          <td colspan="2"><strong>{avg_hs} cards</strong></td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>🚀 Commander Deployment Distribution</h2>
  <div class="section-box">
    <table class="dist">{dist_rows or '<tr><td class="muted">No successful casts.</td></tr>'}</table>
  </div>

  <h2>⚡ Engine Readiness Distribution ({esc(results.get('bracket_label', 'Bracket 3'))} — Target T{target_turn})</h2>
  <div class="section-box">
    <table class="dist">{er_rows or '<tr><td class="muted">No engine setups recorded.</td></tr>'}</table>
  </div>

  <h2>📊 Per-Simulation Breakdown ({results['num_sims']} Games)</h2>
  <div class="section-box" style="padding:0; overflow:hidden;">
    <table class="simtable">
      <thead><tr><th>Sim #</th><th>Seats Cast</th><th>Earliest</th><th>Turns Deployed</th><th>Avg Creatures</th></tr></thead>
      <tbody>{sim_rows}</tbody>
    </table>
  </div>

  <footer>Generated by <code>scripts/multiplayer_goldfish.py</code>. A 4-player Commander pod simulation;
  all seats run the same deck. "Deploy" = the measured commander cost becomes castable in game conditions.</footer>
</div></body></html>"""

    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
    print(f"[html] Report written to {path}")


def main():
    parser = argparse.ArgumentParser(description='Multiplayer Goldfish Simulator')
    parser.add_argument('deck_file', help='Path to the deck Markdown file')
    parser.add_argument('--sims',   type=int,   default=1,  help='Number of 4-player games to run')
    parser.add_argument('--turns',  type=int,   default=15, help='Max turns per game')
    parser.add_argument('--tapped', type=float, default=0.60, help='Est % of opponent lands tapped')
    parser.add_argument('--commander-back', action='store_true',
        help='For a transform DFC commander, measure deployment of the BACK face '
             '(its hard-cast / flip cost) instead of the cheap front face.')
    parser.add_argument('--commander-cost', type=str, default=None,
        help='Override the commander cost used for the cast check, e.g. "{2}{R}{R}{G}{G}". '
             'Takes priority over --commander-back; useful for any flip/DFC/odd commander.')
    parser.add_argument('--bracket', type=int, choices=[1, 2, 3, 4, 5], default=None,
        help='Target Commander Bracket (1=Exhibition T10, 2=Core T9, 3=Upgraded T7, 4=Optimized T5, 5=cEDH T1-3). '
             'MANDATORY in goldfish testing protocol.')
    parser.add_argument('--notes', type=str, default=None,
        help='Optional audit notes / strategy summary text to embed into the HTML report.')
    parser.add_argument('--html', nargs='?', const='__AUTO__', default=None, metavar='PATH',
        help='Write a formatted HTML report. With no path, auto-names it next to the deck file '
             '(goldfish_report_<timestamp>.html).')
    args = parser.parse_args()

    _load_cache()
    random.seed(time.time_ns()) # Ensure true randomness for every run

    commander_name, card_names = parse_deck_file(args.deck_file)
    if card_names is None: sys.exit(1)

    all_names = ([commander_name] if commander_name else []) + card_names
    all_data = preload_deck(all_names)

    commander_data = all_data[0] if commander_name else CardData(name='Unknown')
    deck_data = all_data[1:] if commander_name else all_data

    measured_label = apply_commander_cost_override(
        commander_data, args.commander_cost, args.commander_back)

    bracket = args.bracket
    if bracket is None:
        print("[bracket] NOTE: --bracket [1-5] flag was not specified. Defaulting to Bracket 3 (Upgraded, Target T7) for readiness checks. Official protocol requires passing --bracket X.")
        bracket = 3

    results = run_sims(deck_data, commander_data, args.sims, args.turns, args.tapped, bracket=bracket)

    if args.html is not None:
        if args.html == '__AUTO__':
            stamp = time.strftime('%Y%m%d_%H%M%S')
            html_path = os.path.join(os.path.dirname(os.path.abspath(args.deck_file)),
                                     f'goldfish_report_{stamp}.html')
        else:
            html_path = args.html
        write_html_report(html_path, results, {
            'deck_file': args.deck_file,
            'measured_label': measured_label,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S %Z'),
            'notes': args.notes
        })


if __name__ == '__main__':
    main()
