# Checkpoint 2 — Input Validation and Functional Testing

## 1. Objective

The objective of CP2 is to evaluate whether Stockroom correctly validates user input and handles invalid or boundary-value transactions.

StateGuard tests the target application's HTTP endpoints and compares observed behaviour against independently defined expectations.

CP2 extends the integration work completed in CP1 and focuses on input validation, negative testing, boundary-value testing and functional correctness.

## 2. Scope

The checkpoint focuses on:

- Required input validation
- Quantity validation
- Boundary-value handling
- Functional correctness of inventory transactions
- Detection of invalid requests that are incorrectly accepted
- Verification that rejected transactions do not modify inventory

## 3. Controlled Defects

Three controlled defects were introduced for this checkpoint.

| ID | Defect | Expected behaviour |
|---|---|---|
| D02 | Missing quantity accepted | Reject requests without a required quantity |
| D03 | Zero quantity accepted | Reject zero-quantity stock movements |
| D04 | Exact-zero boundary incorrectly rejected | Allow valid transactions that result in zero stock |

Each defect was deliberately introduced and reproduced against the target application.

## 4. Testing Approach

The following testing techniques were used:

- **Positive testing:** Verify that valid transactions are accepted.
- **Negative testing:** Verify that invalid requests are rejected.
- **Boundary-value testing:** Examine behaviour at important inventory limits.
- **HTTP response validation:** Verify expected status codes and response content.
- **Inventory verification:** Compare expected stock changes with actual application results.
- **Independent oracle verification:** Calculate expected inventory changes without relying on the target application's inventory calculation.

Test evidence includes the submitted request, expected behaviour, actual response and final verdict.

## 5. D02 — Missing Quantity Accepted

### 5.1 Defect Description

The movement API should reject a stock movement request when the required `quantity` field is missing.

The original implementation passed the missing value to the inventory validation function, which rejected it.

To introduce D02, the API route was deliberately modified to use a default quantity of 1:

```python
data.get("quantity", 1)
```

Consequently, a request without a `quantity` field is treated as a movement of one unit.

### 5.2 Test Scenario

- Product ID: 2
- Product: Logitech K120 Wired USB Keyboard
- Initial recorded stock: 12 units
- Movement type: OUT

The following request was submitted:

```json
{
    "kind": "out",
    "note": "StateGuard D02 missing quantity test"
}
```

The request deliberately omitted the `quantity` field.

### 5.3 Expected Behaviour

The application should reject the request because quantity is a required field.

Expected HTTP status: **400 Bad Request**

The product's stock should remain unchanged.

### 5.4 Actual Behaviour

Stockroom accepted the request and returned:

- HTTP status: 201 Created
- Movement ID: 441
- Movement type: OUT
- Recorded stock change: -2
- Quantity before: 12
- Quantity after: 10

The application accepted a request with a missing quantity and modified the inventory.

The additional deduction occurred because D01, the incorrect stock-out calculation defect, was also active during this test.

### 5.5 Test Verdict

**FAIL — D02 successfully reproduced.**

The application did not reject a request with a missing required field. Instead, it substituted a default quantity and processed the transaction.

This demonstrates an input-validation failure.

## 6. D03 — Zero Quantity Accepted

### 6.1 Defect Description

Stock movements of type IN, OUT and RETURN require a strictly positive quantity.

The original validation condition rejected zero and negative quantities:

```python
if quantity <= 0:
```

To introduce D03, the condition was deliberately modified to:

```python
if quantity < 0:
```

This allows a zero-quantity stock movement to pass validation.

### 6.2 Test Scenario

- Product ID: 26
- Product: D-Link Cat6 Patch Cable 3m
- Initial stock: 78 units
- Movement type: OUT
- Requested quantity: 0

The following request was submitted:

```json
{
    "kind": "out",
    "quantity": 0,
    "note": "StateGuard D03 zero quantity test"
}
```

### 6.3 Expected Behaviour

The application should reject a zero-quantity stock movement.

Expected HTTP status: **400 Bad Request**

