"""
Euchre rules and computer players.

Ported from the Euchre Lab (App.jsx): same hand evaluation, bidding thresholds, card-play
heuristics and the simulation-based "Super Computer" bot (here called "Card Shark").
Seats are 0=South (you), 1=West, 2=North (your partner), 3=East.  Teams: seats 0/2 vs 1/3.
"""
import random
from collections import namedtuple

SUITS = "SHDC"
SUIT_NAME = {"S": "Spades", "H": "Hearts", "D": "Diamonds", "C": "Clubs"}
SAME_COLOR = {"S": "C", "C": "S", "H": "D", "D": "H"}
RANKS = ["9", "10", "J", "Q", "K", "A"]
SEAT_POS = ["South", "West", "North", "East"]

Card = namedtuple("Card", "rank suit")

# call/loner = hand-score needed to call / go alone;  aggr = how hard it leads trump
STYLES = {
    "rookie":   dict(label="The Rookie",   desc="Still learning. Calls rarely and plays a bit randomly.", call=6.8, loner=9.6, aggr=0, random=0.5),
    "rock":     dict(label="The Rock",     desc="Tight caller, ducks tricks, saves trump.", call=6.2, loner=8.7, aggr=0),
    "analyst":  dict(label="The Analyst",  desc="By the book: textbook calls and leads.", call=5.4, loner=8.1, aggr=1),
    "gambler":  dict(label="The Gambler",  desc="Loose caller who leads trump and forces the action.", call=4.6, loner=7.4, aggr=2),
    "shark":    dict(label="Card Shark",   desc="Simulates hundreds of deals before every call. The sharpest bidder at the table.", call=5.4, loner=8.1, aggr=1),
}
STYLE_ORDER = ["rookie", "rock", "analyst", "gambler", "shark"]
SHARK_DEALS = 250         # simulated deals per candidate call (each is played twice: with and without partner)
SHARK_THRESHOLD = 0.4     # net points per call needed before the Shark calls


def rank_idx(r):
    return RANKS.index(r)


def is_right(c, t):
    return c.rank == "J" and c.suit == t


def is_left(c, t):
    return c.rank == "J" and c.suit == SAME_COLOR[t]


def eff_suit(c, t):
    return t if is_left(c, t) else c.suit


def power(c, trump, lead):
    if is_right(c, trump):
        return 1000
    if is_left(c, trump):
        return 999
    es = eff_suit(c, trump)
    if es == trump:
        return 900 + rank_idx(c.rank)
    if es == lead:
        return 100 + rank_idx(c.rank)
    return rank_idx(c.rank)


def make_deck():
    return [Card(r, s) for s in SUITS for r in RANKS]


def shuffled_deck():
    d = make_deck()
    random.shuffle(d)
    return d


def trick_winner(trick, trump):
    """trick = list of (seat, card), first is the lead.  Returns the winning seat."""
    lead = eff_suit(trick[0][1], trump)
    best = trick[0]
    for p in trick:
        if power(p[1], trump, lead) > power(best[1], trump, lead):
            best = p
    return best[0]


def legal_moves(hand, trick, trump):
    if not trick:
        return list(hand)
    lead = eff_suit(trick[0][1], trump)
    follow = [c for c in hand if eff_suit(c, trump) == lead]
    return follow or list(hand)


# ----------------------------------------------------------------- hand evaluation
_TRUMP_VAL = {"A": 2.2, "K": 1.9, "Q": 1.7, "10": 1.5, "9": 1.4}
_UP_VAL = {"A": 1.6, "K": 1.2, "Q": 1.0, "10": 0.8, "9": 0.7}


def eval_hand(hand, trump):
    v = 0.0
    off = set()
    for c in hand:
        if is_right(c, trump):
            v += 3.0
        elif is_left(c, trump):
            v += 2.6
        elif c.suit == trump:
            v += _TRUMP_VAL[c.rank]
        else:
            if c.rank == "A":
                v += 0.9
            elif c.rank == "K":
                v += 0.25
            off.add(c.suit)
    v += 0.5 * max(0, 3 - len(off) - 1)         # fewer off-suits = easier to trump in
    return v


