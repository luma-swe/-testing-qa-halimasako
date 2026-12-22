import sqlite3

from stateguard.database import verify_transactions


def create_test_database(path, movements, product_quantity):
    with sqlite3.connect(path) as connection:
        connection.execute("""
            CREATE TABLE products (
                id INTEGER PRIMARY KEY,
                quantity INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE stock_movements (
                id INTEGER PRIMARY KEY,
                product_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                change INTEGER NOT NULL,
                qty_before INTEGER NOT NULL,
                qty_after INTEGER NOT NULL
            )
        """)

        connection.execute(
            "INSERT INTO products (id, quantity) VALUES (1, ?)",
            (product_quantity,),
        )

        connection.executemany("""
            INSERT INTO stock_movements
            (id, product_id, kind, change, qty_before, qty_after)
            VALUES (?, ?, ?, ?, ?, ?)
        """, movements)


def test_valid_transaction_history_passes(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [(101, 1, "in", 5, 10, 15)],
        15,
    )

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "in", "quantity": 5}],
    )

    assert errors == []


def test_incorrect_signed_change_is_detected(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [(101, 1, "out", -3, 10, 7)],
        7,
    )

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "out", "quantity": 2}],
    )

    assert any("change expected -2" in error for error in errors)


def test_incorrect_qty_before_is_detected(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [(101, 1, "in", 5, 9, 15)],
        15,
    )

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "in", "quantity": 5}],
    )

    assert any("qty_before expected 10" in error for error in errors)


def test_incorrect_qty_after_is_detected(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [(101, 1, "in", 5, 10, 14)],
        15,
    )

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "in", "quantity": 5}],
    )

    assert any("qty_after expected 15" in error for error in errors)


def test_incorrect_final_product_quantity_is_detected(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [(101, 1, "in", 5, 10, 15)],
        14,
    )

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "in", "quantity": 5}],
    )

    assert any("Final quantity expected 15" in error for error in errors)


def test_missing_movement_is_detected(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(database, [], 15)

    errors = verify_transactions(
        database,
        1,
        10,
        [{"movement_id": 101, "kind": "in", "quantity": 5}],
    )

    assert any("Movement 101 was not found" in error for error in errors)

def test_multiple_transactions_are_verified_in_sequence(tmp_path):
    database = tmp_path / "test.db"

    create_test_database(
        database,
        [
            (101, 1, "in", 5, 10, 15),
            (102, 1, "out", -3, 15, 12),
            (103, 1, "return", 2, 12, 14),
            (104, 1, "adjust", -1, 14, 13),
        ],
        13,
    )

    transactions = [
        {"movement_id": 101, "kind": "in", "quantity": 5},
        {"movement_id": 102, "kind": "out", "quantity": 3},
        {"movement_id": 103, "kind": "return", "quantity": 2},
        {"movement_id": 104, "kind": "adjust", "quantity": -1},
    ]

    errors = verify_transactions(database, 1, 10, transactions)

    assert errors == []   

def test_historical_snapshot_remains_unchanged_after_later_movement(tmp_path):
    database = tmp_path / "snapshot.db"

    create_test_database(
        database,
        [(101, 1, "in", 5, 10, 15)],
        15,
    )

    with sqlite3.connect(database) as connection:
        original = connection.execute(
            """
            SELECT kind, change, qty_before, qty_after
            FROM stock_movements WHERE id = 101
            """
        ).fetchone()

        connection.execute(
            """
            INSERT INTO stock_movements
            (id, product_id, kind, change, qty_before, qty_after)
            VALUES (102, 1, 'out', -3, 15, 12)
            """
        )
        connection.execute(
            "UPDATE products SET quantity = 12 WHERE id = 1"
        )

        after = connection.execute(
            """
            SELECT kind, change, qty_before, qty_after
            FROM stock_movements WHERE id = 101
            """
        ).fetchone()

    assert after == original
    assert original == ("in", 5, 10, 15) 