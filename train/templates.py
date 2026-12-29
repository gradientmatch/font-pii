"""Round 3 casual templates and the lists that fill them. US and Canadian English, written by
hand for training.

Slots: {f} {f2} {f3} first name, {l} {l2} last name, {n} {n2} {n3} full name; {company} {shop}
{product} {thing} {month} {weekday} {day} {place} {place2} {street} {team} {cup} {school}
{hospital} {park} {holiday} {town} (a town or region named after a person).

train/augment.py holds back every fifth template of each list as a development set.
"""

# -- with names ----------------------------------------------------------------

WITH = """
hi {f} just checking in
hey {f} u up?
heyy {f}!!
hello {f}, hope your week is going well
Hi {f}, quick question for you.
Hey {f} - are you free later?
yo {f} call me
sup {f}
howdy {f}, long time
good morning {f}
morning {f} did you sleep ok
afternoon {f}, the {thing} arrived
evening {f}! still at work?
night {f}, sleep well
Hi {f}! Thanks for reaching out.
Hello {n}, this is a reminder about your visit.
Dear {f}, I wanted to follow up.
Dear {n}: your application was received.
Dear Mr. {l}, please find the invoice attached.
Dear Ms. {l}, we are pleased to confirm.
Dear Dr. {l}, thank you for seeing me.
Dear Professor {l},
Dear {f} and {f2},
Hi {f}, {f2} here.
Hiya {f}, it's {f2}.
hey it's {f}, new number
hi this is {f} from {company}
Hi, this is {n} calling about the {thing}.
this is {f}, I left the keys with you
This is {l} from the front office.
it's {f}, I'm outside
it's me, {f}
My name is {l}.
my name is {f} and I live on {street}
My name is {n} and I'd like to book.
Hello, my name is {f}.
Hi, my name is {l}, I have an appointment.
my names {f} btw
I'm {f}, the new tenant.
I am {f}, your driver today.
I'm called {f}.
they call me {f}
Name's {l}.
I go by {f}.
Just call me {f}.
The name is {l}, {f} {l}.
her name is {f} and she is three
His name's {f}.
a guy named {f} came by
someone called {l} phoned for you
a woman named {n} is at the desk
the new kid, {f}, seems nice
our barista {f} remembered my order
ask {f}
ask {f} if the {thing} is done
Ask {f} to send the {thing}.
can you ask {f} about {weekday}
just ask {l}, he knows
you should ask {f} or {f2}
tell {f} to bring ice
Tell {f} the {thing} is fixed.
please tell {l} I called
told {f} already
I told {n} we'd be there by noon.
call {f} when you land
call {f} back before 5
Can you call {n} about the {thing}?
text {f} the door code
i texted {f} twice
message {f} on the group chat
email {f} the {thing}
Email {n} the signed copy.
ping {f} when it's ready
dm {f} for the link
let {f} know
Let {n} know if you can't make it.
remind {f} about {weekday}
invite {f} too
did you invite {f}?
is {f} there?
is {f} coming tonight
was {f} at practice?
has {f} eaten?
where's {f}
where is {f} sitting
who's picking up {f}?
when is {f} back from {place}?
what did {f} say?
why is {f} mad
how's {f} doing?
did {n} ever pay you back?
do you know {f} well?
have you seen {f} today
heard from {f}?
any word from {l}?
can {f} cover my shift
could {f} swing by {weekday}?
will {f} be there on {weekday}?
should I wait for {f}
I'll check with {f}.
checking with {l} now
waiting on {f} to reply
waiting to hear back from {n}
looping in {f}
adding {n} to this thread
cc'ing {f} for visibility
+ {f} {f2}
{f} will take it from here
{f} can you own this?
{f} could you review my PR?
{f} pls approve the {thing}
{f} fyi the build is red
{f} is OOO until {weekday}
{f} is out sick today
{f} is working from home
{f} is on the {thing} already
{f} signed off for the day
{f} just joined the channel
{f} left the call
{f} is presenting on {weekday}
{f} pushed the fix this morning
{f} took the notes, ask her
{f} owns that ticket
{f} said no
{f} says hi
{f} thinks we should wait
{f} wants the {thing} by {weekday}
{f} needs a ride
{f} has the spare key
{f} already paid me
{f} forgot the {thing} again
{f} got home safe
{f} is at {hospital} with her dad
{f} starts at {school} in {month}
{f} and I are going to {place}
me and {f} are at {shop}
{f} or {f2} can drive
{f}, {f2} and {f3} are in
{f} & {f2} say congrats
went to {shop} with {f}
going to the {team} game with {l}
dinner with {f} on {weekday}
coffee w/ {f} 10am
w/ {f} at the gym
for {f}
this one is for {f}
gift for {f} from all of us
a present from {f}
from {f}: see you soon
card from Auntie {f}
the {thing} is from {n}
borrowed it from {f}
got it from {l} next door
with {f} right now
staying with {f} this week
split the bill with {f}
on behalf of {n}
in care of {n}
signed for by {l}
received by {f}
left with {n} at reception
Forwarded from {f}
forwarded by {n}
shared by {f}
posted by {n}
added by {f}
created by {n}
updated by {f} yesterday
assigned to {f}
Assigned to: {n}
escalated to {l}
resolved by {f}
closed by {n}
reopened by {f}
{f} commented on your post
{n} mentioned you
{n} invited you to edit
{f} replied: ok
{n} sent you {day} dollars
{f} missed your call
Missed call from {f}
New message from {n}
Voicemail from {l} at {day}:15
{f} left a voicemail about the {thing}
Hi, it's {n}, please call me back.
Message for {f}: your {thing} is ready.
Please call {n} back regarding your account.
thanks {f}
Thanks, {f}.
thanks so much {f}!!
thx {f}
ty {f}
tysm {f}
cheers {f}
appreciate it {f}
merci {f}
Thank you, {f}.
Thank you Mrs. {l}.
Thank you for your patience, {n}.
Thanks again for dinner, {f}!
sorry {f}, running behind
Sorry {n}, we are fully booked.
congrats {f}
Congratulations, {n}!
happy birthday {f}!!
Happy anniversary {f} and {f2}
welcome {f}!
Welcome to the team, {n}.
Please welcome {n} to {company}.
welcome back {f}
bye {f}
see you {weekday} {f}
night night {f}
love you {f}
miss you {f}
proud of you, {f}
get well soon {f}
good luck {f}
well done {f}
great job, {f}!
Best,
{f}
Regards, {l}
Sincerely, {n}
Thanks, - {f}
Cheers! {f}
xoxo, {f}
Respectfully, {n}
Yours, {f}
Many thanks, {f} {l}
Have a good one, {f}
All my best, {n}
With gratitude, {n}
See you there - {f}
Sent from {f}'s iPhone
— {n}, {company}
{n} | Account Manager
{n}, RN
{n}, Licensed Electrician
Dr. {n}, Family Medicine
Prof. {l} is away until {month}.
Mr. {l} will see you now.
Mrs. {l} called about her son.
Ms. {l}'s class is on a trip.
Miss {l} is substituting today.
Dr. {l} is running behind.
Coach {l} moved practice to {weekday}.
coach {f} says bring water
Officer {l} took the report.
Judge {l} presiding
Reverend {l} will lead the service.
Sergeant {l} signed the form.
Captain {f} is on the radio.
Nurse {f} will take your vitals.
Principal {l} emailed the parents.
Councillor {l} will attend.
Aunt {f} is visiting {weekday}
Auntie {f} made samosas
Uncle {f} fixed my bike
Grandma {f} turns 90
grandpa {l} stories again
Cousin {f} needs a couch
my mom {f} says hi
my dad, {n}, will sign it
my sister {f} is allergic to nuts
my brother {f} is picking me up
my son {f} is in grade 3
My daughter {n} will be absent {weekday}.
our baby {f} finally slept
my wife {f} and I
my husband {f} handles the bills
my partner {n} is on the lease too
my roommate {f} has the other key
my landlord {n} won't answer
my boss {f} approved it
my friend {f} recommended you
my neighbour {l} heard it too
his girlfriend {f} drives a truck
her ex {f} still has the couch
the tenant, {n}, reported a leak
the landlord Mr. {l} agreed
the client, {n}, is unhappy
our contractor {f} starts {weekday}
the electrician {l} comes at 8
the cleaner, {f}, has a key
the sitter {f} can stay late
the dentist, Dr. {l}, moved offices
your technician {f} is 10 minutes away
Your agent {n} will meet you there.
Your stylist is {f} today.
Your server tonight was {f}.
Your instructor, {n}, has cancelled.
{f} from accounting needs receipts
{f} in IT reset my password
{l} from unit 4 complained again
{n} at {company} quoted $400
{f} at the front desk said {weekday}
{f} from the {team} fan club
{f} (my cousin) is in town
{f}'s mom is driving
{f}'s birthday is {month} {day}
is this {f}'s jacket?
that's {f}'s bike in the hall
{l}'s car is blocking the drive
dropping {f}'s stuff off now
who has {n}'s number
send me {f}'s email
I'm at {f}'s place
{f}'s flight lands at {day}:40
Name: {l}
name: {f}
Name : {n}
Name - {n}
Name = {f}
Your name: {f}
Middle name: {f}
Legal name: {n}
Preferred name: {f}
Family name: {l}
Given names: {f} {f2}
Maiden name: {l}
Nickname: {f}
Contact: {n}
Contact name: {f} {l}
Emergency contact: {n} (sister)
Emergency contact name: {l}
Parent/guardian: {n}
Parent name: {f}
Child: {f}
Student: {n}
Student name: {l}, {f}
Teacher: {l}
Instructor: {n}
Coach: {f}
Member: {n}
Employee: {n}
Employee name: {l}
Supervisor: {f} {l}
Applicant: {n}
Co-applicant: {n}
Signed: {f} {l}
Witness: {n}
Booked by: {f}
Booking name: {l}
Party name: {l}
Passenger: {n}
Traveller: {l}/{f}
Attn: {n}
ATTN {f}
To: {f}
Cc: {n}, {n2}
To: {f} From: {f2}
From: {f} To: {f2} Re: {thing}
Deliver to: {n}
Ship to: {n}
Bill to: {l}
Pickup person: {f}
Authorized pickup: {n}
Homeowner: {l}
Occupant: {n}
Landlord: {n}
Roommate: {f}
Pet owner: {l}
Policyholder: {n}
Cardholder: {n}
Account holder: {n}
Beneficiary: {n}
Referred by: {n}
Referring doctor: Dr. {l}
Attending: Dr. {l}
Pharmacist: {f}
Technician: {f}
Installer: {l}
Dispatcher: {f}
Courier: {f} ({company})
Rep: {f}
Case worker: {n}
Caller: {n}
Caller name: {l}
Claimant: {n}
Interviewer: {f}
Candidate: {n}
Nominee: {n}
Presenter: {n}
Organizer: {f}
RSVP to {f} by {weekday}
RSVP: {n} +1
Ticket #{day}88 - {n} - {thing}
Order #{day}312 for {f}
Room {day} - {l}
Bed {day}: {l}, {f}
Unit {day} - {l}
Table {day}: {f} party of 4
{l}, party of 6
Booking confirmed for {f}.
Reservation for {n} on {weekday}.
under the name {l}
the booking is under {f} {l}
it should be under {l} or {f}
{n} - check in {month} {day}
{f} - cut and colour 3pm
{l} - oil change, {weekday}
{f} - piano 4:30
{f} swim lesson moved
pick {f} up at 3
drop {f} at {school}
walk with {f} 7am
{f} vet appt
Interview: {n}, {weekday}
Onboarding - {n}
Standup notes: {f} blocked on {thing}
Action: {f} to draft the {thing}.
Owner - {f}, due {weekday}
TODO ask {f} re {thing}
note: {n} prefers email
FYI {l} is not coming
reminder: pay {f} back
{f} owes me $20
lent {f} the drill
patient {n} reports mild pain
Spoke with {n} about the results.
{f} was seen at {hospital} today.
follow up with {l} in two weeks
Pt {l} rescheduled.
{n} has been enrolled in grade {day}.
{f} had a great day at daycare!
{f} was a bit sad at drop-off.
Please sign {f}'s permission slip.
{f} {l} is absent today.
Homework help for {f} on {weekday}
{f} can start the lease on {month} {day}.
{n} paid rent late again
Tenant {l} requests a new {thing}.
We showed the unit to {n}.
quote for {l} - {thing} repair
job at the {l} house, {street}
{f} finished the drywall
send the estimate to {f} {l}
your parcel was handed to {f}
driver {f} couldn't find the unit
{f} is your Dasher
{n} will deliver your order.
left it with your neighbour {f}
Hi {f}, your order from {shop} is here.
{f}, your table is ready.
{f} your {product} is ready for pickup
{n}, your ride is here
Ride with {f} in a grey sedan
paging {n} to gate {day}
{f} to the front please
next up: {f}
{f} scored twice!
{l} with the assist
great save by {f} last night
MVP goes to {n}
{n} won the raffle
{f} is in net {weekday}
{n} coaches my kid at {school}
We met with {n}, {n2} and {n3}.
Panel: {n}, {n2}
Thanks to {f}, {f2} and {f3}.
{n} will join {company} as director.
In loving memory of {n}
The {l} family thanks you.
the {l}s next door got a puppy
{f} {l} and family
Mr. and Mrs. {l}
{f} <3
{f}??
{f}!!!
{f}, you there?
{f}, wake up
{f}, dinner's ready
{f} - call me
{f}: k
{f}: lol no
{f}: who's bringing snacks
{n}: I'll handle it.
@{f} can you look
ok {f}
no worries {f}
sure thing {f}
yes {f}, will do
haha {f} stop
omg {f}
ugh {f} did it again
classic {f}
poor {f}
go {f}!
{f} lol
love that for {f}
hey {n}, it's been forever
hi {l}, just a heads up
Hello Mr. {l}, your {thing} is ready.
Good afternoon, {n}.
Good evening, Ms. {l}.
Hi everyone, {f} here.
hey guys it's {f}
hi it's {f}'s mom
This is {f}'s dad.
It's {n} from unit {day}.
This is Officer {l}.
Dr. {l}'s office calling.
Hi {f}, Dr. {l}'s office calling.
I'm {n} and I'm calling about {thing}.
I'm {f} {l}, the new supply teacher.
Hello, you're speaking with {f}.
Thanks for calling, my name is {f}.
You're chatting with {f} from {company}.
{f} here, how can I help?
Agent {f} has joined the chat.
{f} ended the chat.
Your ticket was picked up by {n}.
Hi {f}, I've reset your password.
Hi {f}, sorry for the delay.
Customer {n} called twice.
Caller says her name is {f}.
The customer, {l}, wants a refund.
Transferred to {f} in billing.
Please escalate to {n}.
I spoke with {f} yesterday and she said no.
As discussed with {l}, we will proceed.
Per {n}, the deadline is {weekday}.
According to {f}, it's done.
{f} mentioned you were looking for help.
{n} suggested I contact you.
I got your number from {f}.
{f} gave me your email.
My colleague {n} will follow up.
I've copied {f} on this email.
{f}, meet {f2}.
{f2} is taking over from {f}.
{f} is covering for {l} this week.
Who's on call, {f} or {f2}?
Shift swap: {f} for {f2}
{weekday} close: {f}, {f2}, {f3}
{f} - 9 to 5
{f}: opening shift
Schedule: {l} AM, {l2} PM
Crew: {f}, {f2}
Driver: {l} Truck {day}
Route {day} - {f}
{f} has the van today
{f} picked up the lumber
ask {f} where the ladder is
{f} will quote the roof
{n} needs the {thing} by {month}
Permit is under {l}.
Invoice {day}04 - {n}
Estimate for {n}, {street}
Deposit from {l} received.
{f} paid cash
e-transfer from {n}
You got an e-transfer from {f} {l}.
{n} requested money.
Rent from {f} and {f2} is in.
Lease for {n} and {n2}
Viewing with {f} at 6
Keys for {l} are in the lockbox.
The {l}s move out {month} {day}.
{f} is subletting my room
Hi {l} family, camp starts {weekday}.
{f} brought home a note.
{f} and {f2} did great in class.
Permission form for {n}
Grade {day}: {f} {l}
{f} needs indoor shoes
Pickup today is {f}'s grandma.
Ms. {l} will meet parents {weekday}.
Mr. {l}'s office hours are cancelled.
Your child {f} was sick today.
{n}, your prescription is ready.
Appointment for {f} {l} at {day}:30
Dr. {n} reviewed your results.
Seen by Dr. {l} on {month} {day}.
{f} says the pain is worse.
Spoke to mom, {f}, about meds.
{n} is due for a cleaning.
Your physio {f} is ready for you.
Package for {f} {l} left at side door.
Delivered to: {f}
Signed by: {l}
Recipient {n} not home.
Hi, I'm here for {f}.
Order for {f}!
{f}, your coffee's ready
two lattes for {l}
{f} ordered the pad thai
{f}'s paying this time
save a seat for {f}
{f} is bringing the cooler
don't tell {f}
surprise party for {f}!
{f} has no idea lol
ride with {f} or take the bus?
{f}'s coming to the cottage
we're staying at {f}'s cabin
{f} and the kids are at {park}
met {f} at {park}
bumped into {n} at {shop}
saw {f} leaving {hospital}
{f} works at {shop} now
{f} got into {school}!
{f} moved to {town}
{l} is from {town} originally
my buddy {f} is a huge {team} fan
{f} got us {team} tickets
{n} was traded to the {team}
{f} thinks the {team} will win the {cup}
{f}, happy {holiday}!
Happy {holiday}, {n}!
{holiday} dinner at {f}'s this year
{f} is hosting {holiday}
Merry Christmas {f} and family
reply to {f}
forward this to {n}
send {f} the photos
can you drive {f} home
help {f} move on {weekday}
meeting {f} at {day}
lunch? {f}
{f}? you coming?
pls ask {l} to sign
remember to thank {f}
say hi to {f} for me
give {f} a hug
wish {f} luck today
check on {f} later
pick up {f}'s meds
feed {f}'s cat
water {l}'s plants
call Mr. {l} re: {thing}
email Mrs. {l} the forms
tell Dr. {l} I'm late
ask Coach {f} about cleats
text Aunt {f} back
visit Grandpa {l} {weekday}
thank Uncle {f} for the cheque
{f} <3 {f2}
RIP {f}, we'll miss you
thinking of you, {f}
so sorry to hear about your dad, {f}
Congrats on the baby, {f} and {f2}!
Welcome baby {f}!
{f} turns {day} today
Cake for {f} at 3 in the break room
Farewell lunch for {n}
{n}'s retirement party
Signing off, {f}
Talk later, {f}
Take it easy, {f}
Later, {f}
-{f}
~{f}
({f})
Posted by {f} {l} on {month} {day}
Review by {n}
Photo: {n}
Words by {n}
Hosted by {f} and {f2}
"Great service!" - {n}
{n}, Verified Buyer
{f} from {town} writes:
{f} B. left a 5 star review
{f} was so helpful at the {shop} on {street}
Our technician {l} was on time.
Ask for {f} next time, she's great.
"""

