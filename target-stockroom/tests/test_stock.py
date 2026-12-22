from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.inventory import (
    StockError,
    crossed_reorder_level,
    low_stock_count,
    low_stock_query,
    record_movement,
    suggested_reorder_qty,
)
from app.models import AdjustReason, Category, MovementType, Product, StockMovement
from app.seed import clear_all, seed_demo_data
from tests.conftest import get_product, get_user


def movement_count():
    return db.session.scalar(select(func.count(StockMovement.id)))


@pytest.fixture
def staff(ctx):
    return get_user("staff")


@pytest.fixture
def product(ctx):
    return get_product()


def test_stock_in_adds_quantity_and_records_before_after(product, staff):
    movement = record_movement(
        product, MovementType.IN, 15, staff, reference="KSPL/26-27/4410", supplier=product.supplier
    )
    assert product.quantity == 25
    assert (movement.qty_before, movement.qty_after, movement.change) == (10, 25, 15)
    assert movement.reference == "KSPL/26-27/4410"
    assert movement.user.username == "staff"
    assert movement.created_at is not None


def test_stock_out_subtracts_quantity(product, staff):
    movement = record_movement(product, MovementType.OUT, 4, staff, note="Walk-in customer")
    assert product.quantity == 6
    assert (movement.qty_before, movement.qty_after, movement.change) == (10, 6, -4)


def test_return_adds_stock_back(product, staff):
    movement = record_movement(product, MovementType.RETURN, 1, staff)
    assert product.quantity == 11
    assert movement.change == 1


def test_adjustment_takes_a_signed_change_and_a_reason(product, staff):
    movement = record_movement(product, MovementType.ADJUST, -2, staff, reason=AdjustReason.DAMAGED)
    assert product.quantity == 8
    assert movement.reason_label == "Damaged"

    record_movement(product, MovementType.ADJUST, 3, staff, reason=AdjustReason.COUNT)
    assert product.quantity == 11


def test_adjustment_without_reason_is_rejected(product, staff):
    with pytest.raises(StockError, match="reason"):
        record_movement(product, MovementType.ADJUST, -1, staff)


def test_damaged_stock_cannot_increase_quantity(product, staff):
    with pytest.raises(StockError, match="only reduce"):
        record_movement(product, MovementType.ADJUST, 2, staff, reason=AdjustReason.DAMAGED)


def test_stock_can_never_go_negative(product, staff):
    with pytest.raises(StockError, match="Only 10 pcs"):
        record_movement(product, MovementType.OUT, 11, staff)
    assert get_product().quantity == 10
    assert movement_count() == 0


def test_selling_exactly_what_is_left_reaches_zero(product, staff):
    record_movement(product, MovementType.OUT, 10, staff)
    assert product.quantity == 0
    assert product.stock_status == "out"


@pytest.mark.parametrize("quantity", [0, -3, 2.5, "4", True])
def test_bad_quantities_are_rejected(product, staff, quantity):
    with pytest.raises(StockError):
        record_movement(product, MovementType.OUT, quantity, staff)
    assert movement_count() == 0


def test_archived_products_cannot_move(product, staff):
    product.is_active = False
    db.session.commit()
    with pytest.raises(StockError, match="archived"):
        record_movement(product, MovementType.IN, 5, staff)


def test_failed_ledger_write_rolls_back_the_quantity(product):
    # No user means the movement row violates NOT NULL on flush. The
    # quantity update that already ran must be undone with it.
    with pytest.raises(IntegrityError):
        record_movement(product, MovementType.OUT, 3, None)
    db.session.expire_all()
    assert get_product().quantity == 10
    assert movement_count() == 0


def test_low_stock_detection_and_ordering(product, staff):
    category = db.session.scalar(select(Category))
    db.session.add_all(
        [
            Product(
                sku="CBL-HD-0301",
                name="HDMI cable",
                category=category,
                cost_price=Decimal(310),
                selling_price=Decimal(449),
                reorder_level=25,
                quantity=0,
            ),
            Product(
                sku="NET-CB-0230",
                name="Patch cable",
                category=category,
                cost_price=Decimal(140),
                selling_price=Decimal(199),
                reorder_level=30,
                quantity=29,
            ),
            Product(
                sku="ACC-MS-0042",
                name="Wired mouse",
                category=category,
                cost_price=Decimal(210),
                selling_price=Decimal(295),
                reorder_level=20,
                quantity=50,
            ),
        ]
    )
    db.session.commit()

    assert low_stock_count() == 2
    record_movement(product, MovementType.OUT, 5, staff)  # 10 -> 5, exactly at the reorder level
    assert low_stock_count() == 3

    # Out of stock first, then by how full the shelf is relative to its
    # reorder level (29/30 is more urgent than 5/5).
    skus = [p.sku for p in db.session.scalars(low_stock_query())]
    assert skus == ["CBL-HD-0301", "NET-CB-0230", "STO-PD-0102"]


def test_crossing_the_reorder_level_is_flagged(product, staff):
    first = record_movement(product, MovementType.OUT, 4, staff)  # 10 -> 6
    second = record_movement(product, MovementType.OUT, 1, staff)  # 6 -> 5
    restock = record_movement(product, MovementType.IN, 1, staff)
    assert not crossed_reorder_level(first)
    assert crossed_reorder_level(second)
    assert not crossed_reorder_level(restock)


def test_suggested_reorder_quantity(product):
    product.quantity = 2
    assert suggested_reorder_qty(product, recent_demand=0) == 8  # up to 2x reorder level
    assert suggested_reorder_qty(product, recent_demand=30) == 28  # covers 30 days of sales


def test_demo_history_forms_an_unbroken_ledger(ctx):
    clear_all()
    counts = seed_demo_data()
    assert counts["movements"] > 300

    last = {}
    movements = db.session.scalars(
        select(StockMovement).order_by(StockMovement.created_at, StockMovement.id)
    )
    for m in movements:
        assert m.qty_before == last.get(m.product_id, 0)
        assert m.qty_after == m.qty_before + m.change >= 0
        last[m.product_id] = m.qty_after

    for product in db.session.scalars(select(Product)):
        assert product.quantity == last[product.id]
    assert low_stock_count() >= 5
