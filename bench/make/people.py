"""Write the table of made-up people: python -m bench.make.people [--seed N] [--out FILE]

Given names and surnames are drawn from public name lists, the way the two populations carry
them, and paired at random.  Nobody in the table is a particular person.  Only years of birth
1940 to 2007 are counted.
"""

import argparse
import collections
import csv
import random
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = Path(__file__).resolve().parent / "people.csv"
DEFAULT_SEED = 20261225
PER_COUNTRY = 4000
# Percent of the people of each country drawn each way.
SHARES = {"US": {"common": 80, "rare": 20},
          "CA": {"common": 55, "french": 25, "rare": 20}}
COLUMNS = ("Number", "Gender", "Title", "GivenName", "MiddleInitial", "Surname", "Country", "Source")
# The sources as the README of the set states them.
SOURCES = (
    'first names: US Social Security Administration, "Popular Baby Names" national data (public domain)',
    "surnames: US Census Bureau, 2010 Census surnames (CC0)",
    'Ontario baby names 1913 to 2025: "Contains information licensed under the Open Government Licence - Ontario"',
    'Statistics Canada, table 17-10-0147-01, first names: "Contains information licensed under the Open '
    'Government Licence - Canada" (Statistics Canada Open Licence)',
    "first names of children born in Québec, Retraite Québec (CC BY 4.0)",
    "French-Canadian surnames: a list typed for this set from common knowledge",
)

US_YEARS = range(1940, 2008)
ONTARIO_YEARS = range(1940, 1991)
STATCAN_YEARS = range(1991, 2008)
QUEBEC_YEARS = range(1980, 2008)
NOT_NAMES = frozenset((
    "UNKNOWN UNNAMED NOTNAMED NONAME BABY BABYBOY BABYGIRL INFANT INFANTBOY INFANTGIRL INFANTMALE "
    "INFANTFEMALE INFANTOF BOY GIRL MALE FEMALE TOTAL ALLOTHERNAMES").split())

# Surnames the Census list writes without their apostrophe.
O_NAMES = frozenset((
    "OBRIEN OCONNOR ONEILL ONEAL ONEIL OCONNELL ODONNELL OKEEFE OMALLEY OSULLIVAN OROURKE OLEARY OREILLY "
    "OHARA OGRADY OSHEA OTOOLE OHARE OCALLAGHAN ODOHERTY OFLAHERTY OHALLORAN OMAHONY OSHAUGHNESSY ODOWD "
    "OBRYAN OHERN OKANE OQUINN OHAGAN OBANNON ODONOGHUE ODONOVAN OMEARA ODRISCOLL OFARRELL OGORMAN "
    "OHANLON OLOUGHLIN OMARA OBOYLE OCARROLL ODEA OCONNER").split())
# Only these get a second capital after Mac: Mack and Macias do not.
MAC_NAMES = frozenset((
    "MACDONALD MACKENZIE MACLEAN MACLEOD MACMILLAN MACPHERSON MACGREGOR MACKINNON MACINTYRE MACAULAY "
    "MACARTHUR MACFARLANE MACNEIL MACLELLAN MACEACHERN MACISAAC MACPHEE MACDOUGALL MACLAREN MACNEILL "
    "MACGILLIVRAY MACCALLUM MACKINTOSH MACLENNAN").split())
SPLIT_NAMES = {
    "DELACRUZ": "De La Cruz", "DELAROSA": "De La Rosa", "DELATORRE": "De La Torre", "DELAFUENTE": "De La Fuente",
    "DELAGARZA": "De La Garza", "DELEON": "De Leon", "DELOSSANTOS": "De Los Santos", "DELOSREYES": "De Los Reyes",
    "DEJESUS": "De Jesus", "DELVALLE": "Del Valle", "DELRIO": "Del Rio", "VANDYKE": "Van Dyke",
    "VANHORN": "Van Horn", "VANWINKLE": "Van Winkle", "VANPELT": "Van Pelt", "VANNESS": "Van Ness",
    "STPIERRE": "St. Pierre", "STJOHN": "St. John", "STCLAIR": "St. Clair", "STLOUIS": "St. Louis",
    "STGERMAIN": "St. Germain", "STLAURENT": "St. Laurent",
}
# The Quebec list has no accents; these are put back nine times in ten.
ACCENTS = {name.translate(str.maketrans("éèêëïîôçÉ", "eeeeiiocE")).upper(): name for name in (
    "Stéphanie Émilie Mélanie Geneviève Véronique Amélie Éric Sébastien François Frédéric Stéphane Jérémy "
    "Jérôme Félix Cédric Mélissa Valérie André Andrée René Renée Gaétan Noémie Léa Béatrice Raphaël Rémi "
    "Mélodie Josée Hélène Joël Michaël Gaël Anaïs Maïka Zoé Chloé Élodie Élise Éloïse Eve-Marie").split()}

