#!/usr/bin/env python3
"""A small IMAP server holding invented mail, for taking screenshots of CosmicMail.

It keeps everything in memory, listens on this machine only, and speaks just enough
IMAP4rev1 (with MOVE, UIDPLUS and SPECIAL-USE) for CosmicMail to sync, read, star,
move and delete. Nothing is written to disk: restart it to get the original mail back.

    python3 -I imap_server.py --cert work/localhost.pem --key work/localhost-key.pem
"""

import argparse
import asyncio
import importlib.util
import re
import ssl
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
CAPABILITIES = "IMAP4rev1 LITERAL+ UIDPLUS MOVE SPECIAL-USE"


class Message:
    def __init__(self, uid, raw, flags, when):
        self.uid = uid
        self.raw = raw
        self.flags = set(flags)
        self.when = when

    def header(self):
        end = self.raw.find(b"\r\n\r\n")
        return self.raw if end < 0 else self.raw[: end + 4]

    def internaldate(self):
        t = time.gmtime(self.when)
        return f'"{t.tm_mday:02d}-{MONTHS[t.tm_mon - 1]}-{t.tm_year} {t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d} +0000"'


class Folder:
    def __init__(self, name, special=None):
        self.name = name
        self.special = special
        self.uidvalidity = int(time.time()) & 0x7FFFFFFF
        self.uidnext = 1
        self.messages = []

    def add(self, raw, flags=(), when=None):
        message = Message(self.uidnext, raw, flags, when or time.time())
        self.uidnext += 1
        self.messages.append(message)
        return message


