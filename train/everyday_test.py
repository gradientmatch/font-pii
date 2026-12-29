"""Everyday lines written by hand, half with names and half without. A report set: never tuned on.

    PYTHONPATH=src:. .venv/bin/python -m train.everyday_test     # counts

Written on 2026-12-24 before the round 2 training templates (train/augment.py) existed. None of
these lines is generated, and no training line may equal one. Names are marked [[like this]].
"""
import re

WITH_NAMES = """
hey [[Priyanka]], are we still on for lunch?
[[Marc-André]] said he'd bring the projector.
Can you ask [[Will]] to call me back?
I ran into [[Grace Okonkwo]] at the pharmacy this morning.
Happy birthday, [[Théo]]! Hope it's a good one.
[[Rose]] is picking up the kids at four.
Our new neighbour is called [[Harpreet Singh Gill]].
tell [[Momo]] I'll be late
Thanks so much for your help, [[Danielle]].
Sent the deposit to [[Kwame Mensah]] last night.
[[Mark Young]] won't make it to practice.
Lunch w/ [[Sanjay]] and [[Ingrid]] @ noon
Do you have a number for Dr. [[Beaulieu]]?
The plumber, [[Sergio Alvarado]], comes Thursday.
Hi, this is [[Nadia]] from the front desk.
I'm [[Brandon]], by the way.
You can call me [[Lulu]].
Sincerely, [[Margaret Fairweather]]
All the best, [[Jun]]
Merci beaucoup, [[Isabelle]] !
Salut [[Antoine]], tu viens ce soir ?
Reminder: [[Hassan]] owes me $20.
[[Olivia Tran]] has joined the channel.
[[Kevin]]: can someone review my draft?
Booking for [[Delacroix]], party of five.
Parent/Guardian: [[Lorraine Whitford]]
Contact: [[Ravi Chandrasekar]], ext. 204
Your driver [[Mustafa]] is two minutes away.
Recipient: [[Jean-Sébastien Roy]]
Owner: [[Hope Castellanos]]
Assigned to [[Mei Lin]]
Interview with [[Abimbola Adeyemi]] moved to 3 PM
Coffee with [[Bill]] on Friday
Pick up Aunt [[Josephine]] from the station
[[Grant]] just texted, he's outside.
We miss you already, [[Sunny]].
Is [[Penelope]] coming to the recital?
The cheque is made out to [[Frank de la Cruz]].
[[Siobhan O'Malley]] will chair the meeting.
Ask for [[Nguyen Thi Mai]] at the counter.
FYI [[Carlos]] is on vacation until Monday.
good morning [[sam]]
[[Aaliyah]] got the job!!
Forwarded from [[Gurdeep]]
I think [[MacKenzie]] has the keys.
[[Ahmed]] and [[Fatima Zahra]] are hosting this year.
Witness: [[Dennis Kowalczyk]]
Coach [[Ramirez]] cancelled tonight's game.
Signed, [[A. J. Whitman]]
Student name - [[Xavier Lapointe]]
Guest: [[Yuki Tanaka]] (vegetarian)
My brother [[Declan]] is visiting from Ireland.
Say hi to [[Bartholomew]] for me.
[[Chantal Bergeron]] – 2 tickets
Please welcome [[Ikechukwu Obi]] to the team.
Her maiden name was [[Thibodeau]].
Text [[Zoë]] when you land.
[[Priya]]'s flight lands at six.
Waiting on [[Joseph Blackbird]] to confirm.
Appointment: [[Hélène Gagnon]], 10:15
Yesterday [[Tom]] fixed the fence.
Order for [[Winnifred]] is ready at the window.
RSVP from the [[Singh]] family
Who invited [[Gary]]?
[[Mercy]] says the car won't start.
Mme [[Fortier]] sera absente demain.
[[Liam]], dinner's ready.
Seat 14C - [[Adaeze Nwosu]]
Caregiver today: [[Rosalind]]
Your realtor, [[Victor Petrov]], left a message.
love you, [[Pat]]
[[Kateri Whiteduck]] won the raffle.
Transferred the call to Ms. [[Yamamoto]].
Ping [[Oleksandr]] about the invoice.
Lost dog, please call [[Jasmine]] at 613-555-0142.
[[Summer]] starts her new job Monday.
Thanks again Mr. [[Banerjee]].
Reviewed by [[L. Morin]]
Count me in. [[Felix]]
""".strip().splitlines()

WITHOUT_NAMES = """
hey, are we still on for lunch?
The projector is in the blue cabinet.
Will you call me back after five?
Grace period ends on the first of the month.
Happy birthday! Hope it's a good one.
The rose bushes need water.
Our new neighbours moved in on Sunday.
I'll be late, start without me.
Thanks so much for your help.
Sent the deposit last night.
Mark your calendar for May 14.
Lunch at noon in the cafeteria
Do you have a number for the clinic?
The plumber comes Thursday.
Hi, this is the front desk.
I'm running behind, sorry.
You can call anytime after nine.
Sincerely, the management
All the best for the new year!
Merci beaucoup et bonne journée !
Salut, tu viens ce soir ?
Reminder: rent is due Friday.
A new member has joined the channel.
Can someone review my draft?
Booking confirmed for five people.
Parent/Guardian signature required
Contact: reception, ext. 204
Your driver is two minutes away.
Recipient: Accounting Department
Owner: Facilities
Assigned to the night shift
Interview room moved to the second floor
Coffee machine is broken again
Pick up milk, eggs and bread
The grant was approved in June.
We miss the old office already.
Is the recital still on Saturday?
The cheque is in the mail.
The vice chair will run the meeting.
Ask at the counter for a form.
FYI the elevator is out until Monday.
good morning everyone
Great news, the permit came through!!
Forwarded from the help desk
I think the keys are in the drawer.
Both families are hosting this year.
Witness signature: ____
Tonight's game is cancelled.
Signed and dated at Ottawa
Student number - see attached
Guest Wi-Fi: ask at reception
My brother is visiting from Ireland.
Say hi to everyone for me.
Two tickets for the Sunday matinee
Please welcome our new interns.
Bring photo ID to the appointment.
Text when you land.
The flight lands at six.
Waiting on the supplier to confirm.
Appointment: annual check-up, 10:15
Yesterday we fixed the fence.
Order 58 is ready at the window.
RSVP by the end of April
Who left the lights on?
The car won't start this morning.
La boutique sera fermée demain.
Dinner's ready, come and eat.
Seat 14C is by the window.
Home care visit: Tuesday morning
A realtor left a flyer at the door.
Love the new paint colour!
The Lions Club raffle is this weekend.
Transferred the call to billing.
Ping me about the invoice.
Lost cat near Maple Street, orange with white paws.
Summer hours start Monday.
Thanks again, see you next week.
Reviewed and approved
Count me in.
""".strip().splitlines()

_MARK = re.compile(r"\[\[(.+?)\]\]")


def _parse(line: str):
    out, spans, at = "", [], 0
    for match in _MARK.finditer(line):
        out += line[at:match.start()]
        spans.append((len(out), len(out) + len(match.group(1))))
        out += match.group(1)
        at = match.end()
    return out + line[at:], spans


def generate():
    """(texts, expected spans)"""
    parsed = [_parse(line) for line in WITH_NAMES + WITHOUT_NAMES]
    return [t for t, _ in parsed], [s for _, s in parsed]


if __name__ == "__main__":
    texts, gold = generate()
    print("lines", len(texts), "with names", sum(bool(g) for g in gold), "expected names", sum(map(len, gold)))