# -- without names -------------------------------------------------------------

WITHOUT = """
hi just checking in
hey are you up?
heyy!!
hello, hope your week is going well
Hi, quick question for you.
Hey - are you free later?
yo call me
howdy, long time
good morning team
morning did you sleep ok
afternoon all, the {thing} arrived
evening everyone, still at work?
night night, sleep well
Hi there! Thanks for reaching out.
Hello, this is a reminder about your visit.
Dear customer, your application was received.
Dear resident, please find the notice attached.
Dear parents and guardians,
Dear colleagues,
Dear Team {company},
hey it's me again, new number
hi this is the {shop} on {street}
this is a test, please ignore
This is Human Resources.
it's raining, I'm outside
My name is on the list.
my order number is wrong
I'm running late, sorry.
I am at {shop} now.
Ask the front desk.
ask at the counter if the {thing} is done
Ask IT to send the {thing}.
just ask Google
tell the others to bring ice
Tell Support the {thing} is fixed.
call the office when you land
call {company} back before 5
text STOP to unsubscribe
message the group when ready
email {company} the {thing}
Email Billing the signed copy.
ping the server again
invite the whole team
is Wi-Fi included?
is {shop} open tonight
where's the {thing}
who's picking up the {thing}?
when is the {thing} due?
what did the landlord say?
how's the new {product}?
heard from {company}?
any word from the bank?
can someone cover my shift
could you swing by {weekday}?
will there be parking on {weekday}?
I'll check with the office.
waiting on Legal to reply
looping in the sales team
cc'ing Finance for visibility
The new {product} is out of stock.
FYI the build is red
OOO until {weekday}
Out sick today
working from home {weekday}
The {thing} left the warehouse.
Thanks for reaching out to {company}.
Thanks for shopping at {shop}.
thanks all
Thanks, everyone.
thanks so much!!
cheers to that
appreciate it
merci beaucoup
Thank you for your patience.
Thank you for choosing {company}.
sorry, running behind
congrats all
Congratulations to the whole team!
happy birthday!!
Happy {holiday}!
happy {holiday} everyone
Merry Christmas and Happy New Year
Wishing you a safe {holiday}.
We are closed for {holiday}.
{holiday} hours: 9 to 5
Sale ends {holiday} weekend
see you {weekday}
love you lots
Best regards,
Sincerely,
The {company} Team
Customer Care, {company}
Your friends at {shop}
Sent from my {product}
Dr. office called about the results.
The coach moved practice to {weekday}.
The nurse will take your vitals.
The principal emailed the parents.
my mom says hi
my dad will sign it
my sister is allergic to nuts
My daughter will be absent {weekday}.
my landlord won't answer
my friend recommended {company}
the tenant reported a leak
the client is unhappy
our contractor starts {weekday}
your technician is 10 minutes away
the {team} play {weekday}
Go {team} go!
{team} won 4-2 last night
did you watch the {team} game?
tickets for the {team} on {weekday}
{team} jersey, size large
wearing my {team} hoodie
{team} vs {team} tonight
The {cup} is coming to {place}.
They haven't won the {cup} since 1993.
{cup} final on {weekday}
{cup} playoffs start in {month}
watching the {cup} at {shop}
grabbed {shop} on the way
meet at the {shop} on {street}
gift card for {shop}
is that from {shop}?
picked it up at {shop} for $12
returning this to {shop}
{shop} has them on sale
order {shop} for lunch?
I work at {shop} now
shift at {shop} {weekday}
my {company} bill doubled
switched to {company} last {month}
{company} tech is coming between 8 and 12
{company} outage on {street}
{company} Rewards points expire soon
new {product} who dis
charge your {product} tonight
{product} update tonight
kids are at {school}
drop off at {school}
{school} is closed on {weekday}
{school} parent council meets {weekday}
she goes to {school} now
game at {school} gym
{school} bus is late again
taken to {hospital} last night
appointment at {hospital}, {weekday}
{hospital} visiting hours changed
parking at {hospital} is $18
donate to the {hospital} Foundation
I volunteer at {hospital}
walk in {park} later?
picnic at {park} {weekday}
{park} is flooded
meet you by the fountain in {park}
run through {park} at 7am
{street} is closed for paving
accident on {street}, avoid it
we moved to {street}
bus stop on {street} at {street}
new cafe on {street}
road trip to {town} on {weekday}
flights to {town} are cheap
my parents live in {town}
snowstorm warning for {town}
we grew up near {town}
{town} office is hiring
Greetings from {town}!
the {town} arena
weekend in {town}?
moving to {town} in {month}
Welcome to {town}
Meeting Minutes
Action Items
Next Steps
Terms and Conditions
Privacy Policy
Frequently Asked Questions
Contact Information
Emergency Procedures
Table of Contents
Executive Summary
Key Findings
Project Timeline
Budget Overview
Annual General Meeting
Parent Teacher Interviews
Holiday Schedule
Important Dates
What To Bring
How To Apply
Where To Park
Office Closed Monday
Community Garage Sale
Fire Drill Today
Wet Floor
Please Wait To Be Seated
No Parking Any Time
Exit Through Gift Shop
Grand Opening This Weekend
Now Hiring Drivers
Limited Time Offer
Buy One Get One Free
Free Delivery On All Orders
New Arrivals In Store
Your Order Has Shipped
Track Your Package
Reset Your Password
Verify Your Email
Update Payment Method
View In Browser
Add To Calendar
Join The Meeting
Leave A Review
NAME
NAME:
FIRST NAME
LAST NAME
DATE OF BIRTH
SIGNATURE
ADDRESS
PHONE NUMBER
EMERGENCY CONTACT
OFFICE USE ONLY
PLEASE PRINT CLEARLY
SECTION A: APPLICANT
TENANT INFORMATION
PATIENT CONSENT FORM
DELIVERY INSTRUCTIONS
TOTAL AMOUNT DUE
THANK YOU
WARNING: HIGH VOLTAGE
EMPLOYEES ONLY
DO NOT REMOVE
CAUTION HOT SURFACE
Name:
name: n/a
Name: TBD
Name: unknown
Name: see attached
Name of school: {school}
Name of hospital: {hospital}
Name of bank: {company}
Company name: {company}
Product name: {product}
File name: {thing}.pdf
Event name: {holiday} Party
Pet name not required
Street name and number
Username or password incorrect
Contact: the front office
Contact: {company} Support
Emergency contact: none listed
Student: ________
Teacher: TBA
Coach: to be confirmed
Member: since 2019
Employee ID required
Supervisor: on leave
Applicant: see page 2
Signature: required
Booked by: online
Passenger: adult
Attn: Accounts Payable
To: All Staff
From: Management
Cc: everyone
Deliver to: back door
Ship to: same as billing
Bill to: {company}
Landlord: {company} Properties
Occupant: vacant
Referred by: website
Rep: none
Caller: unknown number
Organizer: {school} Council
Ticket #{day}88 - {thing} broken
Order #{day}312 ready
Room {day} is booked
Unit {day} has no heat
Table {day} needs water
party of 6 at 7
Booking confirmed.
Reservation for two on {weekday}.
check in {month} {day}
cut and colour at 3pm
oil change {weekday}
swim lesson moved
pick up the kids at 3
vet appt {weekday}
Interview panel on {weekday}
Onboarding checklist
Standup notes: blocked on {thing}
Action: draft the {thing}.
TODO follow up re {thing}
note: prefers email
reminder: pay rent
lent out the drill
patient reports mild pain
follow up in two weeks
Please sign the permission slip.
Homework help on {weekday}
Lease starts {month} {day}.
rent is late again
quote for {thing} repair
finished the drywall
your parcel is at {shop}
driver couldn't find the unit
next up: {thing}
great save last night
Monday Night Football
Big Brother is on tonight
Boxing Day deals
Canada Day fireworks at {park}
Victoria Day long weekend
Family Day skate at the rink
Remembrance Day ceremony
Thanksgiving dinner at 5
Labour Day barbecue
Easter egg hunt at {park}
Eid Mubarak to all
Happy Diwali from all of us
Happy Lunar New Year
St. Patrick's Day pub crawl
Valentine's Day specials
Mother's Day brunch
Father's Day gift ideas
Black Friday starts early
Cyber Monday online only
Stanley Cup playoffs
Grey Cup party at our place
Super Bowl Sunday
World Cup qualifiers
Memorial Cup tickets
Blue Jays opening day
Maple Leafs lost again
Raptors parade route
Canadiens morning skate
Lost my Tim Hortons card
Costco run, need anything?
IKEA delivery window is 8 to 12
Shoppers points expire
Canadian Tire money
Sobeys flyer this week
Home Depot lumber order
Jean Coutu pharmacy refill
Uber Eats driver is here
SkipTheDishes order late
Air Canada flight delayed
WestJet gate change
Via Rail to {town}
GO train cancelled
Wealthsimple transfer pending
Hydro bill due
Bell technician no-show
Rogers Centre gate 5
Scotiabank Arena doors at 6
Will do.
Will call later.
May have to cancel.
Mark it complete.
Bill me later.
Grant application due {weekday}
Grace period ends {month} {day}
Hope this helps.
Joy of cooking class
Chase sent a fraud alert
Sue the company? no
Rich text only
Art show at {school}
Rose garden tour
April showers
May long weekend
June invoice attached
Summer hours in effect
Autumn menu launches
Penny drop moment
Frank discussion needed
Faith based groups welcome
Dawn patrol surf session
Melody and lyrics
Hunter green paint
Angel food cake
Star rating: 4.5
Honey garlic chicken
River levels are high
Sandy beach access
Victor's circle seating
Major repairs ahead
Ray of light
Don't stop now
Miles to go
Cliff edge, stay back
Lane closure overnight
Reed diffuser set
Drew a crowd
Pat on the back
Jack up the rear wheel
Guy wire replacement
Norm core is back
Chip and dip
Buck a shuck Tuesday
Carol singing at {shop}
Holly and ivy wreaths
Olive oil on sale
Ruby anniversary
Pearl earrings
Amber alert cancelled
Crystal clear water
Destiny calls
Max capacity 40
Roman numerals
Young adults section
Long term parking
West wing closed
Brown sugar, 2 cups
Green light from council
White noise machine
Black ice warning
Price match policy
King sheets, queen duvet
Church parking lot
Bell schedule changed
Rice cooker manual
Wood shop safety
Stone fruit season
Banks closed {weekday}
Page not found
Park entrance fee
Best price guaranteed
Ford recall notice
Cook time 45 minutes
Baker wanted part-time
Hill repeats tonight
Day shift only
Field trip form
Fox sighting near {park}
Bird flu update
Fish on Friday
Little league registration
Short staffed again
Strong winds expected
Power restored on {street}
Good to know
Sharp knives in drawer
Swift response appreciated
Read receipts off
Winter tires booked
Snow day!
Moon festival tonight
Waters receding
Rivers may flood
Street parking banned
House rules
Hall rental rates
Bridge closed {weekday}
Castle tour sold out
Knight's move in chess
Pope visit coverage
Carpenter ants again
Gardener comes {weekday}
Law office hours
Court date moved
Marsh boardwalk open
Lake advisory lifted
Forest fire ban
Woods behind the school
Bush party cancelled
Branch hours updated
hi mom
hey dad can you call
thanks grandma
ask your father
tell your sister dinner's ready
love you guys
good night sweetheart
hey babe
thanks buddy
ok boss
no worries mate
sure thing chief
hi folks
hello world
hey stranger
morning sunshine
welcome aboard!
see you soon friend
Good afternoon, everyone.
hey guys
hi it's your landlord
This is an automated message.
It's about unit {day}.
Dr. office calling to confirm.
I'm calling about {thing}.
I'm not sure yet.
I am writing to complain about {company}.
Hello, you're speaking with an assistant.
Thanks for calling {company}.
You're chatting with {company} Support.
Agent has joined the chat.
Your ticket was picked up.
I've reset your password.
Customer called twice.
The customer wants a refund.
Transferred to Billing.
Please escalate to Tier 2.
I spoke with them yesterday and they said no.
As discussed with Legal, we will proceed.
Per Policy, the deadline is {weekday}.
According to {company}, it's done.
I got your number from the website.
My colleague will follow up.
I've copied Accounting on this email.
Who's on call this weekend?
Shift swap needed {weekday}
{weekday} close: two people
Schedule posted in the kitchen
Crew of four tomorrow
Route {day} is delayed
picked up the lumber
Permit is under review.
Invoice {day}04 - {company}
Estimate for {street}
Deposit received.
e-transfer sent
Rent is in.
Lease for unit {day}
Viewing at 6 on {street}
Keys are in the lockbox.
Camp starts {weekday}.
Permission form attached
Grade {day} assembly
Indoor shoes required
Office hours are cancelled.
Your prescription is ready.
Your results are available online.
Pain is worse at night.
Due for a cleaning.
Package left at side door.
Delivered to: front porch
Signed by: not required
Recipient not home.
Hi, I'm here for the pickup.
Order for table {day}!
your coffee's ready
two lattes to go
who ordered the pad thai
save me a seat
bring the cooler
don't tell anyone
surprise party on {weekday}!
ride or take the bus?
going to the cottage
the kids are at {park}
met the whole crew at {park}
saw it at {shop}
got into {school}!
moved to {town}
originally from {town}
huge {team} fan
got us {team} tickets
traded to the {team}
I think the {team} will win the {cup}
{holiday} dinner at our place
who is hosting {holiday}
Merry Christmas to you and yours
reply when you can
forward this to the team
send me the photos
can you drive me home
help me move on {weekday}
meeting at {day}
lunch?
you coming?
pls ask them to sign
remember to say thanks
say hi to everyone for me
give the dog a hug
wish me luck today
check back later
pick up meds
feed the cat
water the plants
call the landlord re: {thing}
email the school the forms
tell the doctor I'm late
ask the coach about cleats
thinking of you
so sorry to hear the news
Congrats on the new home!
Cake at 3 in the break room
Farewell lunch {weekday}
Retirement party invite
Signing off for tonight
Talk later
Take it easy
Verified Buyer
Hosted by {company}
"Great service!" - Verified Customer
left a 5 star review
so helpful at the {shop} on {street}
Ask for details next time.
Stanley steamer booked for {weekday}
Harvey's drive thru was packed
Wendy's new combo
Mark's work boots on sale
Roots sweater, size medium
Simons gift receipt
Marshalls haul
Dollarama run
Reitmans closing sale
Laura Secord chocolates
Jane and Finch bus
Queen West patio
King and Bay office
Elgin County fair
Durham Region transit
Halton school board
Peel police report
York Region water advisory
Carleton University tour
Ryerson to rename
Macdonald-Cartier bridge
Champlain bridge traffic
Pearson arrivals level
Billy Bishop ferry
Trudeau airport delay
Lester B. Pearson terminal 1
John Hopkins study
Smith College tour
Jefferson County clerk
Lincoln Center tickets
Madison Square Garden
Washington State ferry
Jackson Hole trip
Houston, we have a problem
Franklin stove for sale
Bunsen burner broken
Murphy bed install
Phillips screwdriver
Allen key missing
Robertson screws
Mason jar lids
Duncan Hines mix
Betty Crocker icing
Ben and Jerry's run
Jack Daniel's honey
Johnson and Johnson recall
Kraft Dinner tonight
Purdy's order for {holiday}
Lee Valley catalogue
Winners and HomeSense hours
Sport Chek flyer
Tommy Hilfiger jacket
Calvin Klein socks
Michael Kors bag
Ralph Lauren polo
Kate Spade wallet
Louis Vuitton store opening
Henry's camera shop
Leon's mattress delivery
Brick warehouse sale
Ashley furniture order
Staples receipt
Best Buy pickup window
The Keg reservation
Montana's kids eat free
Kelsey's patio
Moxie's happy hour
Jack Astor's birthday freebie
"""

