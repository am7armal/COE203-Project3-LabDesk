# labdesk: Lab Equipment Lending App

A command-line app for a lab's equipment desk. It keeps track of **members**,
**items** and **loans** in a SQLite database. It supports full CRUD, checks
business rules before lending, and prints alerts for overdue loans and low stock.

Everything is in one file, `labdesk.py`, which uses only the Python standard
library. You need Python 3.10+, plus `pytest` if you want to run the tests.

## Files

| File | What it is |
|---|---|
| `labdesk.py` | The app: database schema, the `LabDesk` class and the command line |
| `test_labdesk.py` | 12 pytest tests |
| `README.md` | This guide |

## Quick start

```bash
python labdesk.py init                                   # create labdesk.db
python labdesk.py member add "Deniz Kaya" deniz@uni.edu
python labdesk.py item add OSC-01 "Oscilloscope" 1
python labdesk.py borrow 1 OSC-01
python labdesk.py alerts
python -m pytest -q                                      # run the tests
```

The data is saved in `labdesk.db`, so it's still there the next time you run
the app. Use `--db other.db` to work with a different file, and
`--today YYYY-MM-DD` to pretend it's another date (useful for showing overdue loans).

## Data model

```
members                 loans                     items
--------                ---------                 --------
id  (PK)  <-----+       id  (PK)          +---->  id  (PK)
name            +-----  member_id (FK)    |       tag  (UNIQUE)
email (UNIQUE)          item_id   (FK)  --+       name
loan_limit              borrowed_on               total
                        due_on                    available
                        returned_on (NULL = still out)
```

* A member can have many loans, and an item can appear in many loans.
  The `loans` table links them, so no information is stored twice.
* The database itself enforces the basic rules: `UNIQUE` emails and tags,
  `CHECK (available BETWEEN 0 AND total)`, and foreign keys so every loan
  points to a real member and a real item.
* **Why SQLite?** There's one desk on one computer. No server is needed, and
  the whole database is a single file that's easy to copy and back up.

## Commands

| Action | Members | Items | Loans |
|---|---|---|---|
| Create | `member add NAME EMAIL [--limit N]` | `item add TAG NAME QTY` | `borrow MEMBER_ID TAG [--days N]` |
| Read | `member list` | `item list` | `loans [--open]` |
| Update | `member update ID [--name] [--email] [--limit]` | `item update TAG [--name] [--qty]` | `return LOAN_ID` |
| Delete | `member delete ID` | `item delete TAG` | — (kept as history) |

Other commands: `init` and `alerts`.

## Business rules

1. A member with an **overdue** item can't borrow anything else.
2. A member can't hold more items than their **loan limit** (default 3).
3. An item can't be lent when **no units are available**.
4. After a loan, if 1 or fewer units are left, you get a **LOW STOCK alert**.
5. Returning after the due date gives a **LATE RETURN alert**.
6. An item's total can't be set lower than the number currently on loan.
7. A member or item with loan records **can't be deleted**, so the history is kept.
8. Borrowing and returning each change two tables (the stock count and the
   loan row) in a single **transaction**: both changes are saved, or neither is.

When a rule refuses an action, the app prints `REFUSED: ...` and exits with code 1.

## Example session

```text
$ python labdesk.py borrow 1 OSC-01
Deniz borrowed OSC-01, due 2026-12-06. 0/1 left.
ALERT: OSC-01 is low on stock (0 left).

$ python labdesk.py borrow 2 OSC-01
REFUSED: No OSC-01 units available.

$ python labdesk.py --today 2026-12-09 alerts
ALERT: OVERDUE: loan #1 - Deniz has OSC-01 (due 2026-12-06)
ALERT: LOW STOCK: OSC-01 has 0/1 left

$ python labdesk.py --today 2026-12-09 return 1
Loan #1 returned.
ALERT: returned 3 day(s) late.
```
