# CP1 Evidence — D01: Incorrect Stock-Out Calculation

## Target application
Stockroom — inventory management application.

## Controlled defect
The stock-out calculation deducts one additional unit.

## Test scenario
- Product ID: 2
- Initial stock: 15
- Requested stock-out: 2

## Independent oracle calculation
Expected stock: 13

## Actual target application result
Recorded stock change: -3
Quantity before: 15
Quantity after: 12

## StateGuard verdict
FAIL — expected quantity (13) differs from actual quantity (12).

## Conclusion
The target application accepted the transaction but deducted
one additional unit. StateGuard's independent oracle detected
the discrepancy.