# About 150 common French-Canadian surnames; the first twenty are drawn three times as often
# as the next forty, and those twice as often as the rest.
FRENCH_SURNAMES = tuple((
    "Tremblay Gagnon Roy Côté Bouchard Gauthier Morin Lavoie Fortin Gagné "
    "Ouellet Pelletier Bélanger Lévesque Bergeron Leblanc Paquette Girard Simard Boucher "
    "Caron Beaulieu Cloutier Dubé Poirier Fournier Lapointe Leclerc Lefebvre Poulin "
    "Thibault Martel Nadeau Grenier Demers Bédard Hébert Desjardins Couture Turcotte "
    "Lachance Parent Blais Gosselin Savard Proulx Beaudoin Landry Dupuis Deschênes "
    "Michaud Lacroix Bernier Lemieux Langlois Vachon Perron Dufour Bergevin Boudreau "
    "Richard Therrien Lessard Brassard Drouin Ménard Arsenault Picard Laflamme Carrier "
    "Breton Renaud Boisvert Charbonneau Mercier Dion Giroux Vaillancourt Lambert Champagne "
    "Tessier Labelle Gravel Racine Marcoux Benoît Charron Rousseau Daigle Paradis "
    "Hamel Trudel Gervais Bolduc Boulanger Gingras Lamontagne Allard Guay Dumont "
    "Villeneuve Ferland Guérin Robitaille Marchand Lemay Rioux Théberge Larouche Duchesne "
    "Archambault Bourque Godin Cormier Plante Jacques Brisson Audet Filion Rancourt "
    "Béland Blanchette Croteau Daoust Fontaine Guillemette Jobin Laberge Lalonde Lamarche "
    "Laplante Larose Lauzon Maheux Malenfant Massé Pépin Provost Rivard Sauvé "
    "Sirois Soucy Thériault Turgeon Vallée Veilleux Vézina Chouinard Gaudreault Lafontaine "
).split())
FRENCH_WEIGHTS = tuple(6 if i < 20 else 2 if i < 60 else 1 for i in range(len(FRENCH_SURNAMES)))


def _letters(name):
    return "".join(ch for ch in name.upper() if ch.isalpha())


def is_name(name):
    """No entry that is not a name, no single letters, no initials beside a name."""
    parts = name.replace("-", " ").split()
    return (len(_letters(name)) > 1 and "." not in name and all(len(part) > 1 for part in parts)
            and _letters(name) not in NOT_NAMES)


def _capital(word):
    word = word.capitalize()
    if "'" in word:
        word = "'".join(part[:1].upper() + part[1:] for part in word.split("'"))
    if word.startswith("Mc") and len(word) > 3:
        word = "Mc" + word[2:].capitalize()
    return word


def write_given(name):
    """A given name of a list as people write it; two names are joined by a hyphen."""
    return "-".join(_capital(part) for part in name.replace("-", " ").split())


def write_surname(name, rng):
    """A surname of the Census list (capitals, no apostrophes or spaces) as people write it."""
    if name in SPLIT_NAMES:
        return SPLIT_NAMES[name]
    if name in O_NAMES and rng.random() < 0.9:
        return "O'" + name[1:].capitalize()
    if name in MAC_NAMES:
        return "Mac" + name[3:].capitalize()
    return _capital(name)


# --- reading the lists (data only) ------------------------------------------

def _rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        yield from csv.reader(f)


def us_given(data):
    """{"female"|"male": {NAME: people born 1940 to 2007}}"""
    counts = {"female": collections.Counter(), "male": collections.Counter()}
    for year in US_YEARS:
        path = data / "ssa-first-names" / f"yob{year}.txt"
        if not path.is_file():
            continue
        for row in _rows(path):
            if len(row) == 3 and is_name(row[0]):
                counts["female" if row[1] == "F" else "male"][row[0].upper()] += int(row[2])
    return counts


def canadian_given(data):
    counts = {"female": collections.Counter(), "male": collections.Counter()}
    for gender in counts:
        for row in _rows(data / "ontario-first-names" / f"{gender}.csv"):
            if len(row) == 3 and row[0].isdigit() and int(row[0]) in ONTARIO_YEARS and is_name(row[1]):
                counts[gender][row[1].upper()] += int(row[2])
    for row in _rows(data / "statcan-first-names" / "first-names.csv"):
        if (len(row) == 4 and row[1].lower() in counts and row[2].isdigit() and int(row[2]) in STATCAN_YEARS
                and row[3].isdigit() and is_name(row[0])):
            counts[row[1].lower()][row[0].upper()] += int(row[3])
    return counts


