"""Fine music styles (deathcore, metalcore, pop punk, salsa romántica…).

A broad family ("Metal") is too coarse: someone listening to symphonic
deathcore doesn't want heavy metal ballads, and a pop punk fan doesn't want
hardcore. Each style belongs to a family and to a cluster of close styles;
how well two songs go together comes from that tree:

    same style 1.0 · same cluster 0.85 · neighbour clusters 0.7
    a family named without detail ("metal") 0.6 · same family 0.45
    neighbour families 0.3 · anything else 0

"Keep" shows 0.7 and up. Words are matched in English and Spanish, longest
first, so "symphonic deathcore" is never read as "death" or "core".
"""
from __future__ import annotations

import re

# key, family, cluster, Spanish label, English label, words (lower case)
DEFS = [
    # ---- metal
    ("symphonic deathcore", "Metal", "extreme", "Deathcore sinfónico", "Symphonic deathcore",
     ["symphonic deathcore", "deathcore sinfónico", "deathcore sinfonico"]),
    ("blackened deathcore", "Metal", "extreme", "Blackened deathcore", "Blackened deathcore",
     ["blackened deathcore"]),
    ("deathcore", "Metal", "extreme", "Deathcore", "Deathcore", ["deathcore", "death core"]),
    ("melodic death metal", "Metal", "extreme", "Death metal melódico", "Melodic death metal",
     ["melodic death metal", "death metal melódico", "death metal melodico", "melodeath"]),
    ("technical death metal", "Metal", "extreme", "Death metal técnico", "Technical death metal",
     ["technical death metal", "brutal death metal", "death metal técnico", "slam"]),
    ("death metal", "Metal", "extreme", "Death metal", "Death metal", ["death metal", "death-metal"]),
    ("symphonic black metal", "Metal", "extreme", "Black metal sinfónico", "Symphonic black metal",
     ["symphonic black metal", "black metal sinfónico"]),
    ("black metal", "Metal", "extreme", "Black metal", "Black metal", ["black metal", "blackgaze"]),
    ("grindcore", "Metal", "extreme", "Grindcore", "Grindcore", ["grindcore", "goregrind", "grind"]),
    ("extreme metal", "Metal", "extreme", "Metal extremo", "Extreme metal", ["extreme metal", "metal extremo"]),
    ("metalcore", "Metal", "core", "Metalcore", "Metalcore",
     ["melodic metalcore", "metalcore", "metal core", "easycore", "nu metalcore", "electronicore"]),
    ("mathcore", "Metal", "core", "Mathcore", "Mathcore", ["mathcore"]),
    ("djent", "Metal", "progressive", "Djent", "Djent", ["djent"]),
    ("post-hardcore", "Punk", "emo", "Post-hardcore", "Post-hardcore", ["post-hardcore", "post hardcore", "screamo"]),
    ("thrash metal", "Metal", "thrash", "Thrash metal", "Thrash metal", ["thrash metal", "thrash", "speed metal"]),
    ("groove metal", "Metal", "thrash", "Groove metal", "Groove metal", ["groove metal"]),
    ("nu metal", "Metal", "nu", "Nu metal", "Nu metal", ["nu metal", "nu-metal", "rap metal", "rapcore"]),
    ("alternative metal", "Metal", "nu", "Metal alternativo", "Alternative metal",
     ["alternative metal", "metal alternativo"]),
    ("industrial metal", "Metal", "nu", "Metal industrial", "Industrial metal",
     ["industrial metal", "metal industrial", "neue deutsche härte"]),
    ("symphonic metal", "Metal", "symphonic", "Metal sinfónico", "Symphonic metal",
     ["symphonic metal", "metal sinfónico", "metal sinfonico", "operatic metal"]),
    ("gothic metal", "Metal", "symphonic", "Metal gótico", "Gothic metal", ["gothic metal", "metal gótico"]),
    ("folk metal", "Metal", "symphonic", "Folk metal", "Folk metal", ["folk metal", "viking metal", "pagan metal"]),
    ("power metal", "Metal", "classic", "Power metal", "Power metal", ["power metal"]),
    ("heavy metal", "Metal", "classic", "Heavy metal", "Heavy metal",
     ["heavy metal", "nwobhm", "traditional heavy metal"]),
    ("glam metal", "Metal", "classic", "Glam metal", "Glam metal", ["glam metal", "hair metal", "pop metal"]),
    ("doom metal", "Metal", "doom", "Doom metal", "Doom metal",
     ["doom metal", "sludge metal", "sludge", "stoner metal", "funeral doom"]),
    ("progressive metal", "Metal", "progressive", "Metal progresivo", "Progressive metal",
     ["progressive metal", "metal progresivo"]),
    ("metal", "Metal", "", "Metal", "Metal", ["metal"]),
    # ---- punk
    ("hardcore punk", "Punk", "hardcore", "Hardcore punk", "Hardcore punk",
     ["hardcore punk", "melodic hardcore", "beatdown hardcore", "crossover thrash", "youth crew", "hardcore"]),
    ("crust punk", "Punk", "hardcore", "Crust punk", "Crust punk", ["crust punk", "d-beat", "crust"]),
    ("pop punk", "Punk", "poppunk", "Pop punk", "Pop punk", ["pop punk", "pop-punk", "neon pop punk"]),
    ("skate punk", "Punk", "poppunk", "Skate punk", "Skate punk", ["skate punk", "melodic punk", "hardcore melódico"]),
    ("emo", "Punk", "emo", "Emo", "Emo", ["emo pop", "midwest emo", "emo"]),
    ("ska punk", "Punk", "skapunk", "Ska punk", "Ska punk", ["ska punk", "ska-punk", "ska core", "ska-core"]),
    ("street punk", "Punk", "classic", "Punk callejero", "Street punk", ["street punk", "oi!", "anarcho-punk"]),
    ("punk", "Punk", "", "Punk", "Punk", ["punk rock", "punk"]),
    # ---- rock
    ("post-grunge", "Rock", "alternative", "Post-grunge", "Post-grunge", ["post-grunge", "post grunge"]),
    ("grunge", "Rock", "alternative", "Grunge", "Grunge", ["grunge"]),
    ("alternative rock", "Rock", "alternative", "Rock alternativo", "Alternative rock",
     ["alternative rock", "rock alternativo", "alt-rock", "alternative"]),
    ("indie rock", "Rock", "indie", "Indie rock", "Indie rock", ["indie rock", "rock indie", "britpop", "garage rock revival"]),
    ("post-punk", "Rock", "indie", "Post-punk", "Post-punk", ["post-punk", "post punk", "darkwave", "gothic rock"]),
    ("rock en español", "Rock", "latin", "Rock en español", "Rock en español",
     ["rock en español", "rock en espanol", "rock latino", "latin rock", "rock argentino", "rock nacional"]),
    ("hard rock", "Rock", "classic", "Hard rock", "Hard rock", ["hard rock", "glam rock", "arena rock"]),
    ("classic rock", "Rock", "classic", "Rock clásico", "Classic rock",
     ["classic rock", "rock clásico", "rock and roll", "rock & roll", "blues rock", "southern rock", "rockabilly"]),
    ("progressive rock", "Rock", "progressive", "Rock progresivo", "Progressive rock",
     ["progressive rock", "rock progresivo", "art rock", "post-rock", "psychedelic rock", "rock psicodélico", "space rock"]),
    ("pop rock", "Rock", "poprock", "Pop rock", "Pop rock", ["pop rock", "pop-rock", "soft rock", "power pop"]),
    ("rock", "Rock", "", "Rock", "Rock", ["rock"]),
    # ---- electronic
    ("synthwave", "Electrónica", "synth", "Synthwave", "Synthwave", ["synthwave", "retrowave", "outrun", "synth-pop", "synthpop"]),
    ("dubstep", "Electrónica", "bass", "Dubstep", "Dubstep", ["dubstep", "brostep", "riddim"]),
    ("drum and bass", "Electrónica", "bass", "Drum and bass", "Drum and bass", ["drum and bass", "drum & bass", "jungle", "dnb"]),
    ("techno", "Electrónica", "club", "Techno", "Techno", ["techno"]),
    ("house", "Electrónica", "club", "House", "House", ["deep house", "tech house", "progressive house", "house"]),
    ("trance", "Electrónica", "club", "Trance", "Trance", ["trance"]),
    ("edm", "Electrónica", "edm", "EDM", "EDM", ["edm", "electro house", "big room", "electronic dance"]),
    ("ambient", "Electrónica", "ambient", "Ambient", "Ambient", ["ambient", "downtempo", "chillout", "lo-fi", "trip hop"]),
    ("electronic", "Electrónica", "", "Electrónica", "Electronic", ["electronic", "electrónica", "electronica", "electro"]),
    # ---- hip hop / urban
    ("drill", "Hip hop", "trap", "Drill", "Drill", ["uk drill", "drill"]),
    ("trap", "Hip hop", "trap", "Trap", "Trap", ["cloud rap", "emo rap", "mumble rap", "trap"]),
    ("rap en español", "Hip hop", "spanish", "Rap en español", "Spanish-language rap",
     ["rap en español", "rap español", "hip hop en español", "rap latino", "hip hop latino", "rap argentino",
      "rap colombiano", "rap mexicano", "rap chileno", "freestyle rap"]),
    ("gangsta rap", "Hip hop", "gangsta", "Gangsta rap", "Gangsta rap", ["gangsta rap", "g-funk", "west coast hip hop", "horrorcore"]),
    ("grime", "Hip hop", "uk", "Grime", "Grime", ["grime", "uk hip hop", "british hip hop"]),
    ("boom bap", "Hip hop", "classic", "Boom bap", "Boom bap",
     ["boom bap", "conscious hip hop", "hip hop underground", "underground hip hop", "rap consciente", "old school hip hop",
      "golden age hip hop", "east coast hip hop", "jazz rap", "alternative hip hop"]),
    ("hip hop", "Hip hop", "", "Hip hop / rap", "Hip hop / rap", ["hip hop", "hip-hop", "rap", "rapero", "rapper"]),
    ("latin trap", "Reggaetón", "urbano", "Trap latino", "Latin trap", ["latin trap", "trap latino"]),
    ("dembow", "Reggaetón", "urbano", "Dembow", "Dembow", ["dembow"]),
    ("reggaeton", "Reggaetón", "urbano", "Reguetón", "Reggaeton",
     ["reggaeton", "reggaetón", "reguetón", "regueton", "música urbana", "urbano latino", "latin urban", "perreo"]),
    # ---- latin
    ("salsa", "Salsa", "salsa", "Salsa", "Salsa", ["salsa romántica", "salsa dura", "salsa", "son cubano", "timba"]),
    ("merengue", "Merengue", "merengue", "Merengue", "Merengue", ["merengue"]),
    ("bachata", "Bachata", "bachata", "Bachata", "Bachata", ["bachata"]),
    ("champeta", "Cumbia", "caribe", "Champeta", "Champeta", ["champeta"]),
    ("cumbia", "Cumbia", "cumbia", "Cumbia", "Cumbia", ["cumbia", "porro", "música tropical colombiana"]),
    ("vallenato", "Vallenato", "vallenato", "Vallenato", "Vallenato", ["vallenato"]),
    ("bolero", "Bolero", "bolero", "Bolero", "Bolero", ["bolero", "trova", "nueva trova"]),
    ("regional mexicano", "Música latina", "mexicano", "Regional mexicano", "Regional Mexican",
     ["regional mexicano", "regional mexican", "ranchera", "mariachi", "corridos", "banda sinaloense", "norteño", "grupero"]),
    ("tango", "Música latina", "tango", "Tango", "Tango", ["tango"]),
    # ---- Brazil (and the Iberian neighbours)
    ("bossa nova", "Música latina", "bossa", "Bossa nova", "Bossa nova", ["bossa nova", "bossanova"]),
    ("mpb", "Música latina", "bossa", "MPB", "MPB",
     ["música popular brasileira", "musica popular brasileira", "brazilian popular music", "mpb", "tropicália", "tropicalia"]),
    ("samba", "Música latina", "samba", "Samba", "Samba", ["samba-enredo", "samba de roda", "samba", "pagode", "choro"]),
    ("axé", "Música latina", "samba", "Axé", "Axé", ["axé music", "axé"]),
    ("forró", "Música latina", "forro", "Forró", "Forró", ["forró", "forro", "baião", "xote"]),
    ("sertanejo", "Música latina", "sertanejo", "Sertanejo", "Sertanejo",
     ["sertanejo universitário", "música sertaneja", "sertanejo"]),
    ("funk carioca", "Hip hop", "brfunk", "Funk carioca", "Brazilian funk",
     ["funk carioca", "baile funk", "brazilian funk", "funk brasileiro", "funk ostentação"]),
    ("flamenco", "Música latina", "flamenco", "Flamenco", "Flamenco", ["flamenco", "rumba flamenca", "nuevo flamenco"]),
    ("fado", "Folk", "fado", "Fado", "Fado", ["fado"]),
    ("latin pop", "Pop", "latin", "Pop latino", "Latin pop", ["latin pop", "pop latino", "balada", "latin ballad", "balada romántica"]),
    ("tropical", "Música latina", "caribe", "Tropical", "Tropical", ["tropical"]),
    ("latin", "Música latina", "", "Música latina", "Latin", ["música latina", "latin music", "latin"]),
    # ---- pop and the rest
    ("christian", "Pop", "christian", "Música cristiana", "Christian music",
     ["christian", "cristiana", "cristiano", "worship", "gospel", "música góspel", "ccm"]),
    ("k-pop", "Pop", "kpop", "K-pop", "K-pop", ["k-pop", "kpop"]),
    ("dance pop", "Pop", "dance", "Dance pop", "Dance pop", ["dance-pop", "dance pop", "electropop"]),
    ("indie pop", "Pop", "indie", "Indie pop", "Indie pop", ["indie pop", "dream pop", "bedroom pop"]),
    ("asian pop", "Pop", "asia", "Pop asiático", "Asian pop",
     ["mandopop", "cantopop", "c-pop", "j-pop", "chinese pop", "taiwanese pop", "hong kong pop"]),
    ("pop", "Pop", "", "Pop", "Pop", ["pop"]),
    ("r&b", "R&B", "rnb", "R&B", "R&B", ["contemporary r&b", "rhythm and blues", "r&b", "rnb", "neo soul"]),
    ("soul", "Soul & Funk", "soul", "Soul", "Soul", ["soul", "motown"]),
    ("funk", "Soul & Funk", "funk", "Funk", "Funk", ["funk"]),
    ("disco", "Disco", "disco", "Disco", "Disco", ["música disco", "disco music", "nu-disco", "disco"]),
    ("jazz", "Jazz", "jazz", "Jazz", "Jazz", ["jazz", "bebop", "swing"]),
    ("blues", "Blues", "blues", "Blues", "Blues", ["blues"]),
    ("reggae", "Reggae", "reggae", "Reggae", "Reggae", ["reggae", "dub", "dancehall", "roots reggae"]),
    ("ska", "Ska", "ska", "Ska", "Ska", ["ska"]),
    ("country", "Country", "country", "Country", "Country", ["country music", "música country", "country"]),
    ("folk", "Folk", "folk", "Folk", "Folk", ["folk", "singer-songwriter", "cantautor", "música andina"]),
    ("classical", "Clásica", "classical", "Clásica", "Classical",
     ["classical", "clásica", "música clásica", "opera", "ópera", "orchestral", "soundtrack", "banda sonora", "film score"]),
]
BY_KEY = {d[0]: d for d in DEFS}
FAMILY = {d[0]: d[1] for d in DEFS}

