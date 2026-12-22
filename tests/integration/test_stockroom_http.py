
from decimal import Decimal
from pathlib import Path
import sys
import threading

import pytest
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash


# Make the Stockroom application importable.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
STOCKROOM_ROOT = PROJECT_ROOT / "target-stockroom"
sys.path.insert(0, str(STOCKROOM_ROOT))

from app import create_app
from app.config import TestingConfig, configs
from app.extensions import db
from app.models import Category, Product, Role, Supplier, User

from stateguard.client import StockroomClient
from stateguard.runner import run_transaction_sequence


@pytest.fixture
def stockroom(tmp_path):
    """Run Stockroom on a temporary database and a real local HTTP server."""

    database_path = tmp_path / "stockroom-integration.db"

    class IntegrationConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{database_path}"
        SQLALCHEMY_ENGINE_OPTIONS = {}
        WTF_CSRF_ENABLED = True

    config_name = "stateguard_integration"
    configs[config_name] = IntegrationConfig

    app = create_app(config_name)

    server = None
    thread = None

    try:
        with app.app_context():
            db.create_all()

            admin = User(
                username="admin",
                full_name="Admin User",
                role=Role.ADMIN,
                password_hash=generate_password_hash(
                    "Counter42x",
                    method="pbkdf2:sha256:1000",
                ),
            )

            category = Category(name="Storage")
            supplier = Supplier(
                name="Kaveri Systems",
                city="Bengaluru",
            )

            product = Product(
                sku="STO-PD-0102",
                name="SanDisk Cruzer Blade 64GB",
                category=category,
                supplier=supplier,
                cost_price=Decimal("380.00"),
                selling_price=Decimal("499.00"),
                reorder_level=5,
                quantity=10,
                location="R2-B01",
            )

            db.session.add_all([admin, product])
            db.session.commit()

            product_id = product.id

        server = make_server(
            "127.0.0.1",
            0,
            app,
            threaded=True,
        )

        thread = threading.Thread(
            target=server.serve_forever,
            daemon=True,
        )
        thread.start()

        base_url = f"http://127.0.0.1:{server.server_port}"
        client = StockroomClient(base_url)

        yield client, product_id, database_path

    finally:
        if server is not None:
            server.shutdown()

        if thread is not None:
            thread.join(timeout=5)

        with app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

        configs.pop(config_name, None)


def test_stock_out_calculation_defect_is_detected(stockroom):
    """StateGuard must detect Stockroom deducting one extra unit."""

    client, product_id, database_path = stockroom

    assert client.login("admin", "Counter42x"), (
        "Could not authenticate with the Stockroom HTTP server."
    )

    result = run_transaction_sequence(
        client=client,
        name="Detect incorrect stock-out calculation",
        product_id=product_id,
        initial_quantity=10,
        database_path=str(database_path),
        transactions=[
            {"kind": "out", "quantity": 2},
        ],
    )

    # StateGuard should report FAIL because Stockroom deducts 3 instead of 2.
    assert result.passed is False
    assert result.expected_quantity == 8
    assert result.actual_quantity == 7
    assert "change expected -2, got -3" in result.response_body
