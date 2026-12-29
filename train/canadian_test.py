"""Canadian test set: hand-written names and templates, generated with a fixed seed.

    PYTHONPATH=src:. .venv/bin/python -m train.canadian_test     # prints a sample and counts

The names are split in two halves. FEED names may go into the word list. HELD names never do
(a held name can still be listed because it occurs in the training rows, the census or the Quebec
lists). Lines with and without names are generated separately for each half.
"""
import random
import re

# (first names, last names) per group, written by hand.
GROUPS = {
    "quebecois": (
        "Félix Zoé Émile Léa Mathis Océane Olivier Maude Thierry Noémie Gaétan Ghislaine "
        "Sébastien Geneviève Raphaël Maëlle Antoine Juliette Benoît Josée Réjean Manon "
        "Yannick Ariane Cédric Mélanie Loïc Sylvie Stéphane Florence",
        "Tremblay Gagnon Roy Côté Bouchard Gauthier Morin Lavoie Fortin Gagné Ouellet Pelletier "
        "Bélanger Lévesque Bergeron Leblanc Paquette Girard Simard Boucher Caron Beaulieu Cloutier "
        "Dubé Poirier Thibault Lachance Desjardins Archambault Villeneuve",
    ),
    "south_asian": (
        "Priya Arjun Harpreet Gurpreet Simran Manpreet Aarav Ananya Vikram Neha Rohan Kavya "
        "Imran Ayesha Farhan Sana Deepak Pooja Sandeep Navneet Ishaan Meera Rajesh Sunita "
        "Tariq Nadia Kiran Jaspreet Amandeep Lakshmi",
        "Singh Kaur Patel Sharma Gill Sandhu Dhillon Grewal Ahmed Khan Shaikh Chaudhry Iyer Nair "
        "Reddy Mehta Desai Banerjee Chatterjee Sidhu Brar Bajwa Qureshi Siddiqui Perera Fernando "
        "Sivakumar Thiruchelvam Rahman Hussain",
    ),
    "chinese": (
        "Wei Mei Jun Xiu Jia Ming Lihua Yan Zhen Hao Xin Yuki Kai Ling Jing Feng Qing Yuan "
        "Winnie Kelvin Cindy Alvin Vivian Raymond Grace Jasper Iris Edmund Joyce Wilson",
        "Wang Li Zhang Liu Chen Yang Huang Zhao Wu Zhou Xu Sun Ma Zhu Hu Guo Lin He Gao Luo "
        "Leung Cheung Wong Chan Ng Lam Tsang Yip Kwok Fung",
    ),
    "indigenous": (
        "Aiyana Nodin Kanen Tallulah Wynona Ashkii Sakari Kimimela Takoda Mahpee Nashoba Winona "
        "Tehya Onawa Chayton Kateri Mikinaak Waabigwan Niimi Anoki Sequoia Elu Kaya Misae "
        "Tiponi Achak Siku Nukilik Arnaq Pitseolak",
        "Cardinal Whitecalf Beardy Littlechild Snowbird Kakegamic Meekis Ermineskin Okemaw "
        "Bearskin Redsky Fontaine Wabano Iserhoff Kataquapit Gull Muskego Nanokeesic Ittinuar "
        "Kusugak Ashevak Obed Twoheart Manyguns Crowchild Starlight Toulouse Sutherland Linklater "
        "Monague",
    ),
    "caribbean": (
        "Shanice Devon Kadeem Latoya Andre Keisha Jermaine Tanisha Marlon Shanelle Dwayne Aaliyah "
        "Rohanie Kerwin Nickoy Renaldo Jodi Akeem Tamika Delroy Widelene Jameson Stanley Nadège "
        "Ricardo Yanique Tevin Chantelle Garfield Simone",
        "Campbell Brown Williams Clarke Grant Reid Gordon Francis Persaud Ramnarine Mohammed "
        "Joseph Pierre Baptiste Jean-Charles Toussaint Desrosiers Alleyne Braithwaite Forde Bynoe "
        "Charlery Lewis Bailey McKenzie Ferdinand Hyacinthe Augustin Mondésir Beckford",
    ),
    "arabic": (
        "Mohamed Fatima Youssef Amina Karim Leila Omar Yasmine Bilal Rania Hassan Salma Mehdi "
        "Nour Walid Ines Samir Houda Tarek Dalia Ziad Maryam Ibrahim Zainab Rami Lina Anas Sirine "
        "Adel Hanane",
        "Haddad Khoury Nasser Saleh Mansour Benali Bouazza Cherif Amrani Belkacem Hamdan Darwish "
        "Najjar Shammas Farah Abdallah Boudiaf Zerrouki Lahlou Benjelloun Tazi Sabbagh Kassab "
        "Ayoub Sleiman Barakat Makhlouf Ouali Guerfali Jarrar",
    ),
    "other": (
        "Giulia Matteo Sofia Thiago Beatriz Joao Maria Jose Angelica Ramon Linh Minh Thanh Bao "
        "Oksana Taras Katarzyna Piotr Dimitri Eleni Seo-yeon Min-jun Haruto Adaeze Chidi Ewa "
        "Liam Emma Noah Olivia",
        "Rossi Esposito Silva Oliveira Santos Reyes Dela-Cruz Bautista Nguyen Tran Pham Vo "
        "Kovalenko Shevchenko Kowalski Nowak Papadopoulos Kim Park Choi Tanaka Okafor Eze "
        "MacDonald O'Brien Fraser Stewart Friesen Penner Thiessen",
    ),
}