# clusters that sit next to each other (inside a family or across families)
NEAR = {
    ("Metal", "extreme"): {("Metal", "core"), ("Metal", "thrash"), ("Metal", "doom")},
    ("Metal", "core"): {("Metal", "extreme"), ("Metal", "nu"), ("Metal", "progressive"), ("Punk", "emo"),
                        ("Punk", "hardcore")},
    ("Metal", "thrash"): {("Metal", "extreme"), ("Metal", "classic"), ("Punk", "hardcore")},
    ("Metal", "classic"): {("Metal", "thrash"), ("Metal", "symphonic"), ("Rock", "classic")},
    ("Metal", "symphonic"): {("Metal", "classic")},
    ("Metal", "nu"): {("Metal", "core"), ("Rock", "alternative")},
    ("Metal", "doom"): {("Metal", "extreme")},
    ("Metal", "progressive"): {("Metal", "core"), ("Rock", "progressive")},
    ("Punk", "hardcore"): {("Punk", "classic"), ("Metal", "core"), ("Metal", "thrash")},
    ("Punk", "poppunk"): {("Punk", "classic"), ("Punk", "emo"), ("Punk", "skapunk"), ("Rock", "poprock")},
    ("Punk", "emo"): {("Punk", "poppunk"), ("Metal", "core")},
    ("Punk", "skapunk"): {("Punk", "poppunk"), ("Ska", "ska")},
    ("Punk", "classic"): {("Punk", "hardcore"), ("Punk", "poppunk"), ("Rock", "indie")},
    ("Rock", "alternative"): {("Rock", "indie"), ("Rock", "latin"), ("Metal", "nu"), ("Rock", "poprock")},
    ("Rock", "indie"): {("Rock", "alternative"), ("Punk", "classic"), ("Pop", "indie")},
    ("Rock", "latin"): {("Rock", "alternative"), ("Rock", "poprock")},
    ("Rock", "classic"): {("Metal", "classic"), ("Rock", "progressive"), ("Blues", "blues")},
    ("Rock", "progressive"): {("Rock", "classic"), ("Metal", "progressive")},
    ("Rock", "poprock"): {("Rock", "alternative"), ("Rock", "latin"), ("Punk", "poppunk"), ("Pop", "")},
    ("Electrónica", "club"): {("Electrónica", "edm")},
    ("Electrónica", "edm"): {("Electrónica", "club"), ("Electrónica", "bass"), ("Pop", "dance")},
    ("Electrónica", "bass"): {("Electrónica", "edm")},
    ("Electrónica", "synth"): {("Rock", "indie"), ("Pop", "dance")},
    ("Hip hop", "trap"): {("Hip hop", "classic"), ("Reggaetón", "urbano"), ("Hip hop", "gangsta"), ("Hip hop", "uk")},
    ("Hip hop", "classic"): {("Hip hop", "trap"), ("Hip hop", "spanish"), ("Hip hop", "gangsta")},
    ("Hip hop", "spanish"): {("Hip hop", "classic"), ("Hip hop", "trap")},
    ("Hip hop", "gangsta"): {("Hip hop", "classic"), ("Hip hop", "trap")},
    ("Hip hop", "uk"): {("Hip hop", "trap")},
    ("Reggaetón", "urbano"): {("Hip hop", "trap")},
    ("Salsa", "salsa"): {("Merengue", "merengue"), ("Bachata", "bachata"), ("Bolero", "bolero"), ("Música latina", "caribe")},
    ("Merengue", "merengue"): {("Salsa", "salsa"), ("Bachata", "bachata"), ("Música latina", "caribe")},
    ("Bachata", "bachata"): {("Salsa", "salsa"), ("Merengue", "merengue"), ("Bolero", "bolero")},
    ("Cumbia", "cumbia"): {("Vallenato", "vallenato"), ("Cumbia", "caribe"), ("Música latina", "caribe")},
    ("Cumbia", "caribe"): {("Cumbia", "cumbia"), ("Música latina", "caribe")},
    ("Vallenato", "vallenato"): {("Cumbia", "cumbia")},
    ("Pop", "latin"): {("Pop", ""), ("Bolero", "bolero")},
    ("Música latina", "bossa"): {("Música latina", "samba"), ("Jazz", "jazz")},
    ("Música latina", "samba"): {("Música latina", "bossa")},
    ("Música latina", "forro"): {("Música latina", "sertanejo")},
    ("Música latina", "sertanejo"): {("Música latina", "forro"), ("Country", "country")},
    ("Hip hop", "brfunk"): {("Hip hop", "trap"), ("Reggaetón", "urbano")},
    ("Jazz", "jazz"): {("Música latina", "bossa")},
    ("Pop", "dance"): {("Pop", ""), ("Electrónica", "edm")},
    ("Soul & Funk", "soul"): {("R&B", "rnb"), ("Soul & Funk", "funk")},
    ("Soul & Funk", "funk"): {("Soul & Funk", "soul"), ("Disco", "disco")},
    ("R&B", "rnb"): {("Soul & Funk", "soul"), ("Hip hop", "trap")},
}
FAMILY_NEAR = {"Rock": {"Metal", "Punk", "Blues"}, "Metal": {"Rock", "Punk"}, "Punk": {"Rock", "Metal", "Ska"}}

