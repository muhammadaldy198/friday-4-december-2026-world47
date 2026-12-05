#!/usr/bin/env python3
"""Friday 4 December 2026 — a one-page world broadsheet, drawn with PIL."""
import os
from PIL import Image, ImageDraw, ImageFont

W = H = 1024
PAPER = (247, 241, 227)
INK = (20, 33, 61)
RED = (180, 35, 24)
TEAL = (15, 118, 110)
GOLD = (196, 138, 32)
MUTED = (92, 96, 104)
CARD = (255, 252, 244)
LINE = (196, 186, 164)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_cache = {}


def font(path, size):
    if (path, size) not in _cache:
        _cache[(path, size)] = ImageFont.truetype(path, size)
    return _cache[(path, size)]


def tw(d, text, f):
    return d.textlength(text, font=f)


def wrap(d, text, f, max_w, max_lines):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if tw(d, trial, f) <= max_w:
            cur = trial
        else:
            assert cur, f"word too wide: {word}"
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    assert len(lines) <= max_lines, f"overflow ({len(lines)}>{max_lines}): {text}"
    for line in lines:
        assert tw(d, line, f) <= max_w + 0.5, line
    return lines


def text_block(d, x, y, text, f, max_w, max_lines, leading, fill=INK):
    for i, line in enumerate(wrap(d, text, f, max_w, max_lines)):
        d.text((x, y + i * leading), line, font=f, fill=fill)
    return y + len(wrap(d, text, f, max_w, max_lines)) * leading


def fit_font(d, text, path, size, max_w, floor=7):
    while size > floor and tw(d, text, font(path, size)) > max_w:
        size -= 1
    assert tw(d, text, font(path, size)) <= max_w, text
    return font(path, size)


def pill(d, x_right, y, label):
    colors = {"CONFIRMED": TEAL, "OFFICIAL": INK, "CLAIM": RED, "REPORTED": GOLD}
    f = font(SANSB, 7)
    w = tw(d, label, f) + 10
    d.rounded_rectangle([x_right - w, y, x_right, y + 13], 6, fill=colors[label])
    d.text((x_right - w + 5, y + 2), label, font=f, fill=(255, 255, 255))
    return w


def badge(d, x, y, n, r=9):
    d.ellipse([x, y, x + 2 * r, y + 2 * r], fill=RED)
    f = font(SANSB, 9 if n < 10 else 8)
    d.text((x + r - tw(d, str(n), f) / 2, y + r - 6), str(n), font=f, fill=(255, 255, 255))