def quebec_given(data):
    counts = {"female": collections.Counter(), "male": collections.Counter()}
    for gender, stem in (("female", "filles"), ("male", "garcons")):
        rows = _rows(data / "quebec-first-names" / f"{stem}.csv")
        head = next(rows)
        columns = [i for i, title in enumerate(head) if title[2:].isdigit() and int(title[2:]) in QUEBEC_YEARS]
        for row in rows:
            if not row or not is_name(row[0]):
                continue
            total = sum(int(row[i]) if row[i].isdigit() else 2 if row[i] == "<5" else 0 for i in columns)
            if total:
                counts[gender][row[0].upper()] += total
    return counts


def census_surnames(data):
    """[(NAME, rank, count), ...]"""
    rows = _rows(data / "census-2010-surnames" / "Names_2010Census.csv")
    next(rows)
    return [(r[0], int(r[1]), int(r[2])) for r in rows if len(r) > 2 and r[1] != "0" and is_name(r[0])]


# --- drawing ----------------------------------------------------------------

class Draw:
    """Random choice among names by their counts."""

    def __init__(self, counts):
        self.names = sorted(counts)
        total, self.cumulative = 0, []
        for name in self.names:
            total += counts[name]
            self.cumulative.append(total)

    def __call__(self, rng):
        return rng.choices(self.names, cum_weights=self.cumulative)[0]


def _initials(counts):
    """How often the given names of a list start with each letter A to Z."""
    letters = collections.Counter()
    for name, count in counts.items():
        first = unicodedata.normalize("NFKD", name)[0]
        if "A" <= first <= "Z":
            letters[first] += count
    return Draw(letters)


def generate(data=DATA, seed=DEFAULT_SEED, per_country=PER_COUNTRY):
    """The rows of the table, as dicts with COLUMNS as keys."""
    data = Path(data)
    given = {"US": us_given(data), "CA": canadian_given(data)}
    french = quebec_given(data)
    surnames = census_surnames(data)
    often_surname = Draw({name: count for name, _, count in surnames})
    rare_surnames = sorted(name for name, rank, _ in surnames if 20000 <= rank <= 150000)

    rows = []
    for country, shares in SHARES.items():
        often = {g: Draw(n) for g, n in given[country].items()}
        rare = {g: sorted(name for name, count in n.items() if 200 <= count <= 2000)
                for g, n in given[country].items()}
        quebec = {g: Draw(n) for g, n in french.items()}
        initials = {g: _initials(n) for g, n in given[country].items()}
        for source, share in shares.items():
            rng = random.Random(f"{seed}|{country}|{source}")
            for _ in range(per_country * share // 100):
                gender = rng.choice(("female", "male"))
                if source == "common":
                    first = write_given(often[gender](rng))
                    last = write_surname(often_surname(rng), rng)
                    if country == "US" and rng.random() < 0.03:
                        other = last
                        while other == last:
                            other = write_surname(often_surname(rng), rng)
                        last += rng.choice((" ", "-")) + other
                elif source == "rare":
                    first = write_given(rng.choice(rare[gender]))
                    last = write_surname(rng.choice(rare_surnames), rng)
                else:  # french
                    name = quebec[gender](rng)
                    first = write_given(name)
                    if name in ACCENTS and rng.random() < 0.9:
                        first = ACCENTS[name]
                    last = rng.choices(FRENCH_SURNAMES, FRENCH_WEIGHTS)[0]
                if rng.random() < 0.04:
                    title = "Dr."
                elif gender == "male":
                    title = "Mr."
                else:
                    title = rng.choice(("Ms.", "Mrs."))
                rows.append(dict(zip(COLUMNS, (len(rows) + 1, gender, title, first, initials[gender](rng),
                                               last, country, source))))
    return rows


def write(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m bench.make.people", description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--data", default=DATA, help="folder that holds the name lists")
    args = parser.parse_args(argv)
    try:
        rows = generate(args.data, args.seed)
    except FileNotFoundError as error:
        print(f"error: name list not found: {error.filename}", file=sys.stderr)
        return 2
    write(rows, args.out)
    counts = collections.Counter((r["Country"], r["Source"]) for r in rows)
    print(f"wrote {len(rows)} people to {args.out}")
    for (country, source), n in counts.items():
        print(f"  {country} {source}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