_WORDS = sorted(((w, d[0]) for d in DEFS for w in d[5]), key=lambda x: -len(x[0]))
# short words that must stand alone ("pop" isn't "popular", "emo" isn't "emotion")
_WHOLE = {"pop", "rap", "trap", "ska", "soul", "funk", "folk", "latin", "edm", "emo", "dub", "rock", "punk",
          "metal", "house", "drill", "grind", "slam", "crust", "jazz", "swing", "tango", "blues", "dnb",
          "ccm", "opera", "reggae", "hardcore", "alternative", "tropical", "disco", "country", "electro"}


def _pat(w: str) -> str:
    e = re.escape(w)
    return r"(?<![\w-])" + e + (r"(?![\w])" if w in _WHOLE else "")


_RX = [(re.compile(_pat(w)), k) for w, k in _WORDS]


def key_of(name: str) -> str:
    """The style a genre name or tag says ('symphonic deathcore' → that key), '' if none."""
    low = (name or "").strip().lower()
    for rx, k in _RX:
        if rx.search(low):
            return k
    return ""


def from_names(names_counts) -> dict[str, float]:
    """Genre names or tags (with votes) as shares per style."""
    score: dict[str, float] = {}
    for name, count in names_counts:
        k = key_of(name)
        if k:
            score[k] = score.get(k, 0) + max(1, count)
    return _share(score)


