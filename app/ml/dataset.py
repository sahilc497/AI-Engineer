"""
Bug Severity Training Dataset Specification.

Classes:
  - Critical: Crashes, SyntaxError, MemoryError, ImportError, Deadlocks, Fatal DB failures.
  - High: Core business logic failures, calculation errors, data corruption, Auth failures.
  - Medium: Boundary/edge-case failures, unhandled None/empty values, timeout on edge input.
  - Low: Minor string mismatch, formatting discrepancy, deprecation warnings.
"""

from typing import List, Dict

BASELINE_BUG_DATASET: List[Dict[str, any]] = [
    # ---- CRITICAL BUGS ----
    {
        "error_type": "SyntaxError",
        "error_message": "SyntaxError: invalid syntax in main.py line 42",
        "stack_depth": 1,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Critical"
    },
    {
        "error_type": "ModuleNotFoundError",
        "error_message": "ModuleNotFoundError: No module named 'cryptography.hazmat'",
        "stack_depth": 2,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Critical"
    },
    {
        "error_type": "ImportError",
        "error_message": "ImportError: cannot import name 'BaseModel' from partially initialized module 'pydantic'",
        "stack_depth": 3,
        "is_assertion": 0,
        "affected_lines": 2,
        "severity": "Critical"
    },
    {
        "error_type": "MemoryError",
        "error_message": "MemoryError: Unable to allocate 4.2 GiB for an array with shape (1000000, 500)",
        "stack_depth": 5,
        "is_assertion": 0,
        "affected_lines": 3,
        "severity": "Critical"
    },
    {
        "error_type": "RecursionError",
        "error_message": "RecursionError: maximum recursion depth exceeded while calling a Python object",
        "stack_depth": 25,
        "is_assertion": 0,
        "affected_lines": 5,
        "severity": "Critical"
    },
    {
        "error_type": "ConnectionRefusedError",
        "error_message": "ConnectionRefusedError: [Errno 111] Connection refused while connecting to database",
        "stack_depth": 6,
        "is_assertion": 0,
        "affected_lines": 2,
        "severity": "Critical"
    },
    {
        "error_type": "SystemExit",
        "error_message": "SystemExit: Process terminated abruptly during initialization",
        "stack_depth": 2,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Critical"
    },

    # ---- HIGH BUGS ----
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert calculate_balance(100, -50) == 50; returned 150",
        "stack_depth": 4,
        "is_assertion": 1,
        "affected_lines": 2,
        "severity": "High"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert authenticate_user('admin', 'wrong_pass') is False; returned True",
        "stack_depth": 5,
        "is_assertion": 1,
        "affected_lines": 3,
        "severity": "High"
    },
    {
        "error_type": "ZeroDivisionError",
        "error_message": "ZeroDivisionError: division by zero in calculate_interest_rate",
        "stack_depth": 4,
        "is_assertion": 0,
        "affected_lines": 2,
        "severity": "High"
    },
    {
        "error_type": "KeyError",
        "error_message": "KeyError: 'user_id' required key missing from transaction payload",
        "stack_depth": 4,
        "is_assertion": 0,
        "affected_lines": 2,
        "severity": "High"
    },
    {
        "error_type": "ValueError",
        "error_message": "ValueError: Negative amount not allowed for monetary transfer",
        "stack_depth": 3,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "High"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: expected transaction status 'COMPLETED', got 'PENDING'",
        "stack_depth": 6,
        "is_assertion": 1,
        "affected_lines": 4,
        "severity": "High"
    },

    # ---- MEDIUM BUGS ----
    {
        "error_type": "IndexError",
        "error_message": "IndexError: list index out of range when accessing optional secondary items",
        "stack_depth": 4,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Medium"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert paginate([], page=2) == {'items': [], 'total': 0}",
        "stack_depth": 3,
        "is_assertion": 1,
        "affected_lines": 2,
        "severity": "Medium"
    },
    {
        "error_type": "TypeError",
        "error_message": "TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'",
        "stack_depth": 3,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Medium"
    },
    {
        "error_type": "TimeoutError",
        "error_message": "TimeoutError: operation took 3.2s exceeding test limit of 2.0s",
        "stack_depth": 5,
        "is_assertion": 0,
        "affected_lines": 3,
        "severity": "Medium"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert len(response.json()['tags']) == 3, got 2",
        "stack_depth": 4,
        "is_assertion": 1,
        "affected_lines": 2,
        "severity": "Medium"
    },

    # ---- LOW BUGS ----
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert 'Status: OK' == 'status: ok' - case mismatch",
        "stack_depth": 2,
        "is_assertion": 1,
        "affected_lines": 1,
        "severity": "Low"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert 'User created.' in 'User created' - trailing period missing",
        "stack_depth": 2,
        "is_assertion": 1,
        "affected_lines": 1,
        "severity": "Low"
    },
    {
        "error_type": "DeprecationWarning",
        "error_message": "DeprecationWarning: datetime.utcnow() is deprecated and scheduled for removal",
        "stack_depth": 2,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Low"
    },
    {
        "error_type": "AssertionError",
        "error_message": "AssertionError: assert round(0.1 + 0.2, 5) == 0.30000; precision rounding",
        "stack_depth": 3,
        "is_assertion": 1,
        "affected_lines": 1,
        "severity": "Low"
    },
    {
        "error_type": "AttributeError",
        "error_message": "AttributeError: 'Logger' object has no attribute 'verbose_log'",
        "stack_depth": 2,
        "is_assertion": 0,
        "affected_lines": 1,
        "severity": "Low"
    }
]