The product's stock should remain unchanged at 78 units.

### 6.4 Actual Behaviour

Stockroom accepted the request and returned:

- HTTP status: 201 Created
- Movement ID: 442
- Movement type: OUT
- Recorded stock change: -1
- Quantity before: 78
- Quantity after: 77

The application accepted an invalid zero-quantity request and modified the inventory.

The additional deduction occurred because D01 was also active. Its incorrect stock-out calculation transformed the requested quantity of zero into a deduction of one unit.

### 6.5 Test Verdict

**FAIL — D03 successfully reproduced.**

Stockroom accepted a zero-quantity stock movement instead of rejecting it. The inventory was modified despite the request specifying zero units.

This demonstrates a failure in quantity validation.

## 7. D04 — Exact-Zero Boundary Incorrectly Rejected

### 7.1 Defect Description

Stockroom should allow a valid inventory transaction to reduce stock to exactly zero.

The original inventory safeguard used the condition:

```python
Product.quantity + change >= 0
```

This permits a transaction when the resulting stock is zero or greater.

To introduce D04, the condition was deliberately modified to:

```python
Product.quantity + change > 0
```

This incorrectly rejects transactions that result in exactly zero stock.

### 7.2 Test Scenario

- Product ID: 36
- Product: APC Back-UPS BX600C-IN 600VA
- Initial stock: 2 units
- Movement type: ADJUST
- Adjustment reason: `count_correction`
- Requested adjustment: -2 units

The following request was submitted:

```json
{
    "kind": "adjust",
    "quantity": -2,
    "reason": "count_correction",
    "note": "StateGuard D04 exact-zero boundary test"
}
```

The request attempted to correct the inventory balance from 2 units to exactly zero.

### 7.3 Expected Behaviour

The application should accept the adjustment because zero is a valid inventory balance.

Expected HTTP status: **201 Created**

Expected final stock: 0 units.

### 7.4 Actual Behaviour

Stockroom rejected the request and returned:

- HTTP status: 400 Bad Request
- Error: Only 2 pcs of PWR-UP-0401 in stock, can't remove 2.

The database was subsequently inspected:

```text
36|2
```

The product remained at 2 units because the transaction was rejected.

### 7.5 Test Verdict

**FAIL — D04 successfully reproduced.**

Stockroom incorrectly rejected a valid transaction that would have resulted in exactly zero stock.

This demonstrates an off-by-one boundary error in the inventory safeguard.

## 8. Results Summary

| Defect | Expected HTTP | Actual HTTP | Observed behaviour |
|---|---:|---:|---|
| D02 | 400 | 201 | Missing quantity accepted |
| D03 | 400 | 201 | Zero quantity accepted |
| D04 | 201 | 400 | Valid exact-zero adjustment rejected |

All three defects were successfully reproduced through authenticated HTTP requests.

D01 remained active during the D02 and D03 tests, affecting the recorded stock deductions. D04 was tested using an adjustment operation, avoiding D01's stock-out calculation defect.

## 9. Success Criteria and Remaining Work

The three controlled defects have been introduced and manually reproduced.

The following work remains before CP2 can be considered complete:

1. Implement automated StateGuard tests for D02, D03 and D04.
2. Verify that the tests detect the defective behaviour consistently.
3. Verify that valid inventory operations continue to work.
4. Preserve automated test results and supporting evidence.
5. Update the checkpoint documentation with the automated results.

## 10. Deliverables

- Three controlled defects (D02–D04).
- Manual HTTP reproduction of each defect.
- Expected-versus-actual result comparisons.
- Database verification for the D04 boundary test.
- Updated StateGuard automated tests (pending).
- Final checkpoint test report (pending).

## 11. Cumulative Defect Count

| Checkpoint | Defects introduced | Cumulative total |
|---|---:|---:|
| CP1 | D01 | 1 |
| CP2 | D02–D04 | 4 |

**Current CP2 status:** All three defects have been injected and successfully reproduced manually. Automated StateGuard test integration remains outstanding.