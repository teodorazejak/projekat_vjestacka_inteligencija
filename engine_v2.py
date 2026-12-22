"""Breakthrough sa povlacenjem i barikadama: pravila (bitboard) i minimax agent."""
import random
import time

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
MOVE_SECONDS = 3.5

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


# ------------------------------------------------------------------ procjena
# Tezine: mijenjaj ih (i provjeri u arena.py) da tvoj agent bude drugaciji.
WEIGHTS = {
    "pawn": 100, "advance": 1.0, "defended": 7, "hanging": 28, "passed": 1.0,
    "home": 9, "center": 3, "retreat": 22, "barricade": 16, "tempo": 8,
}
ADVANCE = [0, 0, 4, 10, 20, 38, 70, 0]         # po predjenim redovima
PASSED = [0, 0, 0, 15, 40, 90, 170, 0]
CENTER = 0x3C3C3C3C3C3C3C3C

# CONE[s][q]: polja ispred pjesaka na q iz kojih protivnik moze da ga zaustavi
CONE = [[0] * 64, [0] * 64]
for q in range(64):
    r, c = divmod(q, 8)
    for t in range(64):
        tr, tc = divmod(t, 8)
        for s, d in ((0, tr - r), (1, r - tr)):
            if d > 0 and abs(tc - c) <= d:
                CONE[s][q] |= 1 << t


def evaluate(st, w):
    """Procjena iz ugla igraca koji je na potezu."""
    W, B, X, rw, rb, bw, bb, s = st
    score = [0.0, 0.0]
    empty = FULL & ~(W | B | X)
    endgame = popcount(W | B) <= 12
    targets = attacks(W, 0), attacks(B, 1)
    for c, me, opp, ret, barr in ((0, W, B, rw, bw), (1, B, W, rb, bb)):
        v = w["pawn"] * popcount(me)
        for r in range(2, 7):
            row = r if c == 0 else 7 - r
            v += w["advance"] * ADVANCE[r] * popcount(me & RANK[row])
        mine = targets[c]
        theirs = targets[c ^ 1]
        v += w["defended"] * popcount(me & mine)
        # Razlicita dostupna polja naprijed, bez povlacenja i zidova.
        straight = (me >> 8 if c else me << 8) & empty
        reachable = straight | (mine & (empty | opp))
        v += 2 * popcount(reachable)
        if endgame:
            v += 18 * popcount(me & (RANK[2] if c else RANK[5]))
        loose = popcount(me & theirs & ~mine)
        v -= w["hanging"] * loose * (0.4 if c == s else 1.0)
        far = me & (0xFFFFFFFF << 32 if c == 0 else 0xFFFFFFFF)
        while far:
            low = far & -far
            q = low.bit_length() - 1
            far ^= low
            # Barikada u konusu smanjuje sigurnost proboja.
            if not CONE[c][q] & (opp | X):
                v += w["passed"] * PASSED[q >> 3 if c == 0 else 7 - (q >> 3)]
        home = popcount(me & (RANK[0] if c == 0 else RANK[7]) & 0x6666666666666666)
        v += w["home"] * home + w["center"] * popcount(me & CENTER)
        v += w["retreat"] * ret + w["barricade"] * barr
        score[c] = v
    return int(score[s] - score[s ^ 1] + w["tempo"])


# ------------------------------------------------------------------ pretraga
class Timeout(Exception):
    pass


class Agent:
    def __init__(self, time_limit=MOVE_SECONDS, weights=None, style=0, seed=42, max_depth=14):
        self.time_limit = max(0, min(time_limit, MOVE_SECONDS))
        self.max_depth = max(1, min(max_depth, 49))
        self.tt_limit = 100_000
        rng = random.Random(seed)
        # "stil": male slucajne razlike, da dvije partije ne budu iste
        base = dict(WEIGHTS, **(weights or {}))
        self.w = {k: v if k == "pawn" else v * rng.uniform(1 - style, 1 + style)
                  for k, v in base.items()}
        self.rng = rng
        self.tt = {}
        self.history = {}
        self.stop = False
        self.info = ""

    # ---- pomocne
    def check_time(self):
        self.nodes += 1
        if self.stop or time.perf_counter() >= self.deadline:
            raise Timeout

    def moves(self, st, all_barricades=False):
        out = pawn_moves(st)
        W, B, X, s = st[0], st[1], st[2], st[7]
        if st[5 + s]:
            free = ZONE & ~(W | B | X)
            if not all_barricades:
                opp = B if s == 0 else W
                step = opp >> 8 if s == 0 else opp << 8
                near = free & (step | attacks(opp, s ^ 1))
                if near or out:
                    free = near
            out += [BAR + q for q in bits(free)]
        return out

    def ordered(self, st, moves, best, ply):
        s = st[7]
        opp = st[1] if s == 0 else st[0]
        killers = self.killers[ply]
        hist = self.history

        mine = attacks(st[s], s)
        danger = attacks(opp, s ^ 1)
        urgent = opp & RANK[2 if s == 0 else 5]
        block = attacks(urgent, s ^ 1) | (urgent >> 8 if s == 0 else urgent << 8)

        def key(m):
            if m == best:
                return 10 ** 12
            if m >= BAR:
                if block >> (m - BAR) & 1:
                    return 4 * 10 ** 8
                return (5 * 10 ** 8 if m in killers else hist.get((s, m), 0) - 50)
            t = m & 63
            rank = t >> 3 if s == 0 else 7 - (t >> 3)
            if opp >> t & 1:
                return 10 ** 9 + (7 - rank) * 100 + 20 * ((mine >> t) & 1)
            if rank == 6:
                return 8 * 10 ** 8
            if m in killers:
                return 5 * 10 ** 8
            risk = (danger & ~mine) >> t & 1
            return hist.get((s, m), 0) + rank * 20 - 120 * risk

        moves.sort(key=key, reverse=True)
        return moves

    @staticmethod
    def winning_move(st):
        s = st[7]
        me, opp = (st[0], st[1]) if s == 0 else (st[1], st[0])
        if not me & RANK[6 if s == 0 else 1] and popcount(opp) > 1:
            return None
        for m in pawn_moves(st):
            t = m & 63
            if GOAL[s] >> t & 1 or (opp == 1 << t):
                return m
        return None

    @staticmethod
    def breakthrough(st):
        """Poslije provjere direktne pobjede. Nezaustavljiv izlazak na pretposljednji red."""
        s = st[7]
        me, opp = st[s], st[s ^ 1]
        front = me & RANK[2 if s else 5]
        if not front or opp & RANK[6 if s else 1]:
            return None
        # Protivnik ne smije moci uzeti pjesaka. Zidovi su van ovog reda.
        safe = RANK[1 if s else 6] & ~(me | st[2] | attacks(opp, s ^ 1))
        targets = (attacks(front, s) | ((front >> 8 if s else front << 8) & ~opp)) & safe
        if not targets:
            return None
        t = targets & -targets
        sources = attacks(t, s ^ 1) & front
        if not sources:
            sources = t << 8 if s else t >> 8
        return ((sources.bit_length()-1) << 6) | (t.bit_length()-1)

    @staticmethod
    def has_move(st):
        s = st[7]
        me = st[s]
        empty = FULL & ~(st[0] | st[1] | st[2])
        if st[5+s] and empty & ZONE:
            return True
        if (me >> 8 if s else me << 8) & empty:
            return True
        if attacks(me, s) & ~(me | st[2]):
            return True
        return bool(st[3+s] and (me << 8 if s else me >> 8) & empty)

    def quiesce(self, st, alpha, beta, ply):
        """Na dnu stabla rijesi prijetnje: pjesak na korak od cilja mora biti uzet."""
        self.check_time()
        s = st[7]
        if winner_on_board(st) is not None:
            return -WIN + ply
        if self.winning_move(st) is not None:
            return WIN - ply - 1
        opp = st[1] if s == 0 else st[0]
        threat = opp & RANK[1 if s == 0 else 6]
        if not self.has_move(st):
            return -WIN + ply
        if not threat:
            if self.breakthrough(st) is not None:
                return WIN - ply - 3
            return evaluate(st, self.w)
        if threat & (threat - 1):
            return -WIN + ply + 2
        best = -WIN + ply + 2
        for m in pawn_moves(st):
            if m & 63 == threat.bit_length() - 1:
                v = -self.quiesce(apply(st, m), -beta, -alpha, ply + 1)
                best = max(best, v)
                alpha = max(alpha, v)
                if alpha >= beta:
                    break
        return best

    def search(self, st, depth, alpha, beta, ply):
        """Minimax u negamax obliku sa alfa-beta odsijecanjem (PVS)."""
        if depth <= 0 or ply >= 60:
            return self.quiesce(st, alpha, beta, ply)
        self.check_time()
        if winner_on_board(st) is not None:
            return -WIN + ply
        if self.winning_move(st) is not None:
            return WIN - ply - 1

        if self.breakthrough(st) is not None:
            return WIN - ply - 3
        entry = self.tt.get(st)
        best_move = None
        if entry:
            d, flag, val, best_move = entry
            if val > WIN - 1000:
                val -= ply
            elif val < -WIN + 1000:
                val += ply
            if d >= depth and (flag == 0 or (flag > 0 and val >= beta)
                               or (flag < 0 and val <= alpha)):
                return val

        moves = self.moves(st)
        if not moves:
            return -WIN + ply
        s = st[7]
        opp = st[1] if s == 0 else st[0]
        # Zadnji red ne dozvoljava barikade. Poslije provjere vlastite
        # pobjede ostaje samo uzimanje protivnika na pretposljednjem redu.
        threat = opp & RANK[1 if s == 0 else 6]
        if threat:
            moves = [m for m in moves if m < BAR and 1 << (m & 63) == threat]
            if not moves:
                return -WIN + ply + 2
        urgent = opp & RANK[2 if s == 0 else 5]
        block = attacks(urgent, s ^ 1) | (urgent >> 8 if s == 0 else urgent << 8)
        a0, best = alpha, -WIN * 2
        for i, m in enumerate(self.ordered(st, moves, best_move, ply)):
            important_wall = m >= BAR and (block >> (m - BAR) & 1)
            if m >= BAR and not important_wall and i >= 12 and depth <= 3 and best > -WIN + 1000:
                continue                     # kasne barikade pri dnu preskacemo
            child = apply(st, m)
            if i == 0:
                v = -self.search(child, depth - 1, -beta, -alpha, ply + 1)
            else:
                quiet = m >= BAR or not (opp >> (m & 63) & 1
                                         or (RANK[5] | RANK[6] if s == 0
                                             else RANK[1] | RANK[2]) >> (m & 63) & 1)
                red = 0
                if depth >= 3 and i >= 5 and quiet and not important_wall:
                    red = 2 if depth >= 5 and i >= 14 else 1
                v = -self.search(child, depth - 1 - red, -alpha - 1, -alpha, ply + 1)
                if v > alpha and (red or v < beta):
                    v = -self.search(child, depth - 1, -beta, -alpha, ply + 1)
            if v > best:
                best, best_move = v, m
            if v > alpha:
                alpha = v
            if alpha >= beta:
                if m >= BAR or not opp >> (m & 63) & 1:
                    k = self.killers[ply]
                    if m != k[0]:
                        k[0], k[1] = m, k[0]
                    self.history[s, m] = self.history.get((s, m), 0) + depth * depth
                break

        flag = -1 if best <= a0 else (1 if best >= beta else 0)
        val = best
        if val > WIN - 1000:
            val += ply
        elif val < -WIN + 1000:
            val -= ply
        if len(self.tt) < self.tt_limit or entry:
            self.tt[st] = (depth, flag, val, best_move)
        return best

    def choose(self, st):
        """Sacuvaj rezultat tek kada se zavrsi cijela iteracija."""
        start = time.perf_counter()
        self.deadline = start + min(self.time_limit, MOVE_SECONDS)
        self.nodes, self.stop = 0, False
        self.done, self.attempt, self.score = 0, 0, None
        self.killers = [[None, None] for _ in range(70)]
        self.history = {k: v // 8 for k, v in self.history.items() if v >= 8}
        if len(self.tt) >= self.tt_limit:
            self.tt.clear()
        root = legal_moves(st)
        if not root:
            self.info = "kraj partije"
            return None
        win = self.winning_move(st)
        if win is not None or len(root) == 1:
            self.info = "pobjednicki potez" if win is not None else "jedini potez"
            return win if win is not None else root[0]
        forced = self.breakthrough(st)
        if forced is not None:
            self.info = "siguran proboj"
            return forced
        s = st[7]
        threat = st[s ^ 1] & RANK[1 if s == 0 else 6]
        if threat:
            saves = [m for m in root if m < BAR and 1 << (m & 63) == threat]
            if saves:
                if len(saves) == 1:
                    self.info = "jedina odbrana"
                    return saves[0]
                root = saves
        self.ordered(st, root, None, 0)
        best = root[0]
        try:
            for depth in range(1, self.max_depth + 1):
                self.attempt = depth
                alpha, candidate = -WIN * 2, root[0]
                for i, m in enumerate(root):
                    if self.stop or time.perf_counter() >= self.deadline:
                        raise Timeout
                    child = apply(st, m)
                    if i == 0:
                        v = -self.search(child, depth - 1, -WIN * 2, WIN * 2, 1)
                    else:
                        v = -self.search(child, depth - 1, -alpha - 1, -alpha, 1)
                        if v > alpha:
                            v = -self.search(child, depth - 1, -WIN * 2, -alpha, 1)
                    if v > alpha:
                        alpha, candidate = v, m
                best, self.score, self.done = candidate, alpha, depth
                root.remove(best)
                root.insert(0, best)
                if abs(alpha) > WIN - 1000:
                    break
        except Timeout:
            pass
        self.info = (f"dubina {self.done}, pokusana {self.attempt}, "
                     f"{self.nodes:,} cvorova, ocjena {self.score}")
        return best