def halves() -> tuple[dict, dict]:
    """FEED and HELD: {group: (first names, last names)}, split word by word with a fixed seed."""
    rng = random.Random(20261224)
    feed, held = {}, {}
    seen: dict[str, bool] = {}  # a word goes to one half only, whatever its group
    for group, both in GROUPS.items():
        parts: tuple[list, list] = ([], []), ([], [])
        for kind, block in enumerate(both):
            words = block.split()
            rng.shuffle(words)
            for i, word in enumerate(words):
                half = seen.setdefault(word.lower(), i % 2 == 0)
                parts[0 if half else 1][kind].append(word)
        feed[group], held[group] = parts
    return feed, held


def feed_words() -> tuple[set[str], set[str]]:
    """Lower-case words of the FEED first and last names."""
    feed, _ = halves()
    out = set(), set()
    for both in feed.values():
        for kind, names_ in enumerate(both):
            for name in names_:
                out[kind].update(w.lower() for w in re.split("[-']", name) if len(w) > 1)
    return out


WITH_NAMES = [
    "Name: {full}",
    "Patient: {full}",
    "Nom : {full}",
    "Client name: {full}",
    "First name: {first}",
    "Last name: {last}",
    "Prénom : {first}",
    "Nom de famille : {last}",
    "Emergency contact: {full} (spouse)",
    "Prepared by: {full}",
    "Signed by {full} on March 3, 2025",
    "Signature: {full}",
    "Attn: {full}, Accounts Payable",
    "Dear {first},",
    "Dear Mr. {last},",
    "Dear Ms. {full},",
    "Bonjour {first},",
    "Cher M. {last},",
    "Chère Mme {last},",
    "Hi {first}, your appointment is confirmed for Tuesday.",
    "Hello {first}!",
    "Thanks, {first}",
    "Best regards, {full}",
    "Cordialement, {full}",
    "My name is {full} and I live in {place}.",
    "I spoke with {full} about the invoice yesterday.",
    "{full} called about the lease renewal.",
    "{first} will send the documents on Friday.",
    "Please forward the file to {full} before noon.",
    "The account holder, {full}, requested a new card.",
    "Meeting notes: {first} and {first2} reviewed the budget.",
    "{full} and {full2} signed the agreement.",
    "Our records show that {full} moved to {place} in May.",
    "Dr. {last} will see you at 10:30.",
    "Referred by Dr. {full}, cardiology.",
    "Mrs. {last} asked for a refund.",
    "Tenant: {full} | Unit 4",
    "Employee {full} started in June.",
    "Member since 2019: {full}",
    "{last}, {first}",
    "Je m'appelle {full} et j'habite à {place}.",
    "La demande de {full} a été approuvée.",
    "Veuillez contacter {full} au bureau.",
    "Student: {full}, Grade 8",
    "Applicant {full} provided two references.",
    "cc: {full}",
    "From: {full}",
    "- {full}, project lead",
    "You can reach {first} on weekdays.",
    "Policy holder: {full}",
]

WITHOUT_NAMES = [
    "Our office is at {number} {street}.",
    "Ship to: {number} {street}, {place}",
    "The meeting moved to {month} {day}.",
    "{month} invoices are due on the {day}th.",
    "Will the {company} order arrive in {month}?",
    "May we confirm your visit to {place}?",
    "Grant applications close in {month}.",
    "Mark the box that applies to you.",
    "Rose bushes will be planted along {street}.",
    "Flights to {place} are delayed.",
    "We bought the supplies at {company}.",
    "Your {company} statement is ready.",
    "Branch: {place}",
    "City: {place}",
    "Address: {number} {street}",
    "Employer: {company}",
    "Dear Customer,",
    "Dear Sir or Madam,",
    "Best regards, The {company} Team",
    "Hope you are well. See you in {month}.",
    "Frank discussion is welcome at the Town Hall.",
    "Please Bill the account at month end.",
    "Sunny skies are expected in {place} on {weekday}.",
    "{weekday} {month} {day}: office closed.",
    "Summer Sale at {company} starts {weekday}.",
    "Drop off the keys at the {street} location.",
    "Total: $84.50 paid to {company}",
    "The Grace Period ends {month} {day}.",
    "Join us at {place} Public Library.",
    "Submit the Form to Service Canada.",
    "Transit: take the bus on {street} to {place}.",
    "{company} is hiring in {place}!",
    "Veuillez vous présenter au {number}, {street}.",
    "La réunion aura lieu à {place} en {month}.",
    "Our Lady of Hope Church, {place}",
    "Faith, hope and charity are this year's theme.",
    "The Victoria Day weekend is in May.",
    "Autumn Harvest Festival, {place}",
    "Order #{number}: Hunter Green paint",
    "Please do not reply to this message.",
]

