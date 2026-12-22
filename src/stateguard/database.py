"""Read-only database verification for Stockroom transactions."""

import sqlite3
from pathlib import Path


def verify_transactions(
    database_path: str | Path,
    product_id: int,
    initial_quantity: int,
    transactions: list[dict],
) -> list[str]:
    """Compare Stockroom ledger entries with independently replayed operations.

    Each transaction must contain:
    - movement_id: ID returned by Stockroom's API
    - kind: original movement type submitted by StateGuard
    - quantity: original quantity submitted by StateGuard
    """

    errors = []
    expected_quantity = initial_quantity

    expected_movements = []

    for transaction in transactions:
        kind = transaction["kind"]
        quantity = transaction["quantity"]

        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise ValueError("Transaction quantity must be an integer.")

        if kind in ("in", "return"):
            if quantity <= 0:
                raise ValueError("Stock-in and return quantities must be positive.")
            change = quantity

        elif kind == "out":
            if quantity <= 0:
                raise ValueError("Stock-out quantity must be positive.")
            change = -quantity

        elif kind == "adjust":
            change = quantity
            if change == 0:
                raise ValueError("An adjustment cannot be zero.")

        else:
            raise ValueError(f"Unknown movement type: {kind}")

        before = expected_quantity
        expected_quantity += change

        if expected_quantity < 0:
            raise ValueError("Transaction would produce negative stock.")

        expected_movements.append({
            "movement_id": transaction["movement_id"],
            "kind": kind,
            "change": change,
            "qty_before": before,
            "qty_after": expected_quantity,
        })

    database_uri = f"file:{Path(database_path).resolve()}?mode=ro"

    with sqlite3.connect(database_uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row

        for expected in expected_movements:
            row = connection.execute(
                """
                SELECT id, product_id, kind, change, qty_before, qty_after
                FROM stock_movements
                WHERE id = ?
                """,
                (expected["movement_id"],),
            ).fetchone()

            if row is None:
                errors.append(
                    f"Movement {expected['movement_id']} was not found."
                )
                continue

            if row["product_id"] != product_id:
                errors.append(
                    f"Movement {row['id']}: unexpected product ID."
                )

            for field in ("kind", "change", "qty_before", "qty_after"):
                if row[field] != expected[field]:
                    errors.append(
                        f"Movement {row['id']}: "
                        f"{field} expected {expected[field]!r}, "
                        f"got {row[field]!r}."
                    )

        product = connection.execute(
            "SELECT quantity FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()

        if product is None:
            errors.append(f"Product {product_id} was not found.")
        elif product["quantity"] != expected_quantity:
            errors.append(
                f"Final quantity expected {expected_quantity}, "
                f"got {product['quantity']}."
            )

    return errors
"""Read-only database verification for Stockroom transactions."""

import sqlite3
from pathlib import Path

from .oracle import replay_stock


def verify_transactions(
    database_path: str | Path,
    product_id: int,
    initial_quantity: int,
    transactions: list[dict],
) -> list[str]:
    """Compare Stockroom ledger entries with independently replayed operations."""

    errors = []
    expected_quantity = initial_quantity
    expected_movements = []
    seen_movement_ids = set()

    for transaction in transactions:
        movement_id = transaction["movement_id"]

        if movement_id in seen_movement_ids:
            raise ValueError(f"Duplicate movement ID: {movement_id}")

        seen_movement_ids.add(movement_id)

        before = expected_quantity

        expected_quantity = replay_stock(
            before,
            [transaction],
        )

        kind = transaction["kind"]
        quantity = transaction["quantity"]

        if kind in ("in", "return"):
            change = quantity
        elif kind == "out":
            change = -quantity
        else:
            change = quantity

        expected_movements.append({
            "movement_id": movement_id,
            "kind": kind,
            "change": change,
            "qty_before": before,
            "qty_after": expected_quantity,
        })

    database_uri = f"file:{Path(database_path).resolve()}?mode=ro"

    with sqlite3.connect(database_uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row

        for expected in expected_movements:
            row = connection.execute(
                """
                SELECT id, product_id, kind, change, qty_before, qty_after
                FROM stock_movements
                WHERE id = ?
                """,
                (expected["movement_id"],),
            ).fetchone()

            if row is None:
                errors.append(
                    f"Movement {expected['movement_id']} was not found."
                )
                continue

            if row["product_id"] != product_id:
                errors.append(
                    f"Movement {row['id']}: unexpected product ID."
                )

            for field in ("kind", "change", "qty_before", "qty_after"):
                if row[field] != expected[field]:
                    errors.append(
                        f"Movement {row['id']}: "
                        f"{field} expected {expected[field]!r}, "
                        f"got {row[field]!r}."
                    )

        product = connection.execute(
            "SELECT quantity FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()

        if product is None:
            errors.append(f"Product {product_id} was not found.")
        elif product["quantity"] != expected_quantity:
            errors.append(
                f"Final quantity expected {expected_quantity}, "
                f"got {product['quantity']}."
            )

    return errors
