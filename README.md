# W.A.V.E Bank — Python Banking Management System

A command-line banking application built with **Python** and **SQLite**.

## Features

- Account registration with a generated 10-digit account number
- Login with a 4-digit PIN (hashed before it is stored)
- Deposits (10 to 100,000 naira per transaction)
- Withdrawals, with a check that the amount does not exceed the balance
- Transfers between accounts, recorded in both customers' histories
- Balance enquiries
- Transaction history for every account
- Account closure

All customer, transaction and history data is stored persistently in a
SQLite database that the app creates automatically on first run.

## How to run

You need Python 3. No extra packages are required — `sqlite3` is part of
the standard library.

```bash
python wave_bank_account.py
```

Then choose an option from the menu:

```text
Welcome to W.A.V.E Bank, how can we help you?

1. Open an account
2. Log into my account
3. Close down my account
4. Quit
```

The database file (`wave_bank_account.db`) is created next to the script.
To use a different location, set the `WAVE_BANK_DB` environment variable.

## How it works

| Table | What it stores |
| --- | --- |
| `user_register` | Customer bio data and hashed PIN |
| `user_transaction` | Current balance, last transaction type and timestamp |
| `user_history_transaction` | Full transaction history for each account |

Deposits, withdrawals and transfers all update the balance and append a
dated entry to the customer's history, so the balance and the history
always agree.

## Tests

```bash
Python -m unittest test_wave_bank_account
```

## What I learned

Applying programming logic and database design to a real-world financial
workflow: validating amounts, keeping account data consistent across
deposits, withdrawals and transfers, and making data persistent with SQL
instead of losing it when the program ends.

## Author

Joshua Oseremen Oamen — Computer Science graduate, Ikeja, Lagos, Nigeria.