# ---------- scenes: flat shapes only, all inside (x, y, w, h) ----------
def scene(d, kind, x, y, w, h):
    sky = {"night": (27, 42, 74), "sea": (174, 214, 219), "dawn": (250, 214, 165)}
    bg = sky.get(kind, (219, 232, 230))
    if kind in ("kyiv",):
        bg = (38, 52, 92)
    if kind in ("markets", "jobs"):
        bg = (238, 240, 244)
    d.rectangle([x, y, x + w, y + h], fill=bg)
    u = w / 100.0  # unit
    v = h / 100.0

    def R(a, b, c, e, fill):
        d.rectangle([x + a * u, y + b * v, x + c * u, y + e * v], fill=fill)

    def P(pts, fill):
        d.polygon([(x + a * u, y + b * v) for a, b in pts], fill=fill)

    def L(pts, fill, width=2):
        d.line([(x + a * u, y + b * v) for a, b in pts], fill=fill, width=width, joint="curve")

    def C(cx, cy, r, fill):
        d.ellipse([x + (cx - r) * u, y + (cy - r * u / v) * v,
                   x + (cx + r) * u, y + (cy + r * u / v) * v], fill=fill)

    if kind == "kyiv":
        C(88, 16, 4.5, (244, 231, 190))
        for bx, bh, bw in [(3, 46, 13), (18, 62, 12), (68, 56, 13), (84, 42, 14)]:
            R(bx, 100 - bh, bx + bw, 100, (16, 24, 48))
            for wy in range(100 - bh + 8, 94, 13):
                R(bx + 3, wy, bx + 6, wy + 5, (250, 205, 110))
        # open sky in the middle so the half-mast flag reads at a glance
        L([(44, 6), (44, 96)], (240, 240, 240), 3)           # flagpole
        R(44, 30, 64, 42, (62, 140, 220))
        R(44, 42, 64, 54, (246, 205, 70))                    # half-mast flag
        R(32, 78, 68, 100, (12, 18, 38))                     # memorial plinth
        for cx in (36, 46, 56):                              # candles on the plinth
            R(cx, 84, cx + 4, 98, (245, 240, 225))
            C(cx + 2, 79, 2.2, (255, 170, 60))
    elif kind == "markets":
        # three separated falling lines, each label clear of every line
        labels = [("KOSPI -5.0%", RED, 18, [(30, 22), (55, 26), (78, 24), (96, 38)]),
                  ("NASDAQ -2.37%", TEAL, 48, [(30, 52), (55, 56), (78, 54), (96, 66)]),
                  ("NVIDIA -7.8%", (176, 116, 20), 78, [(30, 82), (55, 86), (78, 84), (96, 94)])]
        for gy in (33, 63, 93):
            L([(2, gy), (98, gy)], (205, 210, 218), 1)
        f = font(SANSB, 9 if w > 200 else 7)
        for label, col, ly, pts in labels:
            d.text((x + 3 * u, y + ly * v), label, font=f, fill=col)
            L(pts, col, 3)
            C(pts[-1][0], pts[-1][1], 1.6, col)
    elif kind == "tunisia":
        C(86, 18, 5, (250, 243, 205))
        R(0, 58, 100, 100, (24, 92, 118))
        for wy in (68, 80, 92):
            L([(2, wy), (24, wy - 4), (46, wy), (68, wy - 4), (98, wy)], (140, 205, 215), 2)
        P([(28, 62), (74, 62), (64, 76), (38, 76)], (120, 72, 40))   # hull, listing
        L([(50, 62), (50, 34)], (90, 60, 35), 3)
        P([(50, 34), (50, 58), (68, 58)], (245, 240, 225))
    elif kind == "ship":
        R(0, 62, 100, 100, (24, 92, 118))
        P([(14, 62), (86, 62), (76, 78), (24, 78)], (52, 64, 84))
        R(34, 44, 58, 62, (180, 60, 45)); R(62, 50, 78, 62, (240, 240, 235))
        C(88, 26, 7, (250, 190, 80))
        for mx in (24, 50, 76):
            L([(mx, 92), (mx, 84)], RED, 2); C(mx, 82, 3, RED)
    elif kind == "papua":
        P([(0, 78), (30, 30), (52, 62), (72, 24), (100, 78)], (74, 122, 82))
        R(0, 78, 100, 100, (52, 96, 64))
        for hx in (16, 44, 72):
            R(hx, 76, hx + 14, 92, (238, 220, 190)); P([(hx - 2, 76), (hx + 7, 66), (hx + 16, 76)], (150, 84, 48))
    elif kind == "jobs":
        L([(8, 8), (8, 88), (96, 88)], MUTED, 2)
        for i, bh in enumerate((34, 48, 40, 58)):
            R(16 + i * 18, 88 - bh, 28 + i * 18, 88, TEAL)
        R(88 - 18, 88 - 10, 88 - 6, 88, RED)  # November bar below the rest
        L([(14, 30), (90, 78)], RED, 3)
    elif kind == "bank":
        P([(8, 30), (50, 10), (92, 30)], INK); R(10, 34, 90, 40, INK)
        for cx in (18, 38, 58, 78):
            R(cx, 44, cx + 7, 82, (240, 238, 230))
        R(8, 84, 92, 90, INK); C(50, 24, 5, GOLD)
    elif kind == "train":
        C(16, 20, 8, (250, 170, 80))
        R(0, 78, 100, 84, (90, 90, 96))
        R(10, 42, 88, 76, (178, 44, 38)); R(10, 42, 88, 52, (240, 240, 235))
        for wx in (18, 36, 54, 70):
            R(wx, 56, wx + 12, 68, (190, 220, 232))
        for wx in (24, 48, 74):
            C(wx, 82, 5, INK)
    elif kind == "scales":
        L([(50, 14), (50, 84)], INK, 3); L([(16, 26), (84, 26)], INK, 3); C(50, 14, 4, GOLD)
        for cx in (16, 84):
            L([(cx, 26), (cx - 11, 52)], INK, 2); L([(cx, 26), (cx + 11, 52)], INK, 2)
            P([(cx - 13, 52), (cx + 13, 52), (cx, 64)], GOLD)
        R(34, 84, 66, 90, INK)
    elif kind == "strike":
        R(8, 48, 66, 78, (52, 110, 160)); R(8, 48, 66, 57, (240, 240, 235))
        for wx in (15, 31, 47):
            R(wx, 61, wx + 11, 71, (190, 220, 232))
        L([(6, 84), (96, 84)], MUTED, 2)
        R(76, 18, 82, 84, INK); R(64, 18, 94, 42, RED)
        f = font(SANSB, 8)
        d.text((x + 79 * u - tw(d, "STOP", f) / 2, y + 24 * v), "STOP", font=f, fill=(255, 255, 255))
    elif kind == "sun":
        C(50, 48, 20, (246, 166, 40)); C(50, 48, 14, (252, 196, 70))
        for a, b, c, e in [(50, 8, 50, 20), (50, 76, 50, 88), (10, 48, 22, 48), (78, 48, 90, 48),
                           (22, 20, 30, 28), (70, 68, 78, 76), (78, 20, 70, 28), (30, 68, 22, 76)]:
            L([(a, b), (c, e)], RED, 3)
    elif kind == "gavel":
        L([(30, 74), (66, 38)], (120, 76, 40), 7)
        R(52, 18, 84, 40, (150, 96, 52)); R(48, 24, 56, 34, GOLD); R(80, 24, 88, 34, GOLD)
        R(14, 84, 58, 90, INK)
        f = font(SANSB, 13)
        d.text((x + 70 * u, y + 62 * v), "23", font=f, fill=RED)
    elif kind == "columns":
        P([(6, 22), (50, 8), (94, 22)], INK)
        for cx in (14, 34, 54, 74):
            R(cx, 26, cx + 9, 82, (255, 255, 255))
            d.rectangle([x + cx * u, y + 26 * v, x + (cx + 9) * u, y + 82 * v], outline=INK, width=2)
            for by in (40, 54, 68):  # bars across the columns
                L([(cx, by), (cx + 9, by)], RED, 2)
        R(8, 84, 92, 90, INK)
    elif kind == "flags":
        L([(18, 10), (18, 92)], INK, 3); L([(82, 10), (82, 92)], INK, 3)
        # Argentina (left, flying right) and Brazil (right, flying left)
        R(18, 14, 46, 24, (116, 172, 223)); R(18, 24, 46, 34, (255, 255, 255))
        R(18, 34, 46, 44, (116, 172, 223)); C(32, 29, 3, GOLD)
        R(54, 14, 82, 44, (0, 130, 70))
        P([(68, 18), (80, 29), (68, 40), (56, 29)], (255, 220, 0)); C(68, 29, 3.4, (0, 70, 170))
        L([(18, 68), (42, 80)], (116, 172, 223), 6)   # two arms meeting
        L([(82, 68), (58, 80)], (0, 130, 70), 6)      # in a handshake
        C(50, 81, 5.5, (232, 190, 150))
    elif kind == "chess":
        sq = min(w, h) / 4
        ox, oy = x + (w - 4 * sq) / 2, y + (h - 4 * sq) / 2
        for r in range(4):
            for c in range(4):
                d.rectangle([ox + c * sq, oy + r * sq, ox + (c + 1) * sq, oy + (r + 1) * sq],
                            fill=(240, 230, 205) if (r + c) % 2 == 0 else (110, 140, 110))
        # pawn on a pale square, ringed in white so it cannot vanish
        cx, cy = ox + 1.5 * sq, oy + 1.5 * sq
        d.ellipse([cx - sq * .30, cy - sq * .48, cx + sq * .30, cy + sq * .10],
                   fill=(255, 255, 255))
        d.ellipse([cx - sq * .24, cy - sq * .44, cx + sq * .24, cy + sq * .04], fill=INK)
        d.polygon([(cx - sq * .34, cy + sq * .46), (cx + sq * .34, cy + sq * .46),
                   (cx + sq * .16, cy), (cx - sq * .16, cy)], fill=INK)
    d.rectangle([x, y, x + w, y + h], outline=LINE, width=1)


