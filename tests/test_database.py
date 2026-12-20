import re
from pathlib import Path


def load_sql():
    return re.sub(r"\s+", " ", Path("db/init.sql").read_text(encoding="utf-8")).lower()


def test_both_tables_are_created():
    sql = load_sql()
    assert "create table if not exists readings" in sql
    assert "create table if not exists events" in sql


def test_duplicate_messages_are_rejected():
    assert "unique key uq_message (topic, run_id, sequence_number)" in load_sql()


def test_script_contains_no_users_or_passwords():
    sql = load_sql()
    assert "create user" not in sql
    assert "identified by" not in sql