def best_discard(hand, trump):
    worst, worst_v = None, 1e9
    for c in hand:
        if is_right(c, trump) or is_left(c, trump):
            val = 100
        elif c.suit == trump:
            val = 50 + rank_idx(c.rank)
        else:
            val = 20 if c.rank == "A" else rank_idx(c.rank)
        if val < worst_v:
            worst_v, worst = val, c
    return worst


def discard_value(c, trump):
    if is_right(c, trump):
        return 100
    if is_left(c, trump):
        return 95
    if c.suit == trump:
        return 60 + rank_idx(c.rank)
    return 15 if c.rank == "A" else rank_idx(c.rank)


def sort_hand(hand, trump=None):
    """Group by suit (alternating colours), high to low; trump (if known) first, bowers on the left."""
    order = {"S": 0, "H": 1, "C": 2, "D": 3}

    def key(c):
        if trump:
            if is_right(c, trump):
                return (-2, 0)
            if is_left(c, trump):
                return (-1, 0)
            es = eff_suit(c, trump)
            return ((0 if es == trump else 1 + order[es]), -rank_idx(c.rank))
        return (order[c.suit], -rank_idx(c.rank))
    return sorted(hand, key=key)


# ----------------------------------------------------------------- bidding
def _after_pickup(hand, upcard, trump):
    h = hand + [upcard]
    d = best_discard(h, trump)
    return [c for c in h if c != d]


def bot_bid_r1(hand, upcard, seat, dealer, style, allow_alone=True):
    """Round 1: order the upcard's suit up?  -> (call, alone)"""
    trump = upcard.suit
    if style == "shark":
        call, alone = _shark_r1(hand, upcard, seat, dealer)
        return call, alone and allow_alone
    cfg = STYLES[style]
    if seat == dealer:
        score = eval_hand(_after_pickup(hand, upcard, trump), trump) + 0.3
    else:
        score = eval_hand(hand, trump)
        up = 2.4 if upcard.rank == "J" else _UP_VAL[upcard.rank]
        score += up * 0.35 if dealer % 2 == seat % 2 else -up * 0.45
    if score >= cfg["call"]:
        return True, score >= cfg["loner"] and allow_alone
    return False, False


def bot_bid_r2(hand, turned, seat, dealer, style, stick, upcard, allow_alone=True):
    """Round 2: name a suit (not the turned-down one).  -> (suit or None, alone, forced)"""
    if style == "shark":
        return _shark_r2(hand, turned, seat, dealer, stick, upcard, allow_alone)
    cfg = STYLES[style]
    best, best_score = None, -1.0
    for s in SUITS:
        if s == turned:
            continue
        sc = eval_hand(hand, s)
        if sc > best_score:
            best_score, best = sc, s
    stuck = stick and seat == dealer
    meets = best_score >= cfg["call"] - 0.3
    if meets or stuck:
        return best, best_score >= cfg["loner"] and allow_alone, stuck and not meets
    return None, False, False


# ----------------------------------------------------------------- card play
def choose_card(hand, trick, trump, seat, maker, style):
    legal = legal_moves(hand, trick, trump)
    if len(legal) == 1:
        return legal[0]
    cfg = STYLES[style]
    if cfg.get("random") and random.random() < cfg["random"]:
        return random.choice(legal)
    aggr = cfg["aggr"]
    on_makers = seat % 2 == maker % 2

    if not trick:                                                      # leading
        trumps = sorted((c for c in legal if eff_suit(c, trump) == trump), key=lambda c: -power(c, trump, None))
        off_aces = [c for c in legal if eff_suit(c, trump) != trump and c.rank == "A"]
        right_held = bool(trumps) and is_right(trumps[0], trump)
        if on_makers:
            if right_held and (aggr >= 1 or len(trumps) >= 3):
                return trumps[0]
            if aggr == 2 and len(trumps) >= 2:
                return trumps[0]
            if off_aces:
                return off_aces[0]
            if len(trumps) >= 3:
                return trumps[0]
        else:
            if off_aces:
                return off_aces[0]
            if aggr == 2 and right_held:
                return trumps[0]
        off = [c for c in legal if eff_suit(c, trump) != trump]
        pool = sorted(off or legal, key=lambda c: discard_value(c, trump))
        return pool[-1] if aggr == 2 else pool[0]

    lead = eff_suit(trick[0][1], trump)                                # following
    win_seat = trick_winner(trick, trump)
    win_card = next(c for s, c in trick if s == win_seat)
    win_power = power(win_card, trump, lead)
    partner_winning = win_seat % 2 == seat % 2
    last = len(trick) == 3
    winners = sorted(
        (c for c in legal if power(c, trump, lead) > win_power and eff_suit(c, trump) in (lead, trump)),
        key=lambda c: power(c, trump, lead))
    lowest = min(legal, key=lambda c: discard_value(c, trump))

    if partner_winning:
        strong = win_power >= 900 or (eff_suit(win_card, trump) == lead and win_card.rank == "A")
        if last or strong or aggr == 0:
            return lowest
        if winners and win_power < 105:
            return winners[0]
        return lowest
    if winners:
        if last:
            return winners[0]
        return winners[-1] if aggr == 2 else winners[0]
    return lowest


