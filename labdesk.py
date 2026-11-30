"""labdesk: a simple lab equipment lending app with SQLite storage.

Usage examples:
    python labdesk.py init
    python labdesk.py member add "Deniz Kaya" deniz@uni.edu
    python labdesk.py item add RPI-4 "Raspberry Pi 4" 2
    python labdesk.py borrow 1 RPI-4
    python labdesk.py alerts
"""
import argparse
import sqlite3
import sys
from datetime import date, timedelta

DB_FILE = "labdesk.db"
LOAN_DAYS = 7
LOW_STOCK = 1   # alert when this many units or fewer are left

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE,
    loan_limit INTEGER NOT NULL DEFAULT 3 CHECK (loan_limit > 0)
);
CREATE TABLE IF NOT EXISTS items (
    id        INTEGER PRIMARY KEY,
    tag       TEXT NOT NULL UNIQUE,
    name      TEXT NOT NULL,
    total     INTEGER NOT NULL CHECK (total >= 0),
    available INTEGER NOT NULL CHECK (available BETWEEN 0 AND total)
);
CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY,
    member_id   INTEGER NOT NULL REFERENCES members(id),
    item_id     INTEGER NOT NULL REFERENCES items(id),
    borrowed_on TEXT NOT NULL,
    due_on      TEXT NOT NULL,
    returned_on TEXT
);
"""


class RuleError(Exception):
    """Raised when a business rule refuses an action."""


class LabDesk:
    def __init__(self, path=DB_FILE, today=None):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row          # rows act like dicts
        self.db.execute("PRAGMA foreign_keys = ON")
        self.today = today or date.today()

    def init(self):
        self.db.executescript(SCHEMA)

    def run(self, sql, params=()):
        """Run one change inside a transaction; turn DB errors into RuleError."""
        try:
            with self.db:                          # commit, or rollback on error
                return self.db.execute(sql, params)
        except sqlite3.IntegrityError as e:
            raise RuleError(f"Not allowed by the database: {e}") from None

    def one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        return self.db.execute(sql, params).fetchall()

    # ---------- members (CRUD) ----------
    def add_member(self, name, email, limit=3):
        return self.run("INSERT INTO members(name, email, loan_limit) VALUES (?, ?, ?)",
                        (name, email.lower(), limit)).lastrowid

    def members(self):
        return self.all("SELECT * FROM members ORDER BY id")

    def update_member(self, member_id, name=None, email=None, limit=None):
        m = self.get_member(member_id)
        self.run("UPDATE members SET name = ?, email = ?, loan_limit = ? WHERE id = ?",
                 (name or m["name"], (email or m["email"]).lower(),
                  limit or m["loan_limit"], member_id))

    def delete_member(self, member_id):
        self.get_member(member_id)
        if self.one("SELECT 1 FROM loans WHERE member_id = ?", (member_id,)):
            raise RuleError("This member has loan records and cannot be deleted.")
        self.run("DELETE FROM members WHERE id = ?", (member_id,))

    def get_member(self, member_id):
        m = self.one("SELECT * FROM members WHERE id = ?", (member_id,))
        if m is None:
            raise RuleError(f"No member with id {member_id}.")
        return m

    # ---------- items (CRUD) ----------
    def add_item(self, tag, name, qty):
        return self.run("INSERT INTO items(tag, name, total, available) VALUES (?, ?, ?, ?)",
                        (tag.upper(), name, qty, qty)).lastrowid

    def items(self):
        return self.all("SELECT * FROM items ORDER BY tag")

    def update_item(self, tag, name=None, qty=None):
        it = self.get_item(tag)
        total = it["total"] if qty is None else qty
        available = it["available"] + (total - it["total"])  # keep loaned units counted
        if available < 0:
            raise RuleError(f"{it['total'] - it['available']} unit(s) are on loan; total too low.")
        self.run("UPDATE items SET name = ?, total = ?, available = ? WHERE id = ?",
                 (name or it["name"], total, available, it["id"]))

    def delete_item(self, tag):
        it = self.get_item(tag)
        if self.one("SELECT 1 FROM loans WHERE item_id = ?", (it["id"],)):
            raise RuleError("This item has loan records and cannot be deleted.")
        self.run("DELETE FROM items WHERE id = ?", (it["id"],))

    def get_item(self, tag):
        it = self.one("SELECT * FROM items WHERE tag = ?", (tag.upper(),))
        if it is None:
            raise RuleError(f"No item tagged {tag.upper()}.")
        return it

    # ---------- loans (business rules) ----------
    def borrow(self, member_id, tag, days=LOAN_DAYS):
        m, it = self.get_member(member_id), self.get_item(tag)
        today = self.today.isoformat()
        open_loans = self.all("SELECT due_on FROM loans WHERE member_id = ? AND returned_on IS NULL",
                              (member_id,))
        if any(row["due_on"] < today for row in open_loans):
            raise RuleError(f"{m['name']} has an overdue item. Return it first.")
        if len(open_loans) >= m["loan_limit"]:
            raise RuleError(f"{m['name']} already has {len(open_loans)}/{m['loan_limit']} items.")
        with self.db:                              # both changes, or neither
            taken = self.db.execute(
                "UPDATE items SET available = available - 1 WHERE id = ? AND available > 0",
                (it["id"],)).rowcount
            if not taken:
                raise RuleError(f"No {it['tag']} units available.")
            due = (self.today + timedelta(days=days)).isoformat()
            self.db.execute("INSERT INTO loans(member_id, item_id, borrowed_on, due_on)"
                            " VALUES (?, ?, ?, ?)", (member_id, it["id"], today, due))
        left = it["available"] - 1
        msg = f"{m['name']} borrowed {it['tag']}, due {due}. {left}/{it['total']} left."
        if left <= LOW_STOCK:
            msg += f"\nALERT: {it['tag']} is low on stock ({left} left)."
        return msg

    def return_loan(self, loan_id):
        loan = self.one("SELECT * FROM loans WHERE id = ?", (loan_id,))
        if loan is None or loan["returned_on"]:
            raise RuleError(f"Loan #{loan_id} does not exist or is already returned.")
        with self.db:
            self.db.execute("UPDATE loans SET returned_on = ? WHERE id = ?",
                            (self.today.isoformat(), loan_id))
            self.db.execute("UPDATE items SET available = available + 1 WHERE id = ?",
                            (loan["item_id"],))
        late = (self.today - date.fromisoformat(loan["due_on"])).days
        msg = f"Loan #{loan_id} returned."
        if late > 0:
            msg += f"\nALERT: returned {late} day(s) late."
        return msg

    def loans(self, open_only=False):
        sql = """SELECT l.id, m.name, i.tag, l.borrowed_on, l.due_on, l.returned_on
                 FROM loans l JOIN members m ON m.id = l.member_id
                              JOIN items i ON i.id = l.item_id"""
        if open_only:
            sql += " WHERE l.returned_on IS NULL"
        return self.all(sql + " ORDER BY l.id")

    def alerts(self):
        today = self.today.isoformat()
        out = [f"OVERDUE: loan #{r['id']} - {r['name']} has {r['tag']} (due {r['due_on']})"
               for r in self.loans(open_only=True) if r["due_on"] < today]
        out += [f"LOW STOCK: {r['tag']} has {r['available']}/{r['total']} left"
                for r in self.items() if r["total"] > 0 and r["available"] <= LOW_STOCK]
        return out


# ---------- command line ----------
def print_rows(rows):
    if not rows:
        print("(none)")
    for r in rows:
        print("  ".join(str(v) if v is not None else "-" for v in r))


def main(argv=None):
    p = argparse.ArgumentParser(description="Lab equipment lending desk")
    p.add_argument("--db", default=DB_FILE)
    p.add_argument("--today", type=date.fromisoformat, help="pretend date YYYY-MM-DD")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    m = sub.add_parser("member").add_subparsers(dest="action", required=True)
    a = m.add_parser("add"); a.add_argument("name"); a.add_argument("email")
    a.add_argument("--limit", type=int, default=3)
    m.add_parser("list")
    a = m.add_parser("update"); a.add_argument("id", type=int)
    a.add_argument("--name"); a.add_argument("--email"); a.add_argument("--limit", type=int)
    a = m.add_parser("delete"); a.add_argument("id", type=int)
    i = sub.add_parser("item").add_subparsers(dest="action", required=True)
    a = i.add_parser("add"); a.add_argument("tag"); a.add_argument("name")
    a.add_argument("qty", type=int)
    i.add_parser("list")
    a = i.add_parser("update"); a.add_argument("tag"); a.add_argument("--name")
    a.add_argument("--qty", type=int)
    a = i.add_parser("delete"); a.add_argument("tag")
    a = sub.add_parser("borrow"); a.add_argument("member_id", type=int); a.add_argument("tag")
    a.add_argument("--days", type=int, default=LOAN_DAYS)
    a = sub.add_parser("return"); a.add_argument("loan_id", type=int)
    a = sub.add_parser("loans"); a.add_argument("--open", action="store_true")
    sub.add_parser("alerts")
    args = p.parse_args(argv)

    desk = LabDesk(args.db, args.today)
    try:
        if args.cmd == "init":
            desk.init(); print(f"Database ready: {args.db}")
        elif args.cmd == "member":
            if args.action == "add":
                print(f"Added member #{desk.add_member(args.name, args.email, args.limit)}")
            elif args.action == "list":
                print_rows(desk.members())
            elif args.action == "update":
                desk.update_member(args.id, args.name, args.email, args.limit); print("Updated.")
            else:
                desk.delete_member(args.id); print("Deleted.")
        elif args.cmd == "item":
            if args.action == "add":
                desk.add_item(args.tag, args.name, args.qty); print(f"Added {args.tag.upper()}")
            elif args.action == "list":
                print_rows(desk.items())
            elif args.action == "update":
                desk.update_item(args.tag, args.name, args.qty); print("Updated.")
            else:
                desk.delete_item(args.tag); print("Deleted.")
        elif args.cmd == "borrow":
            print(desk.borrow(args.member_id, args.tag, args.days))
        elif args.cmd == "return":
            print(desk.return_loan(args.loan_id))
        elif args.cmd == "loans":
            print_rows(desk.loans(args.open))
        elif args.cmd == "alerts":
            print("\n".join(f"ALERT: {a}" for a in desk.alerts()) or "No alerts.")
        return 0
    except RuleError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    finally:
        desk.db.close()


if __name__ == "__main__":
    sys.exit(main())