PLACES = (
    "Toronto, Montréal, Vancouver, Calgary, Edmonton, Ottawa, Winnipeg, Québec City, Hamilton, "
    "Kitchener, London, Victoria, Halifax, Regina, Saskatoon, Kelowna, Barrie, Guelph, Kingston, "
    "Sherbrooke, Trois-Rivières, Laval, Gatineau, Brossard, Markham, Mississauga, Brampton, "
    "Surrey, Burnaby, Richmond Hill, Windsor, Sudbury, Thunder Bay, Moncton, Fredericton, "
    "Charlottetown, Iqaluit, Yellowknife, Whitehorse, Prince George, Nelson, Sydney, Paris, "
    "Saint-Jérôme, Sainte-Foy, St. John's"
).split(", ")
STREETS = (
    "King Street, Victoria Avenue, Albert Road, George Street, Jarvis Street, Elgin Street, "
    "Sherbrooke Street, rue Saint-Denis, avenue Laurier, boulevard René-Lévesque, Queen Street, "
    "Yonge Street, Bay Street, Macdonald Drive, Cartier Avenue, Champlain Boulevard, "
    "Lawrence Avenue, Dundas Street, Wellington Crescent, Maple Grove, Hastings Street, "
    "Robson Street, Portage Avenue, Jasper Avenue, chemin Sainte-Foy, Alexander Lane"
).split(", ")
COMPANIES = (
    "Tim Hortons, Shoppers Drug Mart, Canadian Tire, Rona, Jean Coutu, London Drugs, Sobeys, "
    "Metro, Loblaws, Dollarama, Roots, Reitmans, Desjardins, Hydro-Québec, Bell Canada, Rogers, "
    "Telus, Air Canada, WestJet, Manulife, Sun Life, Scotiabank, Home Hardware, Princess Auto, "
    "Harvey's, Swiss Chalet, Second Cup, Lululemon"
).split(", ")
MONTHS = "January February March April May June July August September October November December".split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

_SLOT = re.compile(r"\{(\w+)\}")


def _fill(template: str, values: dict):
    """The line and the (start, end) of every name put into it."""
    out, spans, at = "", [], 0
    for match in _SLOT.finditer(template):
        out += template[at:match.start()]
        key = match.group(1)
        value = values[key]
        if key.startswith(("full", "first", "last")):
            spans.append((len(out), len(out) + len(value)))
        out += value
        at = match.end()
    return out + template[at:], spans


def generate(half: str, count: int = 600, seed: int = 41):
    """`count` lines with names and `count` without, as (texts, expected spans).

    Both halves use the same templates and the same lines without names apart from the random
    choices; only the names differ.
    """
    groups = halves()[0 if half == "feed" else 1]
    rng = random.Random(seed + (half == "held"))

    def person():
        first, last = groups[rng.choice(list(groups))]
        return rng.choice(first), rng.choice(last)

    texts, gold = [], []
    for i in range(count):
        first, last = person()
        first2, last2 = person()
        values = {
            "first": first, "last": last, "full": f"{first} {last}",
            "first2": first2, "full2": f"{first2} {last2}", "place": rng.choice(PLACES),
        }
        line, spans = _fill(WITH_NAMES[i % len(WITH_NAMES)], values)
        texts.append(line)
        gold.append(spans)
    for i in range(count):
        values = {
            "number": str(rng.randint(10, 9999)), "street": rng.choice(STREETS),
            "place": rng.choice(PLACES), "company": rng.choice(COMPANIES),
            "month": rng.choice(MONTHS), "day": str(rng.randint(4, 28)),
            "weekday": rng.choice(WEEKDAYS),
        }
        line, spans = _fill(WITHOUT_NAMES[i % len(WITHOUT_NAMES)], values)
        texts.append(line)
        gold.append(spans)
    return texts, gold


if __name__ == "__main__":
    for half in ("feed", "held"):
        texts, gold = generate(half)
        print(half, "lines", len(texts), "expected names", sum(map(len, gold)))
        for i in range(0, 600, 97):
            print("   ", texts[i], [texts[i][a:b] for a, b in gold[i]])
