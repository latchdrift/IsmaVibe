"""Continents and their parts, to pick music from a whole region (Marrón's idea).

The country filter takes a country ("CO") or one of these codes ("R-SA"). In each
list the countries with more recorded music go first: the search starts with them.
"""

from __future__ import annotations

_PARTS = {
    "R-AM": {
        "R-NA": "US CA MX GL BM",
        "R-CA": "PA GT CR HN SV NI BZ",
        "R-CB": "PR CU DO JM TT HT BB MQ GP BS CW AW LC GD AG DM VC KN VI VG KY TC SX AI MS BL MF BQ",
        "R-SA": "BR AR CO CL VE PE UY EC BO PY SR GY GF FK",
    },
    "R-EU": {
        "R-EN": "SE NO FI DK IS EE LV LT FO AX",
        "R-EW": "GB DE FR NL BE IE AT CH LU MC LI JE GG IM",
        "R-ES": "ES IT PT GR HR RS SI BA MK AL ME MT CY XK SM AD VA GI",
        "R-EE": "RU PL UA HU CZ RO BG SK BY MD",
    },
    "R-AS": {
        "R-AE": "KR JP TW CN HK MN MO KP",
        "R-AU": "ID PH TH VN SG MY MM KH LA BN TL",
        "R-AD": "IN PK BD LK NP AF MV BT",
        "R-AC": "KZ UZ KG TM TJ",
        "R-ME": "TR IL LB IR SA AE IQ SY JO KW PS AM GE AZ YE BH QA OM",
    },
    "R-AF": {"": "ZA NG EG DZ MA ML SN GH KE CD TN CI CM ET CV AO TZ UG ZW MZ GN BF BJ TG SD LY RW NE MR NA BW ZM "
                 "MG MW SL LR GM GW GA CG CF TD BI SO DJ ER SS LS SZ GQ KM MU SC ST RE YT EH SH"},
    "R-OC": {"": "AU NZ PG FJ NC PF WS TO VU SB GU KI FM MH PW NR TV AS MP CK NU TK WF NF"},
}

REGIONS: dict[str, tuple[str, ...]] = {}
MAIN: dict[str, tuple[str, ...]] = {}         # where the search starts: the countries with more music
_FIRST = {"R-AM": "US BR MX AR CO PR CA CU", "R-EU": "GB SE ES DE FR IT FI NO", "R-AS": "KR JP IN TR ID IL",
          "R-AF": "NG ZA EG ML SN CD"}      # one from each part, not six from the same
for _whole, _sub in _PARTS.items():
    _lists = [v.split() for v in _sub.values()]
    REGIONS[_whole] = tuple(c for l in _lists for c in l)
    MAIN[_whole] = tuple(dict.fromkeys([*_FIRST.get(_whole, "").split(), *REGIONS[_whole]]))
    for _code, _l in zip(_sub, _lists):
        if _code:
            REGIONS[_code] = MAIN[_code] = tuple(_l)

NAMES = {
    "R-AM": ("América", "the Americas"), "R-NA": ("Norteamérica", "North America"),
    "R-CA": ("Centroamérica", "Central America"), "R-CB": ("el Caribe", "the Caribbean"),
    "R-SA": ("Suramérica", "South America"),
    "R-EU": ("Europa", "Europe"), "R-EN": ("Europa del norte", "Northern Europe"),
    "R-EW": ("Europa occidental", "Western Europe"), "R-ES": ("Europa del sur", "Southern Europe"),
    "R-EE": ("Europa del este", "Eastern Europe"),
    "R-AS": ("Asia", "Asia"), "R-AE": ("Asia oriental", "East Asia"), "R-AU": ("Sudeste asiático", "Southeast Asia"),
    "R-AD": ("Asia del sur", "South Asia"), "R-AC": ("Asia central", "Central Asia"),
    "R-ME": ("Medio Oriente", "the Middle East"),
    "R-AF": ("África", "Africa"), "R-OC": ("Oceanía", "Oceania"),
}


def is_region(code: str) -> bool:
    return code in REGIONS


def valid(code: str) -> bool:
    """A country ("CO") or a region ("R-SA")."""
    return code in REGIONS or (len(code or "") == 2 and code.isascii() and code.isalpha())


def within(country: str | None, place: str) -> bool:
    """Is this country in the place picked (the country itself, or a region)?"""
    if not place:
        return True
    return bool(country) and (country == place or country in REGIONS.get(place, ()))