# ----------------------------------------------------------------- scoring
def score_hand(maker, alone, tricks):
    """tricks = [team0 tricks, team1 tricks].  -> (winning team, points, euchred, sweep)"""
    mt = maker % 2
    n = tricks[mt]
    if n >= 3:
        return mt, (4 if alone else 2) if n == 5 else 1, False, n == 5
    return 1 - mt, 2, True, False


def play_out(hands, trump, dealer, maker, sitter, styles):
    """Play a whole hand with computer players (used by the Card Shark's simulations)."""
    live = [list(h) for h in hands]
    leader = (dealer + 1) % 4
    if leader == sitter:
        leader = (dealer + 2) % 4
    tricks = [0, 0]
    n = 4 if sitter is None else 3
    for _ in range(5):
        trick = []
        seat = leader
        while len(trick) < n:
            if seat != sitter:
                card = choose_card(live[seat], trick, trump, seat, maker, styles[seat])
                live[seat].remove(card)
                trick.append((seat, card))
            seat = (seat + 1) % 4
        leader = trick_winner(trick, trump)
        tricks[leader % 2] += 1
    win, pts, euchred, _ = score_hand(maker, sitter is not None, tricks)
    return -pts if euchred else pts           # net points for the calling team


def simulate_call(hand, upcard, trump, dealer, seat, rnd, styles, deals=None):
    """Average net points per call (team, alone) for calling `trump` with this exact hand."""
    deals = deals or SHARK_DEALS
    known = set(hand) | {upcard}
    pool = [c for c in make_deck() if c not in known]
    mine = _after_pickup(hand, upcard, trump) if (rnd == 1 and seat == dealer) else list(hand)
    others = [s for s in range(4) if s != seat]
    sim_styles = [s if s != "shark" else "analyst" for s in styles]
    team = alone = 0
    for _ in range(deals):
        draw = random.sample(pool, 15)
        hands = [None] * 4
        hands[seat] = mine
        for i, s in enumerate(others):
            hands[s] = draw[i * 5:i * 5 + 5]
        if rnd == 1 and seat != dealer:
            h = hands[dealer] + [upcard]
            d = best_discard(h, trump)
            hands[dealer] = [c for c in h if c != d]
        team += play_out(hands, trump, dealer, seat, None, sim_styles)
        alone += play_out(hands, trump, dealer, seat, (seat + 2) % 4, sim_styles)
    return team / deals, alone / deals


_SHARK_STYLES = ["shark"] * 4


def _shark_r1(hand, upcard, seat, dealer):
    t, a = simulate_call(hand, upcard, upcard.suit, dealer, seat, 1, _SHARK_STYLES)
    best = max(t, a)
    return best >= SHARK_THRESHOLD, a > t


def _shark_r2(hand, turned, seat, dealer, stick, upcard, allow_alone):
    best, best_net, best_alone = None, -1e9, False
    for s in SUITS:
        if s == turned:
            continue
        t, a = simulate_call(hand, upcard, s, dealer, seat, 2, _SHARK_STYLES)
        net = max(t, a)
        if net > best_net:
            best_net, best, best_alone = net, s, a > t
    stuck = stick and seat == dealer
    meets = best_net >= SHARK_THRESHOLD
    if meets or stuck:
        return best, meets and best_alone and allow_alone, stuck and not meets
    return None, False, False
