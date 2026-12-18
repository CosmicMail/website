"""The invented mail the screenshot server holds.

Every person, company and address here is made up. Addresses use the `.example`
top-level domain, which is reserved and can never belong to anyone (RFC 2606).
Dates are relative to when the server starts, so the mail always looks recent.
"""

import struct
import time
import zlib
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime, make_msgid
from datetime import datetime, timezone

PASSWORD = "screenshots"

ME_HOME = ("Robin Ellis", "robin@ellis.example")
ME_WORK = ("Robin Ellis", "robin@northlight.example")

STANDARD_FOLDERS = [
    ("INBOX", None),
    ("Drafts", "\\Drafts"),
    ("Sent", "\\Sent"),
    ("Archive", "\\Archive"),
    ("Spam", "\\Junk"),
    ("Trash", "\\Trash"),
]


def png(width, height, top, bottom):
    """A small PNG with a vertical gradient, standing in for a photo."""
    rows = b""
    for y in range(height):
        t = y / max(height - 1, 1)
        colour = bytes(round(a + (b - a) * t) for a, b in zip(top, bottom))
        rows += b"\x00" + colour * width

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def pdf(title):
    """A one-page PDF holding a title, standing in for a real document."""
    text = f"BT /F1 24 Tf 72 720 Td ({title}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(text) + text + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return out


class Builder:
    def __init__(self):
        self.now = time.time()
        self.messages = []

    def add(self, folder, sender, to, subject, text, *, ago, flags=(), html=None,
            attachments=(), reply_to=None, cc=()):
        """Adds a message `ago` hours old and returns its Message-ID, for replies."""
        when = self.now - ago * 3600
        message = EmailMessage(policy=SMTP)
        message["From"] = f"{sender[0]} <{sender[1]}>"
        message["To"] = ", ".join(f"{n} <{a}>" for n, a in to)
        if cc:
            message["Cc"] = ", ".join(f"{n} <{a}>" for n, a in cc)
        message["Subject"] = subject
        message["Date"] = format_datetime(datetime.fromtimestamp(when, timezone.utc).astimezone())
        message_id = make_msgid(domain=sender[1].split("@")[1])
        message["Message-ID"] = message_id
        if reply_to:
            message["In-Reply-To"] = reply_to[-1]
            message["References"] = " ".join(reply_to)
        message.set_content(text)
        if html:
            message.add_alternative(html, subtype="html")
        for name, kind, data in attachments:
            maintype, subtype = kind.split("/")
            message.add_attachment(data, maintype=maintype, subtype=subtype, filename=name)
        self.messages.append({"folder": folder, "raw": message.as_bytes(), "flags": list(flags), "when": when})
        return message_id


# People
MAYA = ("Maya Ellis", "maya@ellis.example")
SAM = ("Sam Okafor", "sam.okafor@fellwalkers.example")
PRIYA = ("Priya Raman", "priya@raman.example")
TOM = ("Tom Whitlock", "tom@whitlock.example")
JONAS = ("Jonas Berg", "jonas@harbourfestival.example")
ANA = ("Ana Sousa", "ana@northlight.example")
LEO = ("Leo Hart", "leo@northlight.example")
HEARTHSIDE = ("Hearthside Books", "letters@hearthside.example")
RAIL = ("Coastline Rail", "tickets@coastlinerail.example")
SURGERY = ("Elm Street Dental", "appointments@elmstreetdental.example")
ALLOTMENT = ("Brook Lane Allotments", "committee@brooklane.example")
ENERGY = ("Meadow Energy", "hello@meadowenergy.example")
PRINT = ("Paperclip Print Co.", "accounts@paperclipprint.example")
FORECAST = ("Fjord Weather", "weekend@fjordweather.example")
LOTTERY = ("Prize Department", "winner@claim-now.example")

SEEN, STAR, ANSWERED = "\\Seen", "\\Flagged", "\\Answered"

