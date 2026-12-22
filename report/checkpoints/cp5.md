# CP5 – Final Regression Testing and Evaluation

## 1. Objective

The objective of CP5 was to complete the final regression-testing phase of StateGuard, evaluate its effectiveness in identifying application defects, and consolidate the implementation and testing results.

## 2. Implementation and Testing Activities

The final phase included:

- Completion and refinement of the StateGuard database verification implementation.
- Integration testing through `tests/integration/test_stockroom_http.py`.
- Introduction of deliberate defects into the Stockroom application to evaluate defect detection.
- Execution of the Stockroom regression test suite.
- Final verification of the StateGuard testing framework.

## 3. Defect Injection

Additional defects were introduced into the Stockroom application across several functional areas:

| ID | Injected defect |
|---|---|
| D05 | Incorrect stock-in calculation |
| D06 | Incorrect return calculation |
| D07 | Bypass of the non-negative inventory safeguard |
| D11 | Partial transaction commit |
| D12 | Authorization validation bypass |

The injected defects cover inventory calculations, transaction consistency, and access control. They are documented directly in the relevant application source files.

## 4. Regression Testing Results

Two test suites were executed successfully as part of the evaluation.

**StateGuard test suite**

<badge color="success">18 passed</badge>

All 18 tests passed, confirming the successful execution of the StateGuard testing framework following the final implementation changes.

**Stockroom regression test suite**

<badge color="success">108 passed</badge> <badge color="warning">18 failures detected</badge>

The regression suite exercised the application's inventory and transaction functionality. It identified failures involving:

- Stock-in and stock-out calculations.
- Return and adjustment operations.
- Inventory boundary protection.
- Quantity validation.
- Transaction rollback.
- Low-stock detection.
- Ledger consistency and transaction history.

The complete execution results were saved in `report/stockroom_test_results.txt`.

## 5. Evaluation

The final evaluation demonstrated that StateGuard could execute its verification suite successfully while the Stockroom regression tests exposed application-level inconsistencies.

The testing activities covered multiple critical areas, including:

- Database consistency.
- Inventory state verification.
- Transaction integrity.
- HTTP integration.
- Authorization behaviour.
- Regression detection.

The combination of unit, integration, database, and regression testing provided broad coverage of the target application's behaviour.

## 6. Conclusion

CP5 successfully concluded the final testing and evaluation phase of StateGuard.

The final implementation passed all 18 StateGuard tests, while the Stockroom regression suite identified 18 failing test cases across important application functions.

The results demonstrate the practical value of combining automated testing, database verification, transaction checks, and deliberate defect injection. StateGuard provides a structured approach to identifying application inconsistencies and evaluating software reliability.