_SKIP_TEXT = {"disco", "country", "alternative", "tropical", "soundtrack", "classical", "opera", "latin",
              # short words that also mean other things in prose
              "slam", "grind", "drill", "trap", "house", "swing", "dub", "ambient", "crust", "electro", "hardcore"}
_SCENE = re.compile(r"\b(rock|metal|punk|pop|music|musical|underground)\s+(scene|circuit|festival|festivals|magazine|critic|critics)\b"
                    r"|\bescena\s+(del\s+)?(rock|metal|punk|musical|underground)\b")


def from_text(low: str) -> dict[str, float]:
    """Style words in an article's first lines ("…es una banda de deathcore sinfónico").
    Longest words first, each stretch of text counted once; the first sentence counts double.
    Words that also mean other things in prose ("su primer disco", "the country") are skipped."""
    low = _SCENE.sub(" ", (low or "").lower())          # "Beijing's rock scene" says nothing of the band's style
    first_end = low.find(". ")
    first_end = len(low) if first_end < 0 else first_end
    # the first sentence says what the artist IS; the rest only when it names no style
    head = _from_text(low[:first_end])
    return head if head else _from_text(low)


def _from_text(low: str) -> dict[str, float]:
    first_end = len(low)
    score: dict[str, float] = {}
    taken = [False] * len(low)
    for (w, k), (rx, _) in zip(_WORDS, _RX):
        if w in _SKIP_TEXT:
            continue
        for m in rx.finditer(low):
            a, b = m.span()
            if any(taken[a:b]):
                continue
            for i in range(a, b):
                taken[i] = True
            score[k] = score.get(k, 0) + (2 if a < first_end else 1)
    return _share(score)