BOOKS_HTML = """<!DOCTYPE html>
<html><body style="margin:0;background:#f4efe6;font-family:Georgia,serif;color:#2b2520">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:32px 16px">
<table width="560" cellpadding="0" cellspacing="0" style="background:#fffaf2;border-radius:6px">
<tr><td style="padding:28px 36px 8px;font-size:13px;letter-spacing:3px;text-transform:uppercase;color:#9a3b26">Hearthside Books &middot; Winter letter</td></tr>
<tr><td style="padding:0 36px;font-size:34px;line-height:1.15">Twelve books for the darkest weeks of the year</td></tr>
<tr><td style="padding:24px 36px">
  <table cellpadding="0" cellspacing="6"><tr>
    <td style="width:34px;height:150px;background:#9a3b26;border-radius:3px"></td>
    <td style="width:26px;height:150px;background:#2f4858;border-radius:3px"></td>
    <td style="width:40px;height:150px;background:#b07d2a;border-radius:3px"></td>
    <td style="width:30px;height:150px;background:#5b7553;border-radius:3px"></td>
    <td style="width:22px;height:150px;background:#c46a4b;border-radius:3px"></td>
    <td style="width:36px;height:150px;background:#3d3a5c;border-radius:3px"></td>
    <td style="width:28px;height:150px;background:#8c7a55;border-radius:3px"></td>
    <td style="width:34px;height:150px;background:#7a4e3a;border-radius:3px"></td>
  </tr></table>
</td></tr>
<tr><td style="padding:0 36px;font-size:17px;line-height:1.6">
  <p>Dear Robin,</p>
  <p>The shop smells of oranges and old paper again, which can only mean one thing. We asked the whole team for the book they'd press into a friend's hands this winter, and the answers ran from a slim Norwegian ghost story to an eight-hundred-page family saga that nobody regrets.</p>
  <p style="font-size:15px;color:#6b5d50">Booksellers' picks, signed copies and the January reading group are all in the shop from Saturday.</p>
</td></tr>
<tr><td style="padding:16px 36px 36px"><a href="https://hearthside.example/winter" style="display:inline-block;background:#9a3b26;color:#fffaf2;padding:12px 22px;border-radius:4px;text-decoration:none;font-family:Helvetica,Arial,sans-serif;font-size:15px">See the twelve</a></td></tr>
</table>
<p style="font-family:Helvetica,Arial,sans-serif;font-size:12px;color:#8c8075">Hearthside Books, 4 Mill Row &middot; You signed up in the shop &middot; <a href="https://hearthside.example/unsubscribe" style="color:#8c8075">Unsubscribe</a></p>
</td></tr></table></body></html>"""

TICKET_HTML = """<!DOCTYPE html>
<html><body style="margin:0;background:#eef2f5;font-family:Helvetica,Arial,sans-serif;color:#1d2a33">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:28px 16px">
<table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:10px;overflow:hidden">
<tr><td style="background:#0f5c6e;color:#ffffff;padding:20px 28px;font-size:20px;font-weight:bold">Coastline Rail</td></tr>
<tr><td style="padding:24px 28px 4px;font-size:15px;color:#5a6b75">Booking reference</td></tr>
<tr><td style="padding:0 28px;font-size:28px;font-weight:bold;letter-spacing:2px">K7Q-4MRT</td></tr>
<tr><td style="padding:20px 28px">
  <table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #d6dee3;border-radius:8px">
  <tr><td style="padding:16px"><div style="font-size:13px;color:#5a6b75">Mon 22 Dec &middot; 09:04</div><div style="font-size:20px;font-weight:bold">Bristol Temple Meads</div></td>
      <td style="padding:16px;font-size:22px;color:#0f5c6e" align="center">&rarr;</td>
      <td style="padding:16px" align="right"><div style="font-size:13px;color:#5a6b75">14:37</div><div style="font-size:20px;font-weight:bold">Edinburgh Waverley</div></td></tr>
  <tr><td colspan="3" style="padding:12px 16px;border-top:1px solid #d6dee3;font-size:14px;color:#5a6b75">Coach C &middot; Seats 41, 42 &middot; 2 adults &middot; Off-peak return</td></tr>
  </table>
</td></tr>
<tr><td style="padding:0 28px 28px;font-size:14px;line-height:1.5;color:#5a6b75">Your e-tickets are attached. Show them on your phone or print them; either works at the gates.</td></tr>
</table></td></tr></table></body></html>"""