# -- lists ---------------------------------------------------------------------

SHOPS = (
    "Tim Hortons, Costco, Walmart, IKEA, Loblaws, Sobeys, Metro, Provigo, Maxi, Jean Coutu, "
    "Pharmaprix, Shoppers Drug Mart, Rexall, Canadian Tire, Home Hardware, Home Depot, Rona, "
    "Princess Auto, Peavey Mart, Giant Tiger, Dollarama, No Frills, FreshCo, Safeway, Save-On-Foods, "
    "Co-op, Farm Boy, Longo's, Fortinos, Zehrs, Winners, HomeSense, Marshalls, Sport Chek, Mark's, "
    "Roots, Aritzia, Lululemon, Simons, La Baie, Indigo, Chapters, Best Buy, The Source, Staples, "
    "Bureau en Gros, SAQ, LCBO, Harvey's, Swiss Chalet, St-Hubert, Boston Pizza, A&W, "
    "Mary Brown's, Booster Juice, Second Cup, Van Houtte, Benny & Co, McDonald's, Wendy's, "
    "Starbucks, Subway, Dairy Queen, Pizza Pizza, Pita Pit, Trader Joe's, Target, Kroger, "
    "Publix, Whole Foods, Walgreens, CVS, Lowe's, Menards, Wawa, Sheetz, Chick-fil-A, "
    "Panera, Chipotle, Dunkin', Jersey Mike's, Kohl's, Macy's, Nordstrom, Meijer, Wegmans"
).split(", ")

