"""Tests for labdesk. Run with:  python -m pytest -q"""
from datetime import date, timedelta

import pytest

from labdesk import LabDesk, RuleError, main

TODAY = date(2026, 12, 1)


@pytest.fixture
def desk():
    d = LabDesk(":memory:", TODAY)       # fresh in-memory database per test
    d.init()
    d.add_member("Ada", "ada@uni.edu", limit=2)
    d.add_member("Bo", "bo@uni.edu")
    d.add_item("RPI", "Raspberry Pi", 2)
    d.add_item("OSC", "Scope", 1)
    yield d
    d.db.close()


def test_member_crud(desk):
    new_id = desk.add_member("Cem", "CEM@uni.edu")
    assert desk.get_member(new_id)["email"] == "cem@uni.edu"
    desk.update_member(new_id, limit=5)
    assert desk.get_member(new_id)["loan_limit"] == 5
    desk.delete_member(new_id)
    with pytest.raises(RuleError):
        desk.get_member(new_id)


def test_item_crud(desk):
    desk.add_item("dmm", "Multimeter", 3)
    desk.update_item("DMM", name="Digital multimeter", qty=4)
    item = desk.get_item("dmm")
    assert (item["name"], item["total"], item["available"]) == ("Digital multimeter", 4, 4)
    desk.delete_item("DMM")
    with pytest.raises(RuleError):
        desk.get_item("DMM")


def test_duplicate_email_rejected(desk):
    with pytest.raises(RuleError, match="UNIQUE"):
        desk.add_member("Copy", "ADA@uni.edu")


def test_borrow_and_return_update_stock(desk):
    msg = desk.borrow(1, "RPI")
    assert "1/2 left" in msg and "ALERT" in msg
    assert desk.get_item("RPI")["available"] == 1
    desk.return_loan(1)
    assert desk.get_item("RPI")["available"] == 2


def test_no_units_available(desk):
    desk.borrow(1, "OSC")
    with pytest.raises(RuleError, match="No OSC units"):
        desk.borrow(2, "OSC")


def test_loan_limit(desk):
    desk.borrow(1, "RPI")
    desk.borrow(1, "OSC")
    with pytest.raises(RuleError, match="2/2"):
        desk.borrow(1, "RPI")


def test_overdue_blocks_borrowing(desk):
    desk.borrow(2, "RPI", days=3)
    desk.today = TODAY + timedelta(days=4)
    with pytest.raises(RuleError, match="overdue"):
        desk.borrow(2, "OSC")
    assert any("OVERDUE" in a for a in desk.alerts())


def test_late_return_alert(desk):
    desk.borrow(1, "RPI", days=1)
    desk.today = TODAY + timedelta(days=4)
    assert "3 day(s) late" in desk.return_loan(1)


def test_double_return_refused(desk):
    desk.borrow(1, "RPI")
    desk.return_loan(1)
    with pytest.raises(RuleError):
        desk.return_loan(1)
    assert desk.get_item("RPI")["available"] == 2


def test_cannot_shrink_below_on_loan(desk):
    desk.borrow(1, "RPI")
    with pytest.raises(RuleError, match="on loan"):
        desk.update_item("RPI", qty=0)


def test_delete_blocked_by_history(desk):
    desk.borrow(1, "RPI")
    with pytest.raises(RuleError):
        desk.delete_member(1)
    with pytest.raises(RuleError):
        desk.delete_item("RPI")


def test_data_persists_between_runs(tmp_path, capsys):
    db = str(tmp_path / "lab.db")
    assert main(["--db", db, "init"]) == 0
    assert main(["--db", db, "member", "add", "Ada", "ada@uni.edu"]) == 0
    assert main(["--db", db, "item", "add", "OSC", "Scope", "1"]) == 0
    assert main(["--db", db, "borrow", "1", "OSC"]) == 0
    capsys.readouterr()
    # A new run opens the same file and sees the saved loan.
    assert main(["--db", db, "loans", "--open"]) == 0
    assert "OSC" in capsys.readouterr().out
    assert main(["--db", db, "borrow", "1", "OSC"]) == 1   # refused: none left