FORECAST_HTML = """<!DOCTYPE html>
<html><body style="margin:0;background:#16212b;font-family:Helvetica,Arial,sans-serif;color:#e8eef2">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:28px 16px">
<table width="520" cellpadding="0" cellspacing="0">
<tr><td style="font-size:14px;color:#8fb3c9;padding-bottom:6px">Your weekend in the hills</td></tr>
<tr><td style="font-size:30px;font-weight:bold;padding-bottom:20px">Crisp, clear and cold</td></tr>
<tr><td><table width="100%" cellpadding="0" cellspacing="8"><tr>
  <td style="background:#20303d;border-radius:8px;padding:16px" align="center"><div style="color:#8fb3c9">Sat</div><div style="font-size:34px">&#9728;</div><div style="font-size:20px">4&deg;</div></td>
  <td style="background:#20303d;border-radius:8px;padding:16px" align="center"><div style="color:#8fb3c9">Sun</div><div style="font-size:34px">&#9925;</div><div style="font-size:20px">2&deg;</div></td>
  <td style="background:#20303d;border-radius:8px;padding:16px" align="center"><div style="color:#8fb3c9">Mon</div><div style="font-size:34px">&#10052;</div><div style="font-size:20px">-1&deg;</div></td>
</tr></table></td></tr>
<tr><td style="padding-top:16px;font-size:15px;line-height:1.5;color:#c3d3dd">Frost on the tops by Sunday morning. Good visibility until Monday, when light snow comes in from the north-east.</td></tr>
</table></td></tr></table></body></html>"""


def home(b):
    me = [ME_HOME]
    lunch = [b.add("INBOX", MAYA, me, "Saturday lunch", "Hi Robin,\n\nAre you still up for lunch at ours on Saturday? Dad says he's making the soup, so maybe bring something sweet as a backup.\n\nAround one?\n\nMaya", ago=30, flags=[SEEN, ANSWERED])]
    lunch.append(b.add("Sent", ME_HOME, [MAYA], "Re: Saturday lunch", "One is perfect. I'll bring the good bread and a lemon tart.\n\nRobin", ago=28, flags=[SEEN], reply_to=lunch))
    b.add("INBOX", MAYA, me, "Re: Saturday lunch", "Perfect. Kids have already asked if you're bringing the tart.\n\nPark on the road, the drive is full of bikes.\n\nMaya", ago=1.2, reply_to=lunch)

    b.add("INBOX", SAM, me, "Photos from the ridge walk", "Here are the best ones from Sunday. The light on the second summit was ridiculous.\n\nSame time next month?\n\nSam",
          ago=5, attachments=[
              ("ridge-01.png", "image/png", png(320, 200, (230, 160, 90), (60, 70, 110))),
              ("ridge-02.png", "image/png", png(320, 200, (180, 210, 235), (70, 110, 90))),
              ("summit.png", "image/png", png(320, 200, (250, 200, 140), (110, 60, 80))),
          ])
    b.add("INBOX", HEARTHSIDE, me, "Twelve books for the darkest weeks of the year", "Twelve books for the darkest weeks of the year. Read it at https://hearthside.example/winter", ago=8, html=BOOKS_HTML)
    b.add("INBOX", RAIL, me, "Your tickets: Bristol to Edinburgh, 22 December", "Booking reference K7Q-4MRT. Mon 22 Dec, 09:04 Bristol Temple Meads to 14:37 Edinburgh Waverley. Coach C, seats 41 and 42.",
          ago=20, flags=[SEEN, STAR], html=TICKET_HTML, attachments=[("e-tickets.pdf", "application/pdf", pdf("Coastline Rail e-tickets K7Q-4MRT"))])
    book = [b.add("INBOX", PRIYA, me + [TOM], "Book club: January pick", "Hello both,\n\nShortlist for January: the lighthouse one, the Norwegian ghost story, or the very long family saga Tom keeps mentioning.\n\nVotes by Friday please!\n\nPriya", ago=46, flags=[SEEN])]
    book.append(b.add("INBOX", TOM, [PRIYA, ME_HOME], "Re: Book club: January pick", "Saga. It's 800 pages but you won't notice. Trust me.\n\nTom", ago=40, flags=[SEEN], reply_to=book))
    b.add("INBOX", FORECAST, me, "Weekend: crisp, clear and cold", "Frost on the tops by Sunday morning. Good visibility until Monday.", ago=50, flags=[SEEN], html=FORECAST_HTML)
    b.add("INBOX", SURGERY, me, "Reminder: check-up on 6 January at 10:20", "Hello Robin,\n\nThis is a reminder of your check-up at Elm Street Dental on Tuesday 6 January at 10:20.\n\nIf you need to change it, just reply to this email.\n\nElm Street Dental", ago=74, flags=[SEEN])
    b.add("INBOX", ALLOTMENT, me, "Seed swap and AGM, 17 January", "Dear plot holders,\n\nThe seed swap is back in the village hall on 17 January, followed by the AGM. Bring spare seed in labelled envelopes, and a mug.\n\nThe committee", ago=96, flags=[SEEN])
    b.add("INBOX", ENERGY, me, "Your December statement is ready", "Your statement for December is ready to view in your account. Nothing to pay: you're £18.40 in credit.", ago=120, flags=[SEEN])
    b.add("INBOX", SAM, me, "Ridge walk on Sunday?", "Weather looks good for Sunday. Meet at the car park at 8? I'll bring the flask.\n\nSam", ago=150, flags=[SEEN, ANSWERED])
    b.add("Sent", ME_HOME, [SAM], "Re: Ridge walk on Sunday?", "In. I'll bring the sandwiches.", ago=148, flags=[SEEN])
    b.add("Archive", RAIL, me, "Your journey is confirmed", "Thanks for travelling with Coastline Rail.", ago=900, flags=[SEEN])
    b.add("Drafts", ME_HOME, [PRIYA], "Re: Book club: January pick", "Saga gets my vote too, as long as we give ourselves", ago=3, flags=[SEEN, "\\Draft"])
    b.add("Spam", LOTTERY, me, "You have been selected!!!", "Claim your prize now.", ago=12)
    b.add("Travel", RAIL, me, "Seat reservations for your return", "Your seats for the return journey on 2 January are confirmed.", ago=200, flags=[SEEN])
    b.add("Receipts", HEARTHSIDE, me, "Your order from Hearthside Books", "Thanks for your order. Two books, collected in the shop.", ago=300, flags=[SEEN])


