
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


def run_transaction_sequence(
    client,
    name: str,
    product_id: int,
    initial_quantity: int,
    database_path: str,
    transactions: list[dict],
) -> TestResult:
    """Submit multiple movements and verify their complete database history."""

    from stateguard.database import verify_transactions

    recorded_transactions = []
    api_responses = []
    status = None
    actual_quantity = None

    for index, transaction in enumerate(transactions, start=1):
        payload = {
            **transaction,
            "note": f"StateGuard sequence: {name}, operation {index}",
        }

        status, body = client.post(
            f"/api/products/{product_id}/movements",
            payload,
        )

        try:
            response = json.loads(body)
        except (json.JSONDecodeError, TypeError):
            response = {}

        api_responses.append({
            "operation": index,
            "status": status,
            "body": response if response else body,
        })

        if status != 201:
            break

        movement = response.get("movement", {})
        product = response.get("product", {})

        movement_id = movement.get("id")
        actual_quantity = product.get("quantity")

        if movement_id is None:
            break

        recorded_transactions.append({
            "movement_id": movement_id,
            "kind": transaction["kind"],
            "quantity": transaction["quantity"],
        })

    expected_quantity = replay_stock(
        initial_quantity,
        recorded_transactions,
    )

    verification_errors = verify_transactions(
        database_path,
        product_id,
        initial_quantity,
        recorded_transactions,
    )

    if len(recorded_transactions) != len(transactions):
        verification_errors.append(
            f"Only {len(recorded_transactions)} of "
            f"{len(transactions)} operations were completed."
        )

    passed = (
        len(recorded_transactions) == len(transactions)
        and status == 201
        and actual_quantity == expected_quantity
        and not verification_errors
    )

    return TestResult(
        name=name,
        expected_status=201,
        actual_status=status,
        passed=passed,
        response_body=json.dumps({
            "api_responses": api_responses,
            "recorded_transactions": recorded_transactions,
            "verification_errors": verification_errors,
        }, indent=2),
        expected_quantity=expected_quantity,
        actual_quantity=actual_quantity,
    )
