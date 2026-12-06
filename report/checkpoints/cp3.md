# Checkpoint 3 — Transaction Replay and Data Consistency

## 1. Objective

The objective of CP3 is to evaluate whether Stockroom maintains consistent inventory records across multiple consecutive stock movements.

StateGuard extends its previous testing capabilities by introducing an independent transaction-replay oracle and read-only database verification.

The oracle calculates expected inventory balances from the original operations submitted by StateGuard, independently of Stockroom's inventory calculations.

## 2. Scope

This checkpoint focuses on:

- Transaction replay and expected balance calculation
- Multiple consecutive inventory movements
- Stock-in, stock-out, return and adjustment operations
- Verification of recorded transaction changes
- Verification of `qty_before` and `qty_after` snapshots
- Final product quantity consistency
- Detection of inconsistencies between submitted operations and database records

## 3. Implementation

Two main components were added.

### 3.1 Transaction Replay Oracle

The existing `oracle.py` component provides independent inventory calculations.

For each submitted transaction, the oracle determines the expected signed change:

| Movement type | Expected change |
|---|---:|
| IN | Positive quantity |
| OUT | Negative quantity |
| RETURN | Positive quantity |
| ADJUST | Signed adjustment quantity |

The expected inventory balance is calculated by applying these changes sequentially, without relying on the target application's recorded movement values.

### 3.2 Read-only Database Verification

A new module, `src/stateguard/database.py`, was implemented.

The `verify_transactions()` function opens the SQLite database in read-only mode and checks:

- Whether each submitted movement exists
- Whether it belongs to the expected product
- Whether its movement type is correct
- Whether its signed quantity change is correct
- Whether `qty_before` and `qty_after` match the independently calculated balances
- Whether the final product quantity matches the expected balance

The verifier returns a list of detected inconsistencies.

### 3.3 Integration Runner

The `run_transaction_sequence()` function was added to `src/stateguard/runner.py`.

It submits multiple movements through Stockroom's authenticated HTTP API, records the returned movement IDs and original submitted operations, independently calculates the expected balance and invokes the database verifier.

## 4. Automated Unit Testing

Seven database verification tests were added in:

`tests/unit/test_database.py`

The tests cover:

1. A valid transaction history.
2. An incorrect signed movement change.
3. An incorrect `qty_before` snapshot.
4. An incorrect `qty_after` snapshot.
5. An incorrect final product quantity.
6. A missing movement record.
7. A multi-operation sequence containing IN, OUT, RETURN and ADJUST.

The complete unit test suite was executed:

**Result: 16 tests passed.**

## 5. Four-Movement Integration Test

### 5.1 Test Scenario

The integration test used:

- Product ID: 1
- Product: Logitech MK270 Wireless Keyboard & Mouse Combo
- Initial quantity: 106 units
- Authenticated user: Manager account
- Target API: `http://127.0.0.1:5001`

Four consecutive operations were submitted:

| Operation | Movement | Requested quantity |
|---|---|---:|
| 1 | IN | 2 |
| 2 | OUT | 2 |
| 3 | RETURN | 1 |
| 4 | ADJUST | -1 |

All four requests returned HTTP 201 Created.

### 5.2 Expected Behaviour

The independent oracle calculated:

| Operation | Expected change | Expected balance |
|---|---:|---:|
| Initial | — | 106 |
| IN | +2 | 108 |
| OUT | -2 | 106 |
| RETURN | +1 | 107 |
| ADJUST | -1 | 106 |

Expected final quantity: **106 units**.

### 5.3 Actual Behaviour

Stockroom returned the following recorded changes:

| Operation | Requested quantity | Actual change | Actual balance |
|---|---:|---:|---:|
| Initial | — | — | 106 |
| IN | 2 | +2 | 108 |
| OUT | 2 | -3 | 105 |
| RETURN | 1 | +1 | 106 |
| ADJUST | -1 | -1 | 105 |

Actual final quantity: **105 units**.

### 5.4 Verification Results

StateGuard detected seven inconsistencies:

- Movement 5: signed change expected -2, received -3.
- Movement 5: `qty_after` expected 106, received 105.
- Movement 6: `qty_before` expected 106, received 105.
- Movement 6: `qty_after` expected 107, received 106.
- Movement 7: `qty_before` expected 107, received 106.
- Movement 7: `qty_after` expected 106, received 105.
- Final quantity expected 106, received 105.

### 5.5 Test Verdict

**FAIL — Existing stock-out calculation defect detected.**

The stock-out operation deducted three units instead of the requested two.

StateGuard detected the incorrect movement change and the resulting inconsistencies in subsequent transaction snapshots and the final product quantity.

This demonstrates that the independent replay oracle can identify an incorrect transaction and trace its effect through a sequence of subsequent movements.

## 6. Results Summary

| Area | Result |
|---|---|
| Independent transaction replay | Implemented |
| Read-only SQLite verification | Implemented |
| IN, OUT, RETURN and ADJUST integration | Executed |
| Incorrect stock-out calculation | Detected |
| Snapshot inconsistencies | Detected |
| Final quantity inconsistency | Detected |
| Automated unit tests | 16 passed |

## 7. Controlled Defects and Remaining Work

The integration test detected the existing stock-out calculation defect from an earlier checkpoint.

The three additional CP3 defects have not yet been independently injected and demonstrated.

Remaining work:

1. Introduce three controlled transaction-consistency defects on the designated defect-testing branch.
2. Reproduce each defect through StateGuard.
3. Record expected and actual results.
4. Preserve demonstration evidence.
5. Complete the checkpoint report with the additional defect results.

## 8. Deliverables

- Independent transaction replay functionality.
- Read-only SQLite database verifier.
- Multi-operation HTTP integration runner.
- Seven database verification unit tests.
- Four-movement integration test evidence.
- Detection of the existing stock-out calculation defect.
- Sixteen passing unit tests.

## 9. Cumulative Defect Count

The three additional CP3 defects remain pending injection and demonstration. Therefore, they are not included in the confirmed cumulative defect count yet.

**CP3 status:** Core transaction replay and database consistency verification implemented, committed and unit-tested. Additional controlled defect demonstrations and final evidence remain outstanding.