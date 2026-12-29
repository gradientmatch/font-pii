"""Words the rules need to tell apart. Each group is a class of its own, written by hand.

Clustering by counts puts `name` beside `city` and `is` beside `them`, so no rule can say
"after my name is". A word takes the first group that holds it.
"""

GROUPS = {
    "nameword": "name names nickname surname named",
    "copula": "is am was called m im",
    "greet": "hi hey heyy hello dear hiya yo howdy sup greetings omg haha ugh ok okay",
    "daypart": "morning afternoon evening night good",
    "thanks": "thanks thank thx ty tysm cheers congrats congratulations welcome sorry bye appreciate shoutout props kudos farewell",
    "signoff": "regards sincerely best warmly respectfully yours love xo xoxo wishes gratitude later pal",
    "title": "mr mrs ms miss dr prof sir mx mister",
    "rank": "coach nurse officer judge captain sergeant principal councillor councilor reverend professor aunt auntie uncle grandma grandpa cousin detective constable pastor rabbi imam deputy senator mayor",
    "relation": "mom mum dad sister brother son daughter wife husband partner roommate boss friend neighbour neighbor girlfriend boyfriend ex contractor electrician plumber cleaner sitter dentist stylist server instructor barista buddy colleague baby kid guy woman man someone somebody mother father spouse fiance fiancee",
    "label": "patient client contact student teacher employee member applicant tenant guest passenger owner landlord homeowner occupant parent child witness signature signed attn cc recipient sender buyer seller agent manager author reporter assignee speaker host nominee candidate caller claimant rep technician installer dispatcher courier policyholder cardholder beneficiary organizer presenter interviewer supervisor physician pharmacist driver customer attending traveller traveler reference",
    "ask": "ask tell told call text message email ping dm remind invite let meet met visit help send give wish drop pick check copied looping adding paging saw seen see texted emailed phoned bumped",
    "with": "with w from by per",
    "to": "to for re about than",
    "and": "and or vs",
    "poss": "my our your his her their",
    "pronoun": "i me you we they he she him them us it",
    "det": "the a an this that these those some any no",
    "place": "at in on near into outside inside around",
    "aux": "did does do has have had can could would should are were be been if when where who why how what",
    "follows": "says said wants needs just thinks left owes forgot got gave takes took starts moved s re ll",
    "street": "street st avenue ave road rd boulevard blvd drive lane court crescent way trail parkway highway bridge park square gardens county region valley beach lake river hill heights island",
    "venue": "school hospital elementary collegiate secondary university college academy institute centre center mall arena stadium library theatre church clinic foundation health medical memorial hall airport station terminal",
    "event": "day cup trophy eve weekend festival parade sale series bowl playoffs open classic awards gala",
    "firm": "inc ltd llc co corp company store shop pharmacy hardware restaurant bank insurance mart market foods pizza cafe coffee group services supply furniture tire",
    "team": "game games team jersey tickets fans hoodie season practice match",
    "calendar": "january february march july august september october november december monday tuesday wednesday thursday friday saturday sunday today tomorrow tonight yesterday",
    "ordinaryfirst": "will may mark bill grant grace rose hope faith art frank sunny summer autumn daisy violet april june joy penny chase drew pat sue dawn skye reed cliff miles melody hunter angel star precious honey rich guy norm chip buck carol holly ivy iris olive ruby pearl amber crystal destiny victor major ray wade max don sandy",
    "ordinarylast": "young long west brown green white black price king bell rice wood stone banks page ford cook baker field fox wolf bird fish little short small strong power sharp swift read winter winters frost snow moon waters rivers house castle knight bishop pope mason carpenter shepherd gardner law justice case marsh forest woods bush branch",
}


# Words of legal and business documents, added to the groups above (not with NAMES_ORACLE=round3).
LEGAL = {
    "rank": "justice honourable honorable hon chairman chairwoman chairperson president speaker magistrate",
    "label": "title tenants attention attorney counsel guarantor borrower lessor lessee vendor purchaser consultant executive director secretary trustee",
    "aux": "shall must",
    "firm": "corporation limited lp llp plc partners holdings industries technologies pharmaceuticals enterprises international",
}


def words(legal: bool = True) -> dict[str, int]:
    """{word: group number}. A word takes the first group that holds it, with `legal` also
    counting the words of LEGAL."""
    out: dict[str, int] = {}
    more = LEGAL if legal else {}
    for number, (name, group) in enumerate(GROUPS.items()):
        for word in (group + " " + more.get(name, "")).split():
            out.setdefault(word, number)
    return out