COMPANIES = (
    "Rogers, Bell, Telus, Fido, Koodo, Videotron, Freedom Mobile, Hydro One, Hydro-Québec, "
    "Enbridge, FortisBC, Enmax, Epcor, SaskPower, Purolator, Canada Post, FedEx, UPS, Canpar, "
    "Air Canada, WestJet, Porter, Via Rail, Desjardins, Scotiabank, RBC, TD, BMO, CIBC, Tangerine, "
    "Wealthsimple, Sun Life, Manulife, Intact, Netflix, Amazon, Crave, Spotify, Shopify, Kijiji, "
    "Instacart, DoorDash, Uber, Lyft, SkipTheDishes, Verizon, Comcast, Xfinity, Spectrum, "
    "Geico, Allstate, State Farm, Chase, Wells Fargo, PayPal, Venmo"
).split(", ")

TEAMS = (
    "Maple Leafs, Leafs, Canadiens, Habs, Senators, Sens, Jets, Flames, Oilers, Canucks, "
    "Blue Jays, Jays, Raptors, Argonauts, Argos, Alouettes, Tiger-Cats, Ticats, Blue Bombers, "
    "Roughriders, Stampeders, Elks, Redblacks, Toronto FC, Whitecaps, Marlies, Rocket, "
    "Bruins, Rangers, Red Wings, Blackhawks, Penguins, Avalanche, Yankees, Red Sox, Cubs, "
    "Dodgers, Lakers, Celtics, Warriors, Bulls, Packers, Cowboys, Chiefs, Eagles, Seahawks, "
    "Steelers, Patriots, Bills"
).split(", ")

