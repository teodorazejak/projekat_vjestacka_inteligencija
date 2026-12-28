"""Pravila igre i provjera legalnosti za graficki interfejs."""

# Stanje: (W, B, X, rw, rb, bw, bb, s)
# W, B, X: bitboard bijelih, crnih, barikada (bit = red*8 + kolona)
# rw, rb: povlacenje dostupno; bw, bb: preostale barikade; s: 0 bijeli, 1 crni
START = (0xFFFF, 0xFFFF << 48, 0, 1, 1, 2, 2, 0)
FULL = (1 << 64) - 1
NOT_A, NOT_H = FULL ^ 0x0101010101010101, FULL ^ 0x8080808080808080
RANK = [0xFF << (8 * r) for r in range(8)]
ZONE = RANK[2] | RANK[3] | RANK[4] | RANK[5]
GOAL = (RANK[7], RANK[0])
BAR = 4096                     # potez >= BAR znaci barikada na polju potez-BAR
WIN = 10 ** 7

popcount = getattr(int, "bit_count", lambda x: bin(x).count("1"))


def bits(b):
    while b:
        low = b & -b
        yield low.bit_length() - 1
        b ^= low


def attacks(p, s):
    """Sva polja koja pjesaci p (boje s) napadaju dijagonalno."""
    if s == 0:
        return (((p & NOT_A) << 7) | ((p & NOT_H) << 9)) & FULL
    return ((p & NOT_H) >> 7) | ((p & NOT_A) >> 9)


def pawn_moves(st):
    W, B, X, rw, rb, bw, bb, s = st
    me, opp = (W, B) if s == 0 else (B, W)
    empty = FULL & ~(W | B | X)
    open_diag = FULL & ~(me | X)
    out = []
    if s == 0:
        sets = [((me << 8) & empty, 8), (((me & NOT_A) << 7) & open_diag, 7),
                (((me & NOT_H) << 9) & open_diag, 9)]
        if rw:
            sets.append(((me >> 8) & empty, -8))
    else:
        sets = [((me >> 8) & empty, -8), (((me & NOT_H) >> 7) & open_diag, -7),
                (((me & NOT_A) >> 9) & open_diag, -9)]
        if rb:
            sets.append(((me << 8) & empty, 8))
    for targets, d in sets:
        while targets:
            low = targets & -targets
            to = low.bit_length() - 1
            out.append(((to - d) << 6) | to)
            targets ^= low
    return out


def legal_moves(st):
    """Svi legalni potezi (ovo je jedini sudija pravila i za GUI i za agenta)."""
    if winner_on_board(st) is not None:
        return []
    out = pawn_moves(st)
    if st[5 + st[7]]:
        out += [BAR + q for q in bits(ZONE & ~(st[0] | st[1] | st[2]))]
    return out


def apply(st, m):
    W, B, X, rw, rb, bw, bb, s = st
    if m >= BAR:
        X |= 1 << (m - BAR)
        if s == 0:
            bw -= 1
        else:
            bb -= 1
    else:
        f, t = m >> 6, m & 63
        move, keep = (1 << f) | (1 << t), ~(1 << t)
        if s == 0:
            W ^= move
            B &= keep
            if t - f == -8:
                rw = 0
        else:
            B ^= move
            W &= keep
            if t - f == 8:
                rb = 0
    return (W, B, X, rw, rb, bw, bb, s ^ 1)


def winner_on_board(st):
    """Pobjednik po polozaju pjesaka (bez provjere 'nema poteza')."""
    if st[0] & GOAL[0] or not st[1]:
        return 0
    if st[1] & GOAL[1] or not st[0]:
        return 1
    return None


def winner(st):
    w = winner_on_board(st)
    if w is None and not legal_moves(st):
        return st[7] ^ 1
    return w


def name(m):
    sq = lambda q: "abcdefgh"[q & 7] + str((q >> 3) + 1)
    if m >= BAR:
        return "barikada " + sq(m - BAR)
    f, t = m >> 6, m & 63
    return sq(f) + "-" + sq(t)


