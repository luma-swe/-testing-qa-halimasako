# CP1 Evidence — D01: Incorrect Stock-Out Calculation

## 1. Target Application

Stockroom — an inventory management application.

## 2. Controlled Defect

The stock-out calculation deducts one additional unit from the product's inventory.

## 3. Test Scenario

- Product ID: 2
- Initial stock: 15 units
- Requested stock-out: 2 units

## 4. Independent Oracle Calculation

StateGuard independently calculates the expected stock balance:

15 - 2 = 13 units

## 5. Actual Application Result

Stockroom recorded the following transaction:

- Movement type: OUT
- Recorded stock change: -3
- Quantity before: 15
- Quantity after: 12

## 6. Test Result

**Expected stock:** 13 units

**Actual stock:** 12 units

**StateGuard verdict:** FAIL

## 7. Conclusion

The Stockroom application accepted the stock-out transaction but deducted one additional unit.

StateGuard detected this discrepancy using its independent stock calculation oracle, without relying on the target application's recorded stock change.

This demonstrates the detection of controlled defect D01.