CUPS = (
    "Stanley Cup, Grey Cup, Memorial Cup, Calder Cup, Vanier Cup, Brier, Super Bowl, World Series, "
    "World Cup, Davis Cup, Gold Cup, Presidents' Cup, Kelly Cup, Lombardi Trophy, Heisman, "
    "Lady Byng, Art Ross, Hart Trophy, Conn Smythe, Vince Lombardi Trophy"
).split(", ")

SCHOOLS = (
    "Lester B. Pearson High, Sir John A. Macdonald School, Laurier Elementary, Tommy Douglas "
    "Collegiate, Terry Fox Secondary, Roberta Bondar Public School, Pierre Elliott Trudeau High, "
    "Nellie McClung School, Marie-Victorin, École Louis-Riel, St. Joseph's Elementary, "
    "Holy Trinity, Earl Haig, Jarvis Collegiate, Glendale High, Westmount High, McGill, "
    "Queen's, Dalhousie, Laurentian, Humber College, Seneca, George Brown, John Abbott, "
    "Dawson College, Lincoln High, Jefferson Middle School, Washington Elementary, "
    "Franklin Academy, Roosevelt High, Kennedy Middle, Harvey Mudd, Johns Hopkins"
).split(", ")

HOSPITALS = (
    "Mount Sinai, SickKids, St. Michael's, Sunnybrook, Princess Margaret, Toronto General, "
    "St. Joseph's, Trillium Health, Credit Valley, Jewish General, Sainte-Justine, "
    "Maisonneuve-Rosemont, CHUM, Royal Victoria, Foothills, Peter Lougheed, "
    "Royal Alexandra, Misericordia, Vancouver General, BC Children's, Royal Columbian, "
    "Health Sciences Centre, Grace Hospital, Victoria General, Kingston General, "
    "Mayo Clinic, Cedars-Sinai, Mass General, St. Jude, Mount Auburn, Lenox Hill"
).split(", ")

PARKS = (
    "High Park, Trinity Bellwoods, Christie Pits, Riverdale Park, Stanley Park, Queen Elizabeth "
    "Park, Jeanne-Mance Park, Parc La Fontaine, Mount Royal, Assiniboine Park, Wascana, "
    "Kildonan Park, Point Pleasant, Victoria Park, Gage Park, Bowring Park, Major's Hill Park, "
    "Lincoln Park, Central Park, Golden Gate Park, Zilker Park, Piedmont Park, Washington Square"
).split(", ")

HOLIDAYS = (
    "Canada Day, Victoria Day, Family Day, Labour Day, Thanksgiving, Remembrance Day, Boxing Day, "
    "Christmas, Easter, Halloween, Diwali, Eid, Hanukkah, Lunar New Year, New Year, Ramadan, "
    "Vaisakhi, Kwanzaa, Louis Riel Day, Civic Holiday, Juneteenth, Memorial Day, Veterans Day, "
    "Independence Day, Good Friday, St. Patrick's Day"
).split(", ")

TOWNS = (
    "Kitchener, Guelph, Brampton, Markham, Vaughan, Oshawa, Peterborough, Sudbury, Timmins, "
    "Thompson, Churchill, Nelson, Prince George, Prince Albert, Fort McMurray, Lethbridge, "
    "Medicine Hat, Kelowna, Nanaimo, Kamloops, Vernon, Campbell River, Carleton Place, "
    "Drummondville, Sherbrooke, Moncton, Fredericton, Charlottetown, Corner Brook, Yellowknife, "
    "Franklin, Clinton, Madison, Jackson, Monroe, Houston, Austin, Charlotte, Raleigh, "
    "Columbus, Cleveland, Vancouver, Victoria, Lincoln, Washington"
).split(", ")

STREETS = (
    "Yonge Street, Bloor Street, Dundas Street, Spadina Avenue, Ossington, Sainte-Catherine, "
    "Saint-Denis, Saint-Laurent, Sherbrooke Street, Robson Street, Davie Street, Granville, "
    "Jasper Avenue, Whyte Avenue, Portage Avenue, Elgin Street, Bank Street, Barrington Street, "
    "Water Street, King Street, Queen Street, Main Street, John A. Macdonald Parkway, "
    "Macleod Trail, Deerfoot Trail, Wellington Road, Talbot Street, Simcoe Street, Kennedy Road, "
    "Lawrence Avenue, Sheppard Avenue, Finch Avenue, Martin Luther King Boulevard"
).split(", ")

