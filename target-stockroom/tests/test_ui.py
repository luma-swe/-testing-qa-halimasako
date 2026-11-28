"""The warehouse-floor UI: barcode filter, store label and the template hooks the JS relies on."""

from app.filters import code128


def test_code128_matches_the_libre_barcode_glyph_strings():
    # Start B, data, checksum, stop. The bins encode their own IDs; the shelf tag encodes the SKU.
    assert code128("A-01") == "ÌA-01iÎ"
    assert code128("A-05") == "ÌA-05yÎ"
    assert code128("STO-PD-0102") == "ÌSTO-PD-0102}Î"


def test_code128_returns_empty_for_unencodable_text():
    assert code128("") == ""
    assert code128(None) == ""
    assert code128("₹100") == ""


def test_dashboard_bins_movers_list_and_hooks(as_manager):
    html = as_manager.get("/").get_data(as_text=True)
    # bin labels in DOM order, each with a Code-128 strip of its bin ID
    order = [html.index(f'data-kpi="{k}"') for k in
             ("stock_value", "total_skus", "low_stock", "out_of_stock", "movements_today")]
    assert order == sorted(order)
    assert '<span class="barcode">ÌA-01iÎ</span>' in html
    # "Fastest moving" is a ranked list now, not a canvas
    assert 'id="movers-list"' in html and "movers-chart" not in html
    for hook in ("live-status", "live-text", "flow-chart", "category-chart", "recent-list",
                 "reorder-list", "alert-total", "dashboard-data"):
        assert f'id="{hook}"' in html
    assert "Valuation report" in html
    assert "On shift: Manager User." in html


def test_staff_value_bin_has_a_note_not_a_report_link(as_staff):
    html = as_staff.get("/").get_data(as_text=True)
    assert "Across all active products" in html
    assert "/reports/" not in html


def test_shell_shows_store_label_and_scanner_search(app, as_staff):
    html = as_staff.get("/products/").get_data(as_text=True)
    assert app.config["STORE_LABEL"] in html
    assert "bi-upc-scan" in html
    assert 'aria-label="Search products"' in html
    assert "products-table" in html and 'role="table"' in html


def test_product_detail_shelf_tag_carries_status_and_sku_barcode(as_staff):
    html = as_staff.get("/products/1").get_data(as_text=True)
    assert 'class="card h-100 shelf-tag" data-status="in"' in html
    assert "ÌSTO-PD-0102}Î" in html
    for hook in ("onhand-qty", "stock-value", "product-status", "level-chart", "level-data", "quick-move-form"):
        assert f'id="{hook}"' in html
    # no movements yet: the history panel is an empty floor bay
    assert "No movements yet" in html


def test_login_is_a_staff_entry_sign(client):
    html = client.get("/login").get_data(as_text=True)
    assert "Staff sign-in" in html
    assert "entry-zone bay" in html
    assert "auth-aside" not in html
    assert "data-toggle-password" in html


def test_restacked_tables_carry_roles_labels_and_width_hooks(app, as_manager):
    from app.inventory import record_movement
    from app.models import MovementType
    from tests.conftest import get_product, get_user

    with app.app_context():
        # 10 -> 3 pcs, under the reorder level of 5, so the product shows in history and alerts
        record_movement(get_product(), MovementType.OUT, 7, get_user("staff"))

    detail = as_manager.get("/products/1").get_data(as_text=True)
    # movement history restacks into ledger lines on phones: explicit table roles survive it
    assert 'class="table data-table history-table align-middle mb-0" role="table"' in detail
    assert '<tbody id="history-body" role="rowgroup">' in detail
    assert '<td class="when" role="cell">' in detail

    report = as_manager.get("/reports/").get_data(as_text=True)
    assert 'class="table data-table report-table align-middle mb-0" role="table"' in report
    for label in ("SKUs", "Units", "Value at cost", "Value at selling price", "Potential margin", "Margin %"):
        assert f'data-label="{label}"' in report
    assert 'class="d-none d-md-table-cell col-share"' in report and "col-margin" in report

    alerts = as_manager.get("/stock/alerts").get_data(as_text=True)
    # the gauge drops out below 1280 (CSS on .cell-meter), Sold below 1200
    assert '<th class="d-none d-md-table-cell cell-meter" role="columnheader">Level</th>' in alerts
    assert '<th class="text-end d-none d-xl-table-cell" role="columnheader">Sold, 30 days</th>' in alerts


def test_topbar_search_has_a_short_placeholder_for_narrow_bars(as_staff):
    html = as_staff.get("/products/").get_data(as_text=True)
    assert 'placeholder="Scan a SKU or search products" data-placeholder-short="Scan or search"' in html
    assert "col-location" in html
