# Checkpoint 4 — Historical Snapshot Integrity and State Transitions

## Objective
Verify historical stock movement integrity, failed-operation rollback, and authorization rules.

## Tests implemented

1. Historical snapshot integrity:
   - Recorded an initial stock movement.
   - Inserted a subsequent movement.
   - Verified that the original movement's kind, change, qty_before and qty_after remained unchanged.

2. Failed-operation rollback:
   - Attempted a stock withdrawal exceeding available inventory.
   - Verified HTTP 400.
   - Verified product quantity and movement count remained unchanged.

3. Authorization:
   - Attempted a stock adjustment as a staff user.
   - Verified HTTP 403.

## Results

| Test area | Result |
|---|---|
| Historical snapshot integrity | PASS |
| Failed-operation rollback | PASS |
| Staff adjustment authorization | PASS |
| StateGuard unit tests | 17 passed |
| Stockroom application tests | 13 failed |

## Existing defects observed

The full Stockroom test suite exposed failures involving:
- Incorrect stock-out quantity calculations.
- Incorrect historical quantity snapshots.
- Incorrect adjustment calculations.
- Acceptance of zero-quantity movements.
- Alert and reorder-level inconsistencies.
- Demo history generation failure.

These failures are recorded as observed defects. They are not all independent defects, and their introduction is not attributed to CP4.

## Limitations

The snapshot test verifies that a later database insertion does not modify an existing movement. It does not independently verify database-level protection against direct updates or deletions.

The checkpoint verifies rollback and authorization through application tests. No new application defects were deliberately introduced during this checkpoint.

## Conclusion

CP4 adds historical snapshot, rollback and authorization verification. All 17 StateGuard unit tests pass, and the three targeted CP4 checks pass. Existing Stockroom defects remain detectable through the broader application test suite.
EOF