# Names from the many communities of both countries, for the pool.
WORLD_FIRST = (
    "Aarav Aditi Aisha Ajay Amandeep Amara Amina Amir Ananya Anil Anjali Arjun Ayesha Deepak "
    "Divya Farah Gurpreet Harjit Harleen Imran Ishaan Jaspreet Kavita Kiran Manpreet Meera "
    "Mohammed Muhammad Nadia Navdeep Neha Omar Pooja Priya Rahul Rajesh Ravi Rohan Sana Sandeep "
    "Sanjay Shreya Simran Sunita Tanvir Usman Vikram Zainab Zara "
    "Wei Xin Mei Ling Jing Hui Yan Min Jun Ji Hyun Soo Jia Yu Tao Lei Na Fang Qiang Yuki Haruto "
    "Sakura Hiroshi Kenji Aiko Minh Linh Thanh Huong Tuan Anh Ngoc Siu Ka Wing Chi Ho "
    "Adaeze Chidi Chinedu Ngozi Emeka Ifeoma Obinna Kwame Kofi Ama Akua Abena Yaw Tendai Thabo "
    "Sipho Lindiwe Zanele Amani Baraka Wanjiru Njeri Kamau Fatou Mariama Moussa Ousmane Abdoulaye "
    "Ikechukwu Oluwaseun Babajide Temitope Yetunde Ayodele Selam Dawit Meron Hodan Abdi Ayaan "
    "Ahmed Ali Hassan Hussein Khalid Karim Youssef Mustafa Ibrahim Yasmin Layla Leila Rania Nour "
    "Hiba Salma Samira Tariq Faisal Bilal Hamza Mariam Reem Dina Sami Walid Nabil "
    "Jean Marie Luc Mathieu Geneviève Félix Zoé Léa Maude Étienne Benoît Gaétan Josée "
    "José Maria Luis Carlos Ana Sofia Diego Valentina Mateo Camila Ivan Olga Dmitri Katarzyna Piotr"
).split()
WORLD_LAST = (
    "Sharma Patel Singh Kaur Gill Sandhu Sidhu Dhillon Grewal Brar Mann Bains Sahota Johal "
    "Gupta Mehta Shah Iyer Nair Reddy Rao Verma Chopra Kapoor Banerjee Chatterjee Das Bose Joshi "
    "Desai Khan Ahmed Hussain Malik Qureshi Siddiqui Sheikh Chaudhry Rahman Islam Chowdhury "
    "Chen Wang Li Zhang Liu Yang Huang Zhao Wu Zhou Xu Sun Lin Wong Chan Cheung Leung Ng Ho "
    "Kim Lee Park Choi Jung Kang Cho Yoon Tanaka Sato Suzuki Takahashi Watanabe Nakamura "
    "Nguyen Tran Le Pham Huynh Hoang Vu Vo Dang Bui Do Ngo Duong "
    "Okafor Okonkwo Eze Obi Nwosu Adeyemi Adebayo Ogunleye Balogun Mensah Owusu Boateng Asante "
    "Dlamini Nkosi Ndlovu Moyo Mutasa Otieno Odhiambo Mwangi Kariuki Diallo Traoré Diop Ndiaye "
    "Keita Cissé Tesfaye Bekele Haile Warsame Farah "
    "Haddad Khoury Nassar Saleh Mansour Hamdan Aziz Rahimi Karimi Hosseini Ahmadi "
    "Tremblay Gagnon Roy Côté Bouchard Gauthier Morin Lavoie Fortin Ouellet Pelletier Bélanger "
    "Lévesque Bergeron Leblanc Girard Simard Boucher Caron Beaulieu Cloutier "
    "García Rodriguez Martinez Hernandez López Kowalski Nowak Petrov Ivanov Novak"
).split()

# Longer lines: two clauses, and the name in other places.

WITH += """
Hey, {f} here, running ten minutes late.
Just a heads up, {f} is bringing the kids.
Quick one: can {f} take the {thing}?
So {f} called and the {thing} is fine.
Turns out {f} had it the whole time.
Apparently {n} moved to {town} last {month}.
If {f} shows up, send him to me.
When you see {f}, give her the {thing}.
After {f} leaves, lock the back door.
Before we start, has anyone seen {f}?
Unless {l} signs today, we can't proceed.
Since {f} is away, I'll handle {weekday}.
I'll be at {f}'s until nine.
We're meeting {n} outside {shop}.
I left a voicemail for {f} earlier.
I got a text from {f} saying yes.
There's a {thing} here for {f}.
Somebody named {n} dropped off a {thing}.
The woman who called was {n}.
The guy from {company} was {f}.
The person to contact is {n}.
Your contact for this file is {n}.
The unit belongs to Mr. {l}.
The dog belongs to {f} next door.
That was {f} on the phone.
That email came from {n}.
This request was submitted by {f} {l}.
This message is from {f} at {school}.
Hi, {f}'s mom here, she'll be late.
Hello, I'm writing about my son {f}.
Good morning, this is Nurse {f} at {hospital}.
Hey it's {f} from the {team} game!
Hi it's {f}, we met at {shop}.
Me again, {f}.
Signed, a grateful parent, {n}
Love always, Grandma {f}
Thanks a million, {f} and {f2}
Cheers from all of us, especially {f}
Your pal, {f}
Sent on behalf of {n}, {company}
For questions, contact {n} at the office.
For access, see {f} in IT.
To book, ask for {f}.
Please make cheques payable to {n}.
Please forward to {f} {l}.
Kindly remind {l} about the deposit.
Could you let {f} know the {thing} is ready?
Would you mind asking {f} to move the car?
Do you know if {f} is free {weekday}?
Any idea why {f} left early?
Did {f} ever fix that {thing}?
Is {l} still your family doctor?
Are {f} and {f2} still together?
Was that {f} I saw at {park}?
Can't believe {f} is {day} already
So proud of {f} for finishing the race
Shoutout to {f} for covering {weekday}
Big thanks to {n} for the ride
Props to {f} and the night crew
Happy retirement, {n}!
Best of luck at {school}, {f}!
Sorry we missed you, {f}.
We loved having {f} in class.
{f} is doing much better, thanks for asking.
{f} has been coughing since {weekday}.
{f} won't nap without the blanket.
{f} can be picked up by her aunt {f2}.
{n} is allowed to pick up my child.
I, {n}, agree to the terms of the lease.
I, {f} {l}, give notice for unit {day}.
My tenant {f} moved out on {weekday}.
Our previous landlord, {n}, can confirm.
Reference: {n}, former supervisor
References available from {n} and {n2}.
Booked a haircut with {f} at {day}.
Lesson with {f} moved to {weekday}.
Tee time under {l}, 8:10
Two rooms held for the {l} party.
Curbside for {f}, blue car.
Leave the box with {n} please.
Buzz {l} at the door, unit {day}.
The gate code is for {f} only.
{f} has the alarm code.
Spare key is with {n} across the street.
"""

WITHOUT += """
Hey, running ten minutes late.
Just a heads up, the kids are coming.
Quick one: who can take the {thing}?
So the office called and it's fine.
Turns out it was here the whole time.
Apparently the shop moved to {town} last {month}.
If anyone shows up, send them to me.
When you see it, grab the {thing}.
After closing, lock the back door.
Before we start, has anyone seen the {thing}?
Unless payment arrives today, we can't proceed.
Since it's {holiday}, I'll handle {weekday}.
I'll be at work until nine.
We're meeting outside {shop}.
I left a voicemail for the dentist earlier.
I got a text from {company} saying yes.
There's a {thing} here for you.
Somebody dropped off a {thing}.
The one who called was from {company}.
The person to contact is listed below.
Your contact for this file is Support.
The unit belongs to the city.
The dog belongs next door.
That was the school on the phone.
That email came from {company}.
This request was submitted online.
This message is from {school}.
Hello, I'm writing about my order.
Good morning, this is the clinic at {hospital}.
Hey it's about the {team} game!
Me again, sorry.
Signed, a grateful parent
Love always, Grandma
Thanks a million, both of you
Cheers from all of us at {shop}
Sent on behalf of {company}
For questions, contact the office.
For access, see IT.
To book, call us.
Please make cheques payable to {company}.
Please forward to Accounts.
Kindly remind them about the deposit.
Could you let us know the {thing} is ready?
Would you mind moving the car?
Do you know if we're free {weekday}?
Any idea why the power went out?
Did anyone ever fix that {thing}?
Is that still your family doctor?
Are you two still coming?
Was that you I saw at {park}?
Can't believe it's {month} already
So proud of everyone for finishing the race
Shoutout to the night crew
Big thanks for the ride
Happy retirement!
Best of luck at {school}!
Sorry we missed you.
We loved having you in class.
Doing much better, thanks for asking.
Coughing since {weekday}.
Won't nap without the blanket.
Only guardians may pick up children.
I agree to the terms of the lease.
The tenant gives notice for unit {day}.
References available on request.
Booked a haircut at {day}.
Lesson moved to {weekday}.
Tee time 8:10
Two rooms held for the wedding.
Curbside pickup, blue car.
Leave the box at the door please.
Buzz at the door, unit {day}.
The gate code is for residents only.
Alarm code changed.
Spare key is under the mat.
"""

# -- round 4 ------------------------------------------------------------------
# Used only by the round 4 recipe (train/augment.py). A line that starts with "lc:" is always
# filled in lower case. {city} is a real Canadian or US place.

WITH4 = """
lc:i love {f} {l}
lc:i love {f} {l} so much
lc:{f} {l} is on fire tonight
lc:thinking about {l} again
lc:what did {l} say this time
lc:{l} for president
lc:can't believe {f} {l} did that
lc:watching {f} {l} live rn
lc:happy birthday {f} {l}!!
lc:the new {f} {l} album is great
lc:who else misses {f} {l}?
lc:according to {f} {l}, it's over
lc:omg {f} just texted me
lc:me and {f} are going
lc:idk ask {f}
lc:no way {f} said that
RT: {n} on the budget vote
{n} says he will not resign
{n} scores twice in the win
{n} just announced a new tour
Great interview with {n} on the radio
{l} is out for the season
{l}'s speech was something else
Can't stop listening to {n}
Huge fan of {n} #legend
"We can do better," says {n}
Police are looking for {n}, 34
Vote for {n} on {weekday}
{n} has died at 81
Just met {n} at the airport!!
| {f} | {thing} | {day} |
| {f} | Manager |
| {n} | {month} {day} |
| Assigned to | {f} |
| Owner | {l} |
{f} | Coordinator
{f} - {thing} review
{f}	{day}
- {f}: {thing} follow-up
* {n} (lead)
{n}, {city}
{n} of {city} confirmed it.
{n}, Project Manager
{n} | Director of Operations
{f}, {company}
Prepared by: J. {l}
cc: J. K. {l}
cc: M. {l}, A. {l}
Signed, R. {l}
Dr. A. {l} will see you now.
Per A. {l}, the file is closed.
J. {l} and K. {l} attended.
Contact J. K. {l} for details.
The report by T. {l} is attached.
{f} from {city} called about the {thing}.
{f} moved to {city} last {month}.
Say hi to {f} when you're in {city}.
{f} {l} of {company} will join the call.
""".strip().splitlines()