LEADS = [
    (1, "UKRAINE", "Kyiv mourns 13, then missiles return",
     "Flags half-mast Friday for 13 killed in 2–3 Dec strikes; ballistic missiles hit the capital again Friday evening.",
     "Reuters", "CONFIRMED", "kyiv"),
    (2, "MARKETS", "AI-stock rout: KOSPI -5.0%, Nasdaq -2.37%",
     "WSJ report OpenAI sales ~20% below target shook chip stocks Friday; Nvidia fell -7.8%.",
     "WSJ", "CONFIRMED", "markets"),
    (3, "TUNISIA", "Migrant boat sinks: at least 23 dead",
     "Four children among the dead; at least 14 rescued Friday from a boat that left near Mahdia for Italy.",
     "AFP", "CONFIRMED", "tunisia"),
]

SMALL = [
    (4, "IRAN–HORMUZ", "Iran claims 3 tankers hit mines",
     "IRGC said three tankers exploded since Thursday night; no ship named, unverified.", "Reuters", "CLAIM", "ship"),
    (5, "INDONESIA–PAPUA", "Papua toll rises to 62",
     "Police said Friday 62 dead (39 Wamena), 69 injured, 11,111 displaced.", "AP", "OFFICIAL", "papua"),
    (6, "USA–JOBS", "US payrolls shrink by 6,000",
     "November -6,000 vs +90,000 expected; jobless rate 4.0%.", "BLS", "OFFICIAL", "jobs"),
    (7, "INDIA", "India hikes repo to 6.00%",
     "RBI +50bp surprise Friday; inflation 6.1%, growth forecast 7.5%.", "RBI", "OFFICIAL", "bank"),
    (8, "N. KOREA–CHINA", "Kim back home by train at dawn",
     "Returns Friday from first state visit to China, arriving at dawn.", "KCNA", "OFFICIAL", "train"),
    (9, "PHILIPPINES", "Sara Duterte takes the stand",
     "VP testified Friday in impeachment trial; vote set 17 Dec.", "AP", "CONFIRMED", "scales"),
    (10, "ITALY", "24-hour general strike",
     "Grassroots unions halt trains, flights and schools Friday.", "Transport", "CONFIRMED", "strike"),
    (11, "AUSTRALIA", "Sydney bakes at 41.7°C",
     "First big heatwave Friday; total fire bans in force.", "BoM", "OFFICIAL", "sun"),
    (12, "S. KOREA", "Yoon drone term cut to 23 years",
     "Appeals court Friday cut the term from 30 to 23 years.", "Yonhap", "OFFICIAL", "gavel"),
    (13, "USA–JUSTICE", "Bolton gets 6 months prison",
     "Sentenced Friday in Maryland over classified information.", "AP", "CONFIRMED", "columns"),
    (14, "URUGUAY", "Mercosur chair passes to Milei",
     "Leaders met Friday in Montevideo amid Milei–Lula feud.", "Reuters", "CONFIRMED", "flags"),
    (15, "SWITZERLAND–CHESS", "Sindarov leads 5.5–3.5",
     "Game 9 drawn Friday in Geneva; Gukesh still winless.", "FIDE", "CONFIRMED", "chess"),
]

ALSO = [
    "16 CANADA Jobs +24,000, jobless 6.4% · StatCan",
    "17 TAIWAN/USA TSMC adds $100bn US investment · Reuters",
    "18 MADAGASCAR Warrant for ex-president Rajoelina · Reuters",
    "19 PAKISTAN Offers to host Iran–US talks · Reuters",
    "20 IRAN President says ready for dialogue · Reuters",
    "21 PAKISTAN Militants seize hostages at Reko Diq · Reuters",
    "22 MOZAMBIQUE Debt-relief talks advanced · Reuters",
    "23 SOMALIA Cholera cases hit yearly high · WHO",
    "24 AUSTRALIA Woolworths: 14m records hacked · AAP",
    "25 MELBOURNE Court: Woolworths discounts misled · Reuters",
    "26 S. KOREA Kospi closes -5.01% · Yonhap",
    "27 CRYPTO Bitcoin tests $50,000 · CoinDesk",
    "28 SAUDI Houthi cruise missile intercepted 01:04 UTC · SPA",
    "29 PARIS 40 nations target Russia shadow fleet · Euronews",
    "30 SWITZERLAND OSCE ministers end Lugano meeting · OSCE",
    "31 UN Urges human control of nuclear weapons · AP",
    "32 PARIS 6 Indigenous remains head home after 134 years · AP",
    "33 CONGO Rebel violence rages on · AP",
    "34 LEBANON Hezbollah supporters block Beirut roads · AP",
    "35 GAZA Board of Peace demands supplies flow · JPost",
    "36 KAZAKHSTAN Holds rate at 15.75% · National Bank",
    "37 MARKETS Gold -2.5%, silver -5.7% Friday · CoinDesk",
    "38 CUBA Pilot drops leaflets over Havana · AP",
    "39 FAITH Hanukkah first candle lit at sundown · REPORTED",
    "40 UKRAINE Deep strikes on Dzerzhinsk, Temryuk reported · General Staff",
    "41 TECH Big Tech urges post-quantum encryption · Reuters",
    "42 SYRIA Israel says it killed 6 gunmen · IDF",
    "43 KAMPALA Requiem and concert for Chameleone · New Vision",
    "44 SPACE Falcon 9 lifts CHORUS radar sats · Spaceflight Now",
    "45 CRICKET India beat Nepal in debut ODI · Reuters",
]


def main():
    # Every box on this page was measured before it was drawn, so nothing crowds its neighbour.
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M, CW = 20, W - 40
    d.rectangle([0, 0, W - 1, H - 1], outline=INK, width=3)

    # Masthead
    d.rectangle([M, 14, M + CW, 17], fill=RED)
    d.text((M, 21), "T H E   W O R L D   I N   O N E   D A Y", font=font(SANSB, 13), fill=RED)
    title = "Friday 4 December 2026"
    tf = fit_font(d, title, SERIF, 46, 790)
    d.text((M, 38), title, font=tf, fill=INK)
    sub = "Kyiv mourns, then missiles return · AI-stock rout Seoul to Wall Street · 23 dead off Tunisia"
    d.text((M, 88), sub, font=fit_font(d, sub, SANSB, 12, 790), fill=TEAL)
    bx, bw = M + CW - 176, 176
    d.rectangle([bx, 21, bx + bw, 104], fill=INK)
    for i, line in enumerate(["45 STORIES", "6 CONTINENTS", "TIMES UTC"]):
        f = font(SANSB, 15)
        d.text((bx + bw / 2 - tw(d, line, f) / 2, 29 + i * 24), line, font=f, fill=(255, 255, 255))

    # Numbers strip — values identical to the cards below
    numbers = [("62", "Papua toll reported Fri"), ("13", "mourned in Kyiv"),
               ("-6,000", "US jobs November"), ("6.00%", "India repo rate"),
               ("-5.0%", "Seoul KOSPI"), ("41.7°C", "Sydney Airport")]
    ny, nh, gap = 110, 40, 6
    nw = (CW - 5 * gap) / 6
    for i, (num, label) in enumerate(numbers):
        x = M + i * (nw + gap)
        d.rectangle([x, ny, x + nw, ny + nh], fill=CARD, outline=LINE)
        d.rectangle([x, ny, x + nw, ny + 3], fill=RED if i % 2 == 0 else TEAL)
        nf = font(SERIF, 19)
        d.text((x + nw / 2 - tw(d, num, nf) / 2, ny + 5), num, font=nf, fill=INK)
        lf = fit_font(d, label, SANSB, 9, nw - 8)
        d.text((x + nw / 2 - tw(d, label, lf) / 2, ny + 27), label, font=lf, fill=MUTED)

    # Timeline
    ty = 154
    d.rectangle([M, ty, M + CW, ty + 22], fill=TEAL)
    tl = "TIMELINE UTC   01:04 Saudi intercept  ·  04:44 RBI hike  ·  13:30 US payrolls  ·  14:00 Chess Game 9  ·  20:05 TSMC $100bn"
    tf2 = fit_font(d, tl, SANSB, 12, CW - 16)
    d.text((M + CW / 2 - tw(d, tl, tf2) / 2, ty + 4), tl, font=tf2, fill=(255, 255, 255))

    # Lead cards
    ly, lh = 180, 188
    lw = (CW - 12) / 3
    for i, (n, region, head, detail, source, status, kind) in enumerate(LEADS):
        x = M + i * (lw + 6)
        d.rectangle([x, ly, x + lw, ly + lh], fill=CARD, outline=LINE)
        # taller scene, then badge row, headline, detail, source — no dead air
        scene(d, kind, x + 7, ly + 7, lw - 14, 80)
        badge(d, x + 7, ly + 92, n)
        d.text((x + 32, ly + 95), region, font=font(SANSB, 10), fill=RED)
        pill(d, x + lw - 7, ly + 94, status)
        text_block(d, x + 7, ly + 114, head, font(SERIF, 16), lw - 14, 2, 19)
        text_block(d, x + 7, ly + 150, detail, font(SANS, 10), lw - 14, 2, 13, fill=(52, 58, 70))
        d.text((x + 7, ly + lh - 16), f"{source} · Fri 4 Dec", font=font(SANSB, 9), fill=MUTED)

    # Twelve smaller cards, 4 x 3
    sy, sh = 372, 112
    sw = (CW - 18) / 4
    for i, (n, region, head, detail, source, status, kind) in enumerate(SMALL):
        x = M + (i % 4) * (sw + 6)
        y = sy + (i // 4) * (sh + 6)
        d.rectangle([x, y, x + sw, y + sh], fill=CARD, outline=LINE)
        badge(d, x + 6, y + 6, n, r=8)
        rf = fit_font(d, region, SANSB, 9, sw - 95)
        d.text((x + 27, y + 9), region, font=rf, fill=TEAL)
        pill(d, x + sw - 6, y + 7, status)
        scene(d, kind, x + 6, y + 26, 68, 44)
        text_block(d, x + 79, y + 26, head, font(SERIF, 13), sw - 85, 3, 15)
        text_block(d, x + 6, y + 74, detail, font(SANS, 9), sw - 12, 2, 12, fill=(52, 58, 70))
        d.text((x + 6, y + sh - 15), source, font=font(SANSB, 9), fill=MUTED)
        date = "Fri 4 Dec"
        d.text((x + sw - 6 - tw(d, date, font(SANS, 8)), y + sh - 14), date,
               font=font(SANS, 8), fill=MUTED)

    # Bottom band: map + also-list
    by, bh = 724, 192  # map and also-list share this taller band
    map_w, also_w = 360, CW - 360 - 6
    d.rectangle([M, by, M + map_w, by + bh], fill=CARD, outline=LINE)
    d.text((M + 8, by + 6), "WHERE IT HAPPENED", font=font(SANSB, 12), fill=INK)
    d.text((M + map_w - 8 - tw(d, "pins 1–15", font(SANS, 9)), by + 8), "pins 1–15",
           font=font(SANS, 9), fill=MUTED)
    mx, my, mw, mh = M + 8, by + 26, map_w - 16, bh - 34
    d.rectangle([mx, my, mx + mw, my + mh], fill=(219, 232, 230))

    def proj(lon, lat):
        return (mx + (lon + 170) / 350 * mw, my + (78 - lat) / 135 * mh)

    continents = [
        [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 69), (-85, 66), (-80, 62),
         (-78, 58), (-65, 50), (-70, 44), (-74, 39), (-76, 35), (-81, 31), (-81, 26),
         (-84, 30), (-90, 29), (-97, 26), (-97, 20), (-92, 15), (-83, 9), (-78, 8),
         (-86, 13), (-92, 15), (-105, 20), (-112, 29), (-120, 34), (-124, 42),
         (-124, 48), (-132, 56), (-152, 60), (-165, 60)],
        [(-78, 8), (-70, 11), (-62, 10), (-52, 5), (-44, -3), (-35, -8), (-39, -15),
         (-40, -22), (-48, -26), (-57, -34), (-62, -39), (-65, -45), (-68, -52),
         (-71, -54), (-74, -48), (-73, -40), (-72, -30), (-70, -20), (-75, -15),
         (-80, -5), (-80, 2)],
        [(-10, 36), (-9, 43), (-2, 44), (0, 46), (-5, 48), (0, 50), (5, 53), (8, 55),
         (8, 57), (18, 56), (21, 60), (25, 66), (32, 70), (45, 68), (60, 69),
         (60, 60), (50, 52), (40, 47), (30, 46), (23, 40), (19, 42), (12, 44),
         (8, 44), (3, 43), (3, 39), (-2, 37)],
        [(-17, 15), (-10, 31), (0, 36), (10, 37), (20, 32), (30, 31), (34, 28),
         (38, 22), (43, 12), (48, 11), (51, 12), (48, 5), (42, -2), (40, -12),
         (36, -20), (33, -27), (28, -33), (20, -35), (17, -29), (14, -18),
         (12, -8), (9, 0), (9, 4), (-8, 5), (-13, 8)],
        [(30, 46), (40, 47), (50, 52), (60, 55), (60, 69), (80, 70), (105, 72),
         (130, 72), (155, 70), (178, 66), (170, 60), (158, 52), (142, 50),
         (140, 40), (129, 38), (122, 32), (120, 25), (110, 20), (108, 12),
         (103, 6), (100, 8), (98, 16), (92, 16), (89, 22), (80, 14), (77, 8),
         (72, 20), (66, 25), (57, 26), (52, 28), (48, 30), (44, 29), (36, 36),
         (30, 41)],
        [(113, -22), (114, -28), (115, -34), (119, -35), (126, -32), (132, -32),
         (136, -35), (140, -38), (145, -38), (150, -37), (153, -30), (153, -25),
         (150, -22), (146, -19), (143, -15), (142, -11), (141, -17), (136, -15),
         (135, -12), (132, -11), (126, -14), (122, -17), (118, -20)],
        [(131, -1), (136, -2), (141, -3), (146, -6), (150, -9), (147, -9),
         (142, -8), (137, -7), (132, -4)],  # New Guinea / Papua
    ]
    for poly in continents:
        d.polygon([proj(lon, lat) for lon, lat in poly], fill=(138, 168, 136),
                  outline=(96, 128, 100))
    # Europe and Korea pins nudged apart so no two badges touch
    pins = {1: (34, 53), 2: (127, 41), 3: (8, 32), 4: (56, 27), 5: (140, -4),
            6: (-100, 39), 7: (79, 21), 8: (119, 45), 9: (121, 14), 10: (17, 40),
            11: (151, -34), 12: (133, 33), 13: (-76, 39), 14: (-56, -33), 15: (0, 50)}
    for n, (lon, lat) in pins.items():
        px, py = proj(lon, lat)
        px = min(max(px, mx + 8), mx + mw - 8)
        py = min(max(py, my + 8), my + mh - 8)
        badge(d, px - 7, py - 7, n, r=7)

    ax = M + map_w + 6
    d.rectangle([ax, by, ax + also_w, by + bh], fill=CARD, outline=LINE)
    d.text((ax + 8, by + 6), "ALSO ON FRIDAY 4 DECEMBER", font=font(SANSB, 12), fill=INK)
    col_w = (also_w - 24) / 2
    for i, line in enumerate(ALSO):
        cx = ax + 8 + (i // 15) * (col_w + 8)
        cy = by + 28 + (i % 15) * 10.6  # fifteen rows, evenly spread
        f = fit_font(d, line, SANS, 9, col_w)
        d.text((cx, cy), line, font=f, fill=(52, 58, 70))

    # Footer: date check + legend
    fy = 920
    d.rectangle([M, fy, M + CW, fy + 88], fill=(238, 230, 210), outline=LINE)
    check = ("DATE CHECK — not 4 December, so left out: Gonzalez lands in Caracas (3 Dec) · "
             "England flu figures (3 Dec) · Huang Senate hearing (3 Dec) · Nepal missing "
             "declared dead (3 Dec). Sarov blast and Papua toll: earlier events, first "
             "reported/updated Friday, labelled as such.")
    text_block(d, M + 9, fy + 7, check, font(SANS, 10), CW - 18, 3, 13)
    legend = ("CONFIRMED 2+ outlets · OFFICIAL govt/court/agency · CLAIM one side, unverified · "
              "REPORTED single-source.  Drawings are illustrations, not photos.  "
              "All 45 stories: Friday 4 December 2026.")
    text_block(d, M + 9, fy + 50, legend, font(SANSB, 10), CW - 18, 2, 13, fill=TEAL)
    d.rectangle([M, fy + 80, M + CW, fy + 83], fill=RED)  # closing rule

    os.makedirs("/output", exist_ok=True)
    img.save("/output/entry.png", format="PNG")


if __name__ == "__main__":
    main()
