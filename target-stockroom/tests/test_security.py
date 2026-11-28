from decimal import Decimal

import pytest

from app import create_app
from app.filters import format_inr
from app.utils import _safe_cell, is_safe_redirect


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "₹0.00"),
        (999, "₹999.00"),
        (1000, "₹1,000.00"),
        (123456.5, "₹1,23,456.50"),
        (Decimal("12345678.9"), "₹1,23,45,678.90"),
        (-1500, "-₹1,500.00"),
        (None, "-"),
    ],
)
def test_inr_uses_indian_digit_grouping(value, expected):
    assert format_inr(value) == expected


def test_inr_without_paise():
    assert format_inr(1040210.4, decimals=0) == "₹10,40,210"


@pytest.mark.parametrize(
    "target, safe",
    [
        ("/products/", True),
        ("/stock/movements?type=out", True),
        ("", False),
        (None, False),
        ("https://example.com", False),
        ("//example.com", False),
        ("/\\example.com", False),
        ("\\\\example.com", False),
        ("javascript:alert(1)", False),
    ],
)
def test_safe_redirect(target, safe):
    assert is_safe_redirect(target) is safe


@pytest.mark.parametrize("value", ['=HYPERLINK("http://x")', "+91 98480", "-2+3", "@SUM(A1)"])
def test_csv_cells_cannot_start_a_formula(value):
    assert _safe_cell(value) == "'" + value


def test_csv_leaves_numbers_and_plain_text_alone():
    assert _safe_cell(-3) == -3
    assert _safe_cell("Walk-in customer") == "Walk-in customer"


def test_security_headers(client):
    response = client.get("/login")
    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "'unsafe-inline'" not in csp
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_session_cookie_flags(client):
    cookie = client.get("/login").headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_user_input_is_escaped(as_manager):
    as_manager.post("/catalog/categories/new", data={"name": "<script>alert(1)</script>"})
    page = as_manager.get("/catalog/categories").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_production_refuses_to_start_without_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