WITHOUT4 = """
lc:i love this song so much
lc:thinking about lunch again
lc:what did they say this time
lc:can't believe the game tonight
lc:watching the finals live rn
lc:who else misses summer?
lc:no way that just happened
lc:omg the weather today
lc:idk ask the front desk
lc:happy friday everyone!!
lc:the new album is great
lc:me and the boys are going
Grab me a Tim Hortons on the way
Stopping at Tim Hortons first
Road trip to {city} this weekend
We're spending a week in {city}.
{city} is the capital of the province.
{city} was lovely in {month}.
{city} is closed to traffic.
The {city} office is hiring.
Our {city} branch opens {weekday}.
Flights to {city} are delayed.
{company} of {city} announced layoffs.
{city} Motorworks
{city} Family Dental
{city} Holdings Ltd.
| {city} | {thing} | {day} |
| Location | {city} |
| Status | Pending |
| {thing} | Approved |
City: {city}
Branch: {city}
Destination: {city}
From {city} to {city} by train
The U.S. Department of Revenue
U.S. Citizen or permanent resident
P.S. Don't forget the {thing}.
See Appendix B. The {thing} is listed there.
Section C. Payment terms
Plan B. Call the office.
RT: budget vote moved to {weekday}
Police are looking for witnesses
Vote on {weekday} at {school}
Huge fan of this team #legend
Just landed at the airport!!
""".strip().splitlines()

# Sentences about a place, filled in lower case with a real place as {city}: never a name.
PLACES_LOWER = """
we're driving to {city} on friday
have you been to {city}?
{city} was freezing last week
our cabin is just outside {city}
meet me in {city} after work
she grew up near {city}
the bus to {city} is late again
how far is {city} from here
they opened a new store in {city}
i miss {city} so much
camping at {city} this weekend
flight to {city} got cancelled
traffic near {city} is awful
we stopped in {city} for gas
roads are closed around {city}
heading back to {city} tomorrow
{city} has the best poutine
is it snowing in {city} yet
moving to {city} in the spring
ferry to {city} leaves at noon
greetings from {city}!
a day trip to {city} sounds fun
the {city} game is on tonight
power is out in {city}
lake day up at {city}
""".strip().splitlines()

# -- legal and business documents ----------------------------------------------
# Agreements, letters, court documents, forms and business email (train/augment.py, legal_rows).
# {f} {l} {n} a person as above, {nm} a full name with a middle initial. Never a name:
# {co} a company, {CO} the same in capitals, {brand} its short name, {party} a defined term,
# {PARTY} the same in capitals, {role} a job title, {court} a court, {town} and {city} places,
# {street}, {month}, {weekday}, {day}, {year}, {num}, {money}.

LEGAL_WITH = """
Dear Mr {l},
Dear Mr. {l}:
Dear Ms {l},
Dear Ms. {l}:
Dear Mrs {l},
Dear Mrs. {l}:
Dear Mx {l},
Dear Dr {l},
Dear Dr. {l}:
Dear Ms {l}, further to our letter of {month} {day},
Dear Mr {l}, we act for {co} in this matter.
Dear {n},
Dear {f}: We are pleased to offer you the position of {role}.
Dear Mr {l} and Ms {l2},
Dear Mr. and Mrs. {l},
Dear Ms {l}, thank you for your letter.
Mr {l} and Mrs {l2}
Mr. {l} and Mrs. {l2} are the registered owners.
Mr {l} and Ms {l2} attended the hearing.
Mrs {l} and Mr {l2} signed the lease.
between Mr {l} and Mrs {l2}
Sincerely, Dr. {l}
Sincerely, Mr. {l}
Sincerely, Ms {l}
Yours truly, Dr. {n}
Yours sincerely, Mrs {l}
Regards, Mr. {l}
Sincerely yours, {n}
Yours faithfully, {nm}
represented by Mr {n}, a lawyer
represented by Ms {n}, a lawyer practising in {city}.
represented by Mrs {n}, of counsel
The applicant was represented by Mr {n}, a lawyer practising in {city}.
The Plaintiff is represented by {n}, barrister and solicitor.
The Defendant was represented by Ms {n} of {co}.
{brand} is represented by Mr. {l} in these proceedings.
The Government were represented by their Agent, Ms {n}, of the Ministry of Justice.
counsel for the Plaintiff, Mr {l}
counsel for the Defendant, Ms. {n}
Counsel for the Appellant: {n}
Counsel for the Respondent: {nm} and {n2}
{n}, for the Crown
{n}, for the respondent
{n}, counsel for the {party}
Attorneys for Plaintiff: {nm}, Esq.
{nm}, Esq.
{n}, Q.C.
{n}, K.C., for the intervener
Justice {l}
Justice {l} wrote
Justice {l} wrote the majority reasons.
Justice {l} dissented.
Justice {l} concurred with Justice {l2}.
the Honourable Justice {l}
The Honourable Justice {n}
Before the Honourable Justice {l}
BEFORE: The Honourable Mr. Justice {l}
Before: The Honourable Madam Justice {n}
The Honorable {n}, presiding
HONORABLE {nm}, United States District Judge
Judge {l} granted the motion.
Judge {n} presided over the hearing.
Chief Justice {l} delivered the judgment of the Court.
Associate Justice {l} delivered the opinion of the Court.
Magistrate Judge {l} recommended that the petition be denied.
Reasons for judgment of {l} J.
{l} J.A. (dissenting)
Present: {l} C.J. and {l2} J.
{l} v. {l2}
{l} v. {l2}, {year} SCC {num}
In {l} v. {l2}, the court held that the clause was void.
{n} v. {co}
{co} v. {n}
R. v. {l}
State of {town} v. {n}
Estate of {n}, Deceased
In re {n}, Debtor
IN THE MATTER OF {n}
BETWEEN: {n}, Plaintiff, and {co}, Defendant
{n} (Appellant)
Plaintiff {n} filed a complaint on {month} {day}, {year}.
Defendant {l} moved to dismiss the claim.
The witness, {n}, testified that the payment was made.
According to Mr {l}, the goods were never delivered.
The court found that Ms {l} had acted in good faith.
On {month} {day}, {year}, Mr {l} lodged an appeal.
By a letter of {day} {month} {year}, Mrs {l} informed the court.
The applicant's lawyer, Mr {l}, requested an adjournment.
His brother, {f} {l}, was also present.
Affidavit of {nm} sworn {month} {day}, {year}
I, {n}, of the City of {city}, make oath and say:
I, {nm}, solemnly declare that
this Agreement between {CO} and {n} (the "Executive")
between {co} and {n} (the "Executive").
between {co} and {nm} (the "Consultant")
This Employment Agreement is made between {co} (the "Company") and {n} (the "Employee").
THIS AGREEMENT is made by and between {CO} ("{brand}") and {n}, an individual (the "{party}").
entered into by and among {co}, {n}, and {n2} (collectively, the "Founders").
by and between {n}, an individual residing in {city}, and {co}
{n} (the "Guarantor") hereby guarantees the obligations of {brand}.
{n}, as trustee of the {l2} Family Trust
{co}, by its president {n}
By: /s/ {n}
By: /s/ {nm}
By:  /s/{n}
/s/ {n}
/s/ {nm}
/s/ {n}                    /s/ {n2}
By: {n}
By: {n}                    By: {n2}
By: /s/ {n}          By: /s/ {n2}
Name: {n} Title: {role}
Name: {nm} Title: {role}
Name: {n} Title: {role} Date: {month} {day}, {year}
Name:  {n}            Title:  {role}
Name: {n}              Name: {n2}
Name: {n}              Title: {role}              Date:
Name: {nm}
Print Name: {n}
Printed Name: {nm}
Its: {role} Name: {n}
Signed: {n}
Signature: /s/ {n}
Signed by {n} for and on behalf of {co}
Witness: {n}
WITNESS: /s/ {n}
Witnessed by: {n}
In the presence of: {nm}
Attention: {n}
Attention: {n}, {role}
Attention: {nm}, {role}
Attn: {n}, General Counsel
Attn: {n}, {role}
Attention: Mr. {l}
with a copy to: {n}, Esq.
With a copy (which shall not constitute notice) to: {co}, Attention: {n}
If to the Company: {co}, {num} {street}, Attention: {n}
If to the Executive: {n}, {num} {street}
Notices shall be sent to {n}, {role}, at the address above.
Copy to: {n} ({role})
c/o {n}
Contact: {n}, {role}, Telephone: {num}
Contact person: Ms {n}
Tenant: {n}
Tenants: {n} and {n2}
Landlord: {n}
Lessor: {n}
Lessee: {n}
Borrower: {n}
Co-Borrower: {n}
Guarantor: {nm}
Seller: {n}
Buyer: {n}
Vendor: {n}
Purchaser: {n}
Employee: {n}
Consultant: {n}
Executive: {nm}
Contractor: {n}
Client: {n}
Owner: {n}
Grantor: {n}
Beneficiary: {n}
Trustee: {nm}
Executor: {n}
Applicant: {n}
Claimant: {n}
Insured: {n}
Director: {n}
Secretary: {n}
Employee Name: {n}
Name of Applicant: {n}
Full legal name: {nm}
{n}, {role}
{n}, {role} of {co}
{nm}, {role}
{n} | {role} | {co}
{n} has been appointed {role} of {co}.
{co} announced that {n} will join the board as {role}.
The {role}, Mr. {l}, approved the budget.
{brand}'s {role}, {n}, signed the certificate.
I have attached the revised agreement for your review. Regards, {n}
Please find enclosed the executed copy. Best regards, {f}
{f}, can you send the signed lease to {n} by {weekday}?
Hi {f}, attached is the invoice for {co}. Thanks, {f2}
Please direct any questions to {n} at {brand}.
We spoke with Ms {l} regarding the outstanding account.
Further to your conversation with Mr {l}, we enclose the draft.
Our client, {n}, instructs us to accept the offer.
We represent {n} in connection with the above matter.
I am writing on behalf of my client, Mr {l}.
Re: {n} v. {co}
Re: Our client {n}
Re: Employment of {nm}
TO: {n} FROM: {n2}
From: {n} Sent: {weekday}, {month} {day}
Minutes recorded by {n}, Corporate Secretary.
Moved by {n}, seconded by {n2}.
Present: {n}, {n2}, {n3}
"""

