
"""HTTP test runner for StateGuard."""

import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from stateguard.oracle import replay_stock


@dataclass
class TestResult:
    name: str
    expected_status: int
    actual_status: int | None
    passed: bool
    response_body: str
    expected_body: str | None = None
    expected_quantity: int | None = None
    actual_quantity: int | None = None


def run_test(
    base_url: str,
    name: str,
    method: str,
    path: str,
    expected_status: int,
    json_body: dict | None = None,
    expected_body: str | None = None,
) -> TestResult:
    """Send an HTTP request and compare its status with the expected status."""

    url = base_url.rstrip("/") + "/" + path.lstrip("/")

    data = None
    headers = {}

    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = Request(
        url,
        data=data,
        headers=headers,
        method=method.upper(),
    )

    try:
        with urlopen(request, timeout=5) as response:
            actual_status = response.status
            response_body = response.read().decode("utf-8")

    except HTTPError as error:
        actual_status = error.code
        response_body = error.read().decode("utf-8")

    except URLError as error:
        actual_status = None
        response_body = str(error.reason)

    passed = actual_status == expected_status

    if expected_body is not None:
        passed = passed and expected_body in response_body

    return TestResult(
        name=name,
        expected_status=expected_status,
        actual_status=actual_status,
        passed=passed,
        response_body=response_body,
        expected_body=expected_body,
    )


def run_stock_movement_test(
    client,
    name: str,
    product_id: int,
    initial_quantity: int,
    transaction: dict,
) -> TestResult:
    """Submit a movement and independently verify its resulting stock."""

    expected_quantity = replay_stock(initial_quantity, [transaction])

    status, body = client.post(
        f"/api/products/{product_id}/movements",
        {
            **transaction,
            "note": f"StateGuard test: {name}",
        },
    )

    actual_quantity = None

    try:
        response = json.loads(body)
        actual_quantity = response.get("product", {}).get("quantity")
    except (json.JSONDecodeError, AttributeError):
        pass

    passed = status == 201 and actual_quantity == expected_quantity

    return TestResult(
        name=name,
        expected_status=201,
        actual_status=status,
        passed=passed,
        response_body=body,
        expected_quantity=expected_quantity,
        actual_quantity=actual_quantity,
    )


def print_result(result: TestResult) -> None:
    """Print a human-readable test result."""

    print(f"[{'PASS' if result.passed else 'FAIL'}] {result.name}")
    print(f"  Expected HTTP: {result.expected_status}")
    print(f"  Actual HTTP:   {result.actual_status}")

    if result.expected_quantity is not None:
        print(f"  Expected quantity: {result.expected_quantity}")
        print(f"  Actual quantity:   {result.actual_quantity}")