def load_accounts():
    spec = importlib.util.spec_from_file_location("seed_mail", HERE / "mail.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    accounts = {}
    for account in module.accounts():
        folders = {}
        for name, special in account["folders"]:
            folders[name] = Folder(name, special)
        for item in sorted(account["messages"], key=lambda m: m["when"]):
            folders[item["folder"]].add(item["raw"], item["flags"], item["when"])
        accounts[account["login"]] = {"password": account["password"], "folders": folders}
    return accounts


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def tokens(line):
    """Split a command line into atoms, quoted strings and bytes (from literals).
    Parenthesised and bracketed groups stay whole, as one string."""
    out, i = [], 0
    while i < len(line):
        c = line[i]
        if c == " ":
            i += 1
        elif isinstance(c, bytes):
            out.append(c)
            i += 1
        elif c == '"':
            i += 1
            text = ""
            while line[i] != '"':
                if line[i] == "\\":
                    i += 1
                text += line[i]
                i += 1
            out.append(text)
            i += 1
        elif c == "(":
            depth, start = 0, i
            while True:
                if line[i] == "(":
                    depth += 1
                elif line[i] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                i += 1
            out.append("".join(line[start : i + 1]))
            i += 1
        else:
            start = i
            depth = 0
            while i < len(line) and (depth or line[i] != " ") and not isinstance(line[i], bytes):
                if line[i] in "[(":
                    depth += 1
                elif line[i] in "])":
                    depth -= 1
                i += 1
            out.append("".join(line[start:i]))
    return out


def sequence(text, highest):
    """The numbers named by an IMAP sequence set such as 1:4,7,9:*."""
    wanted = set()
    for part in text.split(","):
        if ":" in part:
            a, b = part.split(":")
            a = highest if a == "*" else int(a)
            b = highest if b == "*" else int(b)
            wanted.update(range(min(a, b), max(a, b) + 1))
        else:
            wanted.add(highest if part == "*" else int(part))
    return wanted


def flag_list(text):
    return [f for f in text.strip("()").split() if f]


class Session:
    def __init__(self, accounts, reader, writer):
        self.accounts = accounts
        self.reader = reader
        self.writer = writer
        self.user = None
        self.folder = None
        self.read_only = True

    def send(self, data):
        if isinstance(data, str):
            data = data.encode()
        self.writer.write(data)

    async def read_command(self):
        """One command, with any literals read in. Returns a list of str and bytes pieces."""
        parts = []
        while True:
            line = await self.reader.readline()
            if not line:
                return None
            line = line.decode("utf-8", "replace").rstrip("\r\n")
            literal = re.search(r"\{(\d+)(\+?)\}$", line)
            if not literal:
                parts.append(line)
                return parts
            parts.append(line[: literal.start()])
            if not literal.group(2):
                self.send("+ go ahead\r\n")
                await self.writer.drain()
            parts.append(await self.reader.readexactly(int(literal.group(1))))

    async def run(self):
        self.send(f"* OK [CAPABILITY {CAPABILITIES}] Screenshot IMAP ready\r\n")
        while True:
            await self.writer.drain()
            parts = await self.read_command()
            if parts is None:
                return
            line = []
            for part in parts:
                line.extend(part if isinstance(part, str) else [part])
            words = tokens(line)
            if len(words) < 2:
                self.send("* BAD empty command\r\n")
                continue
            tag, command, args = words[0], words[1].upper(), words[2:]
            if command == "UID":
                command, args, uid = "UID " + args[0].upper(), args[1:], True
            else:
                uid = False
            try:
                done = self.handle(tag, command, args, uid)
            except Exception as error:  # a broken command must not stop the server
                print(f"error in {command} {args!r}: {error!r}", file=sys.stderr)
                self.send(f"{tag} BAD {type(error).__name__}\r\n")
                continue
            if done:
                await self.writer.drain()
                return

    def ok(self, tag, text="done"):
        self.send(f"{tag} OK {text}\r\n")

    def folders(self):
        return self.accounts[self.user]["folders"]

    def handle(self, tag, command, args, uid):
        if command == "CAPABILITY":
            self.send(f"* CAPABILITY {CAPABILITIES}\r\n")
            return self.ok(tag)
        if command == "NOOP" or command == "CHECK":
            return self.ok(tag)
        if command == "LOGOUT":
            self.send("* BYE see you\r\n")
            self.ok(tag)
            return True
        if command == "LOGIN":
            user, password = (a.decode() if isinstance(a, bytes) else a for a in args[:2])
            account = self.accounts.get(user)
            if account and account["password"] == password:
                self.user = user
                return self.ok(tag, f"[CAPABILITY {CAPABILITIES}] logged in")
            return self.send(f"{tag} NO [AUTHENTICATIONFAILED] wrong user or password\r\n")
        if self.user is None:
            return self.send(f"{tag} NO log in first\r\n")

        if command in ("LIST", "LSUB"):
            for folder in self.folders().values():
                attributes = ["\\HasNoChildren"] + ([folder.special] if folder.special else [])
                self.send(f'* {command} ({" ".join(attributes)}) "/" {quote(folder.name)}\r\n')
            return self.ok(tag)
        if command in ("SELECT", "EXAMINE"):
            folder = self.find(args[0])
            if not folder:
                return self.send(f"{tag} NO no such folder\r\n")
            self.folder, self.read_only = folder, command == "EXAMINE"
            unseen = [i + 1 for i, m in enumerate(folder.messages) if "\\Seen" not in m.flags]
            self.send("* FLAGS (\\Answered \\Flagged \\Deleted \\Seen \\Draft)\r\n")
            self.send("* OK [PERMANENTFLAGS (\\Answered \\Flagged \\Deleted \\Seen \\Draft \\*)] ok\r\n")
            self.send(f"* {len(folder.messages)} EXISTS\r\n* 0 RECENT\r\n")
            if unseen:
                self.send(f"* OK [UNSEEN {unseen[0]}] first unseen\r\n")
            self.send(f"* OK [UIDVALIDITY {folder.uidvalidity}] ok\r\n")
            self.send(f"* OK [UIDNEXT {folder.uidnext}] ok\r\n")
            mode = "READ-ONLY" if self.read_only else "READ-WRITE"
            return self.ok(tag, f"[{mode}] {command} completed")
        if command == "STATUS":
            folder = self.find(args[0])
            if not folder:
                return self.send(f"{tag} NO no such folder\r\n")
            values = {
                "MESSAGES": len(folder.messages),
                "RECENT": 0,
                "UIDNEXT": folder.uidnext,
                "UIDVALIDITY": folder.uidvalidity,
                "UNSEEN": sum("\\Seen" not in m.flags for m in folder.messages),
            }
            items = " ".join(f"{k} {values[k]}" for k in flag_list(args[1].upper()) if k in values)
            self.send(f"* STATUS {quote(folder.name)} ({items})\r\n")
            return self.ok(tag)
        if command == "CREATE":
            name = args[0]
            self.folders().setdefault(name, Folder(name))
            return self.ok(tag)
        if command == "DELETE":
            self.folders().pop(args[0], None)
            return self.ok(tag)
        if command == "RENAME":
            folder = self.folders().pop(args[0])
            folder.name = args[1]
            self.folders()[args[1]] = folder
            return self.ok(tag)
        if command in ("SUBSCRIBE", "UNSUBSCRIBE"):
            return self.ok(tag)
        if command == "APPEND":
            folder = self.find(args[0])
            raw = next(a for a in args if isinstance(a, bytes))
            flags = next((flag_list(a) for a in args[1:] if isinstance(a, str) and a.startswith("(")), [])
            message = folder.add(raw, flags)
            return self.ok(tag, f"[APPENDUID {folder.uidvalidity} {message.uid}] appended")

        if self.folder is None:
            return self.send(f"{tag} NO select a folder first\r\n")
        folder = self.folder
        if command in ("CLOSE", "UNSELECT"):
            if command == "CLOSE" and not self.read_only:
                folder.messages = [m for m in folder.messages if "\\Deleted" not in m.flags]
            self.folder = None
            return self.ok(tag)
        if command in ("SEARCH", "UID SEARCH"):
            return self.search(tag, args, uid)
        if command in ("FETCH", "UID FETCH"):
            for number, message in self.pick(args[0], uid):
                self.send(f"* {number} FETCH (")
                self.fetch(message, args[1], uid)
                self.send(")\r\n")
                if "BODY[" in args[1].upper() and not self.read_only:
                    message.flags.add("\\Seen")
            return self.ok(tag)
        if command in ("STORE", "UID STORE"):
            action, flags = args[1].upper(), flag_list(args[2])
            for number, message in self.pick(args[0], uid):
                if action.startswith("+"):
                    message.flags.update(flags)
                elif action.startswith("-"):
                    message.flags.difference_update(flags)
                else:
                    message.flags = set(flags)
                if not action.endswith(".SILENT"):
                    self.send(f"* {number} FETCH (UID {message.uid} FLAGS ({' '.join(sorted(message.flags))}))\r\n")
            return self.ok(tag)
        if command in ("COPY", "UID COPY", "MOVE", "UID MOVE"):
            target = self.find(args[1])
            if not target:
                return self.send(f"{tag} NO [TRYCREATE] no such folder\r\n")
            picked = list(self.pick(args[0], uid))
            old, new = [], []
            for _, message in picked:
                copy = target.add(message.raw, message.flags - {"\\Deleted"}, message.when)
                old.append(str(message.uid))
                new.append(str(copy.uid))
            if command.endswith("MOVE"):
                self.send(f"* OK [COPYUID {target.uidvalidity} {','.join(old)} {','.join(new)}] moved\r\n")
                self.expunge({m.uid for _, m in picked})
                return self.ok(tag)
            return self.ok(tag, f"[COPYUID {target.uidvalidity} {','.join(old)} {','.join(new)}] copied")
        if command in ("EXPUNGE", "UID EXPUNGE"):
            allowed = {m.uid for _, m in self.pick(args[0], True)} if uid else None
            doomed = {m.uid for m in folder.messages if "\\Deleted" in m.flags and (allowed is None or m.uid in allowed)}
            self.expunge(doomed)
            return self.ok(tag)
        return self.send(f"{tag} BAD unknown command {command}\r\n")

    def find(self, name):
        name = name.decode() if isinstance(name, bytes) else name
        folders = self.folders()
        if name.upper() == "INBOX":
            return folders.get("INBOX")
        return folders.get(name)

    def pick(self, text, uid):
        messages = self.folder.messages
        if not messages:
            return []
        if uid:
            wanted = sequence(text, messages[-1].uid)
            return [(i + 1, m) for i, m in enumerate(messages) if m.uid in wanted]
        wanted = sequence(text, len(messages))
        return [(i + 1, m) for i, m in enumerate(messages) if i + 1 in wanted]

    def expunge(self, uids):
        # Highest sequence number first, so the numbers of the rest stay right.
        for number in range(len(self.folder.messages), 0, -1):
            if self.folder.messages[number - 1].uid in uids:
                del self.folder.messages[number - 1]
                self.send(f"* {number} EXPUNGE\r\n")

    def search(self, tag, args, uid):
        criteria = " ".join(a for a in args if isinstance(a, str)).upper()
        found = []
        for number, message in enumerate(self.folder.messages, 1):
            flags = message.flags
            keep = True
            for word, flag, wanted in (
                ("UNSEEN", "\\Seen", False),
                ("SEEN", "\\Seen", True),
                ("UNFLAGGED", "\\Flagged", False),
                ("FLAGGED", "\\Flagged", True),
                ("UNDELETED", "\\Deleted", False),
                ("DELETED", "\\Deleted", True),
            ):
                if re.search(rf"(^|\s){word}(\s|$)", criteria) and (flag in flags) != wanted:
                    keep = False
            if keep:
                found.append(message.uid if uid else number)
        self.send("* SEARCH" + "".join(f" {n}" for n in found) + "\r\n")
        self.ok(tag)

    def fetch(self, message, items, uid):
        items = items.strip()
        if items.startswith("("):
            items = items[1:-1]
        macros = {"ALL": "FLAGS INTERNALDATE RFC822.SIZE ENVELOPE", "FAST": "FLAGS INTERNALDATE RFC822.SIZE"}
        items = macros.get(items.upper(), items)
        wanted = re.findall(r"[A-Za-z0-9.]+(?:\[[^\]]*\](?:<[\d.]+>)?)?", items)
        if uid and not any(w.upper() == "UID" for w in wanted):
            wanted.insert(0, "UID")
        pieces = []
        for item in wanted:
            name = item.upper()
            if name == "UID":
                pieces.append(f"UID {message.uid}")
            elif name == "FLAGS":
                pieces.append(f"FLAGS ({' '.join(sorted(message.flags))})")
            elif name == "RFC822.SIZE":
                pieces.append(f"RFC822.SIZE {len(message.raw)}")
            elif name == "INTERNALDATE":
                pieces.append(f"INTERNALDATE {message.internaldate()}")
            elif name in ("RFC822", "RFC822.HEADER"):
                data = message.raw if name == "RFC822" else message.header()
                pieces.append((f"{name} ", data))
            elif name.startswith("BODY"):
                section = re.match(r"BODY(?:\.PEEK)?\[([^\]]*)\](?:<(\d+)\.(\d+)>)?", name)
                part, start, length = section.group(1), section.group(2), section.group(3)
                data = message.header() if part == "HEADER" else message.raw
                label = f"BODY[{part}]"
                if start is not None:
                    data = data[int(start) : int(start) + int(length)]
                    label += f"<{start}>"
                pieces.append((f"{label} ", data))
        first = True
        for piece in pieces:
            if not first:
                self.send(" ")
            first = False
            if isinstance(piece, tuple):
                label, data = piece
                self.send(f"{label}{{{len(data)}}}\r\n")
                self.send(data)
            else:
                self.send(piece)


async def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=1993)
    parser.add_argument("--cert", required=True)
    parser.add_argument("--key", required=True)
    options = parser.parse_args()

    accounts = load_accounts()
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(options.cert, options.key)

    async def client(reader, writer):
        try:
            await Session(accounts, reader, writer).run()
        except (ConnectionError, asyncio.IncompleteReadError, ssl.SSLError):
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(client, ["127.0.0.1", "::1"], options.port, ssl=context)
    for login, account in accounts.items():
        count = sum(len(f.messages) for f in account["folders"].values())
        print(f"{login}: {count} messages in {len(account['folders'])} folders")
    print(f"listening on 127.0.0.1 and [::1], port {options.port} (TLS)")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