LEGAL_WITHOUT = """
Dear Sir or Madam:
Dear Sir/Madam:
Dear Sirs,
Dear Counsel:
Dear Shareholders,
Dear Valued Client,
Dear Members of the Board,
Dear Landlord,
To Whom It May Concern:
{CO}
{co}
{CO} ("{brand}")
THIS AGREEMENT is made between {CO} and {CO}
This Agreement is entered into by {co}, a Delaware corporation ("{brand}").
{co}, a company incorporated under the laws of {town}
{CO}, a {town} corporation (the "Company")
{co} (hereinafter referred to as "{party}")
({party}) and {co} ("{brand}")
between {co} and {co}
on behalf of {CO}
For and on behalf of {co}
{CO} By:
Landlord: {co}
Landlord: {num} Ontario Inc.
Tenant: {co}
Borrower: {CO}
Seller: {co}
Client: {co}
The {party} shall pay the {party} within thirty days.
The {party} shall pay the {party} a royalty of {num}% of net sales.
The {party} may terminate this Agreement upon written notice to the {party}.
The {party} agrees to indemnify and hold harmless the {party}.
The {party} hereby grants to the {party} a non-exclusive license.
Each {party} represents and warrants that it has full authority.
{party} shall not assign this Agreement without the prior written consent of {party}.
{party} will deliver the Products to {party} at its own expense.
If {party} fails to perform, {party} may seek damages.
Upon request by {party}, {brand} shall provide reasonable assistance.
{brand} shall deliver the products to {brand}.
{brand} hereby appoints {party} as its exclusive distributor.
{brand} and {brand} agree as follows:
Any amounts paid by {brand} shall be credited against future royalties.
all rights of {brand} under this Agreement shall survive
the prior written consent of {brand}.
the products supplied by {brand} to its customers
WHEREAS {brand} is engaged in the business of manufacturing;
WHEREAS, {party} desires to purchase certain services from {brand};
NOW, THEREFORE, in consideration of the mutual covenants herein,
{party}:
{PARTY}:
{PARTY}: {CO}
THE {PARTY} AND THE {PARTY}
("{party}")
(the "{party}")
(each, a "{party}" and together, the "{party}")
"{party}" means the {party} and its Affiliates.
By:
By: ______________________
By:                    By:
By: ______________________ Name: ______________________
Name:
Name: ______________________ Title: ______________________
Name:                    Title:
Title:
Title: {role}
Title: {role}              Title: {role}
Title: Chief Executive Officer
Its: {role}
Its:
Signature:
Date:
Witness:
WITNESS my hand and seal
{PARTY}                    {PARTY}
Attention: {role}
Attention: General Counsel
Attention: Chief Financial Officer
Attn: Legal Department
Attn: {role}, {co}
Attn: Contracts Administration
with a copy to: General Counsel
Telephone: {num} Facsimile: {num}
If to the {party}: {co}, {num} {street}
Notices to {brand} shall be sent to the {role}.
IN WITNESS WHEREOF, the parties have executed this Agreement
IN WITNESS WHEREOF, the parties hereto have caused this Agreement to be executed by their duly authorized representatives.
In witness whereof the parties have executed this Agreement as of the date first above written.
{PARTY} AGREEMENT
MASTER SERVICES AGREEMENT
AMENDMENT NO. {num} TO THE {PARTY} AGREEMENT
EXHIBIT A
SCHEDULE B PRODUCTS AND PRICES
ARTICLE {num} REPRESENTATIONS AND WARRANTIES
ARTICLE {num} TERM AND TERMINATION
SECTION {num}. CONFIDENTIALITY
RECITALS
WITNESSETH:
DEFINITIONS AND INTERPRETATION
LIMITATION OF LIABILITY
INTELLECTUAL PROPERTY RIGHTS
GOVERNING LAW AND JURISDICTION
FORCE MAJEURE
ENTIRE AGREEMENT
MARKETING AND PROMOTION OF PRODUCTS
{num}. PAYMENT TERMS
{num}.{num} Delivery and Acceptance. The {party} will inspect all goods.
Confidential Information shall not include information that is publicly available.
This Agreement shall be governed by the laws of the State of {town}.
The Effective Date of this Agreement is {month} {day}, {year}.
Intellectual Property Rights shall remain with {brand}.
Net Sales, Gross Revenue and Territory have the meanings set out in Schedule A.
Purchase Order No. {num} dated {month} {day}
Source: {CO}, 10-K, {num}/{day}/{year}
Mr Chairman
Mr. Chairman, I move that the report be adopted.
Mr President
Mr. President, the motion is carried.
Madam Speaker
Mr. Speaker, I rise on a point of order.
Madam Chair, members of the committee,
Your Honour, the Crown is ready to proceed.
Your Honor, the defense rests.
My Lord, My Lady,
the Court of Appeal dismissed the appeal.
The Supreme Court of Canada granted leave to appeal.
{court}
IN THE {court}
The {court} held that the application was inadmissible.
The case was heard by the {court} on {month} {day}, {year}.
The applicant lodged an appeal with the {court}.
The Government submitted that the complaint was manifestly ill-founded.
The Ministry of Justice refused the request.
The District Prosecutor discontinued the investigation.
The Public Prosecutor's Office in {city} opened an inquiry.
relying on Article {num} of the Convention
under section {num} of the Criminal Code
THE FACTS
THE LAW
FOR THESE REASONS, THE COURT, UNANIMOUSLY,
Justice Department officials declined to comment.
the Department of Justice and the Attorney General
the Honourable Court may grant such further relief
Chief Executive Officer
President and Chief Executive Officer
Vice President, Business Development
General Counsel and Corporate Secretary
{role}, {co}
Yours truly,
Sincerely yours,
Legal Department, {co}
Filed with the U.S. Securities and Exchange Commission
registered with the U.S. Patent and Trademark Office
in accordance with U.S. Export Control Regulations
all amounts are stated in U.S. Dollars
the U.S. Treasury and the U.S. Congress
U.S. Federal Acquisition Regulation
U.S. Internal Revenue Code of 1986
U.S. Generally Accepted Accounting Principles
{CO}, a U.S. Corporation
under the N.Y. Business Corporation Law
pursuant to N.Y. General Obligations Law Section {num}
the N.J. Superior Court and the N.J. Department of Labor
appeal to the D.C. Circuit
a D.C. Limited Liability Company
the U.K. Data Protection Act
the U.K. Financial Conduct Authority
the B.C. Supreme Court
under the B.C. Business Corporations Act
P.O. Box {num}, {city}
send notices to P.O. Box {num}
delivery to any P.O. Address is not permitted
L.A. County Superior Court
S.C. Code of Laws
N.C. General Statutes
Please find attached the signed agreement for {co}.
The invoice for {money} is due on {month} {day}.
The board of directors of {co} met in {city}.
Shares of {brand} closed higher on {weekday}.
{brand} Products and {brand} Services are described in Schedule {num}.
"""