def _share(score: dict[str, float]) -> dict[str, float]:
    tot = sum(score.values())
    return {k: v / tot for k, v in score.items()} if tot else {}


def sim(a: str, b: str) -> float:
    """How well style b follows style a (symmetric)."""
    if not a or not b or a not in BY_KEY or b not in BY_KEY:
        return 0.0
    if a == b:
        return 1.0
    fa, ca = BY_KEY[a][1], BY_KEY[a][2]
    fb, cb = BY_KEY[b][1], BY_KEY[b][2]
    if fa == fb:
        if not ca or not cb:            # "metal" with no detail: close, but not the same
            return 0.6
        if ca == cb:
            return 0.85
    if (fb, cb) in NEAR.get((fa, ca), ()) or (fa, ca) in NEAR.get((fb, cb), ()):
        return 0.7
    if fa == fb:
        return 0.45
    if fb in FAMILY_NEAR.get(fa, ()) or fa in FAMILY_NEAR.get(fb, ()):
        return 0.3
    return 0.0


def profile_fit(cur: list[str] | None, other: list[str] | None) -> float | None:
    """Two artists' style lists (most defining first) → how well they go together;
    None if either is unknown. Only the playing artist's main style leads (Lorna
    Shore is deathcore even if they also use symphonic parts: Nightwish doesn't
    follow); the other artist counts with any of its three styles."""
    if not cur or not other:
        return None
    a = cur[0]
    return round(max(sim(a, b) * (1.0 if j == 0 else 0.97) for j, b in enumerate(other[:3])), 3)


def top(shares: dict[str, float], n: int = 3) -> list[str]:
    """Most voted styles, specific before generic on ties, the generic one dropped
    when a specific style of the same family is already there."""
    order = {d[0]: i for i, d in enumerate(DEFS)}
    ranked = sorted(shares, key=lambda k: (-shares[k], not BY_KEY[k][2], order[k]))
    out: list[str] = []
    for k in ranked:
        if not BY_KEY[k][2] and any(FAMILY[o] == FAMILY[k] for o in out):
            continue
        out.append(k)
        if len(out) == n:
            break
    return out


FAMILY_LABEL = {"Hip hop": ("Hip hop / Rap", "Hip hop / Rap")}


def family_label_of(fam: str, lang: str = "es") -> str:
    l = FAMILY_LABEL.get(fam)
    return (l[0] if lang == "es" else l[1]) if l else fam


def label(key: str, lang: str = "es") -> str:
    d = BY_KEY.get(key)
    return (d[3] if lang == "es" else d[4]) if d else ""