def work(b):
    me = [ME_WORK]
    poster = [b.add("INBOX", JONAS, me, "Harbour Festival poster, round 2", "Hi Robin,\n\nThanks for the first round, the committee loved the tide-line idea. Two notes:\n\n1. Could the date be bigger? People read it from across the street.\n2. The sponsor logos need a white strip along the bottom.\n\nCould we see round two by Thursday?\n\nJonas", ago=26, flags=[SEEN, ANSWERED, STAR])]
    poster.append(b.add("Sent", ME_WORK, [JONAS], "Re: Harbour Festival poster, round 2", "Hi Jonas,\n\nBoth make sense. Round two attached: bigger date and a white strip for the logos.\n\nRobin", ago=6, flags=[SEEN], reply_to=poster,
                        attachments=[("harbour-festival-poster-r2.pdf", "application/pdf", pdf("Harbour Festival poster, round 2"))]))
    b.add("INBOX", JONAS, me, "Re: Harbour Festival poster, round 2", "That's the one. Sending it to the printers today.\n\nThank you!\nJonas", ago=0.6, reply_to=poster)
    b.add("INBOX", ANA, me + [LEO], "Friday demo: running order", "Morning both,\n\nFriday's demo: festival posters first, then the café menus, then the website mock-ups. Ten minutes each.\n\nAna", ago=4)
    b.add("INBOX", PRINT, me, "Invoice INV-2041", "Hello,\n\nPlease find attached invoice INV-2041 for the café menu print run.\n\nPaperclip Print Co.", ago=28, flags=[SEEN],
          attachments=[("INV-2041.pdf", "application/pdf", pdf("Invoice INV-2041"))])
    b.add("INBOX", LEO, me, "Type specimens are in", "The specimen books came this morning. They're on the big table.", ago=55, flags=[SEEN])
    b.add("Clients", JONAS, me, "Harbour Festival brief", "The brief for next summer's festival.", ago=400, flags=[SEEN])


def accounts():
    b = Builder()
    home(b)
    home_messages, b.messages = b.messages, []
    work(b)
    return [
        {"login": ME_HOME[1], "password": PASSWORD, "messages": home_messages,
         "folders": STANDARD_FOLDERS + [("Travel", None), ("Receipts", None), ("Family", None)]},
        {"login": ME_WORK[1], "password": PASSWORD, "messages": b.messages,
         "folders": STANDARD_FOLDERS + [("Clients", None), ("Invoices", None)]},
    ]
