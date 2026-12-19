"""W.A.V.E Bank - a command-line banking application.

Built with Python and SQLite. Customers can register, log in, deposit,
withdraw, transfer money to another account, check their balance, view
their transaction history, and close their account.

Run it with:

    python wave_bank_account.py

The SQLite database is created automatically next to this file on first
run (wave_bank_account.db). Set the WAVE_BANK_DB environment variable to
use a different database path.

Note: this is a learning project. Passwords are hashed before storage,
but a 4-digit PIN is not suitable protection for a real banking system.
"""

import datetime
import getpass
import hashlib
import os
import random
import secrets
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(
    os.environ.get(
        "WAVE_BANK_DB",
        Path(__file__).resolve().with_name("wave_bank_account.db"),
    )
)

MIN_TRANSACTION = 10
MAX_TRANSACTION = 100_000


def now_string():
    """Return the current date and time, e.g. '19/12/2026 8:30:05'."""
    current = datetime.datetime.now()
    return (
        f"{current.day}/{current.month}/{current.year} "
        f"{current.hour}:{current.minute}:{current.second}"
    )


def connect():
    return sqlite3.connect(DATABASE_PATH)


def init_db():
    """Create the tables if they do not exist yet."""
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_register (
                timestamp TEXT,
                unique_id INTEGER,
                account_no INTEGER PRIMARY KEY,
                name TEXT,
                email TEXT,
                gender TEXT,
                state_of_origin TEXT,
                country TEXT,
                password TEXT
            );

            CREATE TABLE IF NOT EXISTS user_transaction (
                unique_id INTEGER,
                account_name TEXT,
                account_no INTEGER PRIMARY KEY,
                transaction_id INTEGER,
                transaction_type TEXT,
                amount REAL,
                timestamp TEXT
            );

            CREATE TABLE IF NOT EXISTS user_history_transaction (
                unique_id INTEGER,
                account_name TEXT,
                account_no INTEGER PRIMARY KEY,
                history TEXT
            );
            """
        )


# ---------------------------------------------------------------------------
# Balance helpers
# ---------------------------------------------------------------------------

def credit_amount(amount, current_balance):
    """Return the new balance after a deposit, or an error message."""
    if amount < 0:
        return "You can't input a negative value"
    if amount < MIN_TRANSACTION or amount > MAX_TRANSACTION:
        return "Amount must be between 10 and 100,000 naira"
    return current_balance + amount


def debit_amount(amount, current_balance):
    """Return the new balance after a withdrawal, or an error message."""
    if amount < 0:
        return "You can't input a negative value"
    if current_balance < amount:
        return "Debit amount exceed account balance"
    return current_balance - amount


def get_balance(current_balance):
    return current_balance


# Original names kept as aliases.
creditAmount1 = credit_amount
debitAmount1 = debit_amount
getBalance1 = get_balance


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def validate_password(password):
    """A password must be exactly 4 digits."""
    return password.isdigit() and len(password) == 4


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${digest}"


def check_password(password, stored):
    if "$" not in stored:
        return False
    salt, digest = stored.split("$", 1)
    return secrets.compare_digest(
        hashlib.sha256((salt + password).encode()).hexdigest(), digest
    )


def prompt_password(prompt="Password (any 4 digits only): "):
    while True:
        password = getpass.getpass(prompt)
        if validate_password(password):
            return password
        print("\nInvalid password. Please enter a 4-digit numeric password.\n")


def prompt_amount(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("\nPlease enter a whole number.\n")


# ---------------------------------------------------------------------------
# Account operations
# user_bio is the user_register row:
# (timestamp, unique_id, account_no, name, email, gender, state, country, pw)
# ---------------------------------------------------------------------------

def fetch_transaction(cursor, name, account_no):
    cursor.execute(
        "SELECT * FROM user_transaction WHERE account_name = ? AND account_no = ?",
        (name, account_no),
    )
    return cursor.fetchone()


def fetch_history(cursor, name, account_no):
    cursor.execute(
        "SELECT * FROM user_history_transaction "
        "WHERE account_name = ? AND account_no = ?",
        (name, account_no),
    )
    return cursor.fetchone()


def record_transaction(cursor, name, account_no, transaction_type, new_balance, record):
    timestamp = now_string()
    cursor.execute(
        "UPDATE user_transaction SET amount = ?, transaction_type = ?, "
        "timestamp = ? WHERE account_no = ?",
        (new_balance, transaction_type, timestamp, account_no),
    )
    previous = fetch_history(cursor, name, account_no)
    updated_history = f"{previous[3]}{record}"
    cursor.execute(
        "UPDATE user_history_transaction SET history = ? WHERE account_no = ?",
        (updated_history, account_no),
    )


def deposit(user_bio):
    name, account_no = user_bio[3], user_bio[2]
    print(f"\n{name}, deposit into account...\n")
    amount = prompt_amount("Deposit amount: ")

    with connect() as conn:
        cursor = conn.cursor()
        current_balance = fetch_transaction(cursor, name, account_no)[5]
        new_balance = credit_amount(amount, current_balance)
        if isinstance(new_balance, str):
            print(f"\n{new_balance}\n")
            return
        record = (
            f"{name}, you deposited {amount} on {now_string()}. "
            f"Your balance is now {new_balance}\n\n"
        )
        record_transaction(cursor, name, account_no, "deposit", new_balance, record)

    print(f"\nYou have deposited {amount} into your account successfully!\n")
    print(f"Current balance: {new_balance}\n")


def withdraw(user_bio):
    name, account_no = user_bio[3], user_bio[2]
    print(f"\n{name}, withdraw from account...\n")
    amount = prompt_amount("Withdraw amount: ")

    with connect() as conn:
        cursor = conn.cursor()
        current_balance = fetch_transaction(cursor, name, account_no)[5]
        new_balance = debit_amount(amount, current_balance)
        if isinstance(new_balance, str):
            print(f"\n{new_balance}\n")
            return
        record = (
            f"{name}, you withdrew {amount} on {now_string()}. "
            f"Your balance is now {new_balance}\n\n"
        )
        record_transaction(cursor, name, account_no, "withdraw", new_balance, record)

    print(f"\n{amount} successfully withdrawn!\n")
    print(f"Current balance: {new_balance}\n")


def check_balance(user_bio):
    name, account_no = user_bio[3], user_bio[2]
    with connect() as conn:
        row = fetch_transaction(conn.cursor(), name, account_no)
    print(f"\n{name}, your current balance is {get_balance(row[5])}\n")


def send_money(user_bio):
    sender_name, sender_account = user_bio[3], user_bio[2]
    amount = prompt_amount("Amount you want to send: ")
    receiver_name = input("Name of receiver: ")
    receiver_account = prompt_amount("Account number of receiver: ")

    if receiver_account == sender_account:
        print(
            f"\nHi {sender_name}, you can't transfer money to yourself, "
            "but you can deposit.\n"
        )
        return

    with connect() as conn:
        cursor = conn.cursor()
        sender_row = fetch_transaction(cursor, sender_name, sender_account)
        receiver_row = fetch_transaction(cursor, receiver_name, receiver_account)
        if receiver_row is None:
            print("\nReceiver account not found. Please check the name and "
                  "account number.\n")
            return

        sender_new = debit_amount(amount, sender_row[5])
        if isinstance(sender_new, str):
            print(f"\n{sender_new}\n")
            return
        receiver_new = credit_amount(amount, receiver_row[5])
        if isinstance(receiver_new, str):
            print(f"\n{receiver_new}\n")
            return

        timestamp = now_string()
        sender_record = (
            f"{sender_name}, you transferred {amount} to {receiver_name} "
            f"on {timestamp}. Your balance is now {sender_new}\n\n"
        )
        receiver_record = (
            f"{receiver_name}, you received a transfer of {amount} from "
            f"{sender_name} on {timestamp}. Your balance is now "
            f"{receiver_new}\n\n"
        )
        record_transaction(
            cursor, sender_name, sender_account, "transfer", sender_new, sender_record
        )
        record_transaction(
            cursor, receiver_name, receiver_account, "transfer",
            receiver_new, receiver_record,
        )

    print(
        f"\n{sender_name}, your transfer of {amount} to {receiver_name} "
        f"was successful. Your balance is now {sender_new}\n"
    )


def transaction_history(user_bio):
    name, account_no = user_bio[3], user_bio[2]
    print("\nTransaction history\n")
    with connect() as conn:
        row = fetch_history(conn.cursor(), name, account_no)
    print(row[3])


def main_bank_app(user_bio):
    print(f"\nHello {user_bio[3]}, select an option below\n")
    while True:
        try:
            choice = int(
                input(
                    "1. Deposit\n2. Withdraw\n3. Send money\n"
                    "4. Check balance\n5. Transaction history\n6. Log out\n\n"
                    f"{user_bio[3]}'s response: "
                )
            )
        except ValueError:
            print("\nPlease enter a number from 1 to 6.\n")
            continue

        if choice == 6:
            print(
                f"\nHi {user_bio[3]}, we hope you had a stress-free "
                "transaction today. Bye!\n"
            )
            break
        elif choice == 1:
            deposit(user_bio)
        elif choice == 2:
            withdraw(user_bio)
        elif choice == 3:
            send_money(user_bio)
        elif choice == 4:
            check_balance(user_bio)
        elif choice == 5:
            transaction_history(user_bio)
        else:
            print("\nWrong input, kindly input the right option.\n")


# ---------------------------------------------------------------------------
# Registration, login, account closure
# ---------------------------------------------------------------------------

def register():
    name = input("What is your name: ")
    email = input("Your email: ")

    gender = input("Your gender (male / female): ").strip().lower()
    while gender not in ("male", "female"):
        print("You inputted the wrong value. Please input the right answer.\n")
        gender = input("Your gender (male / female): ").strip().lower()

    state_of_origin = input("Your state of origin: ")
    country = input("Your country: ")
    password = prompt_password("Your password (any 4 digits only): ")

    account_no = int("".join(str(random.randint(1, 9)) for _ in range(10)))
    unique_id = int("".join(str(random.randint(1, 9)) for _ in range(3)))
    timestamp = now_string()

    with connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_register VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                timestamp, unique_id, account_no, name, email, gender,
                state_of_origin, country, hash_password(password),
            ),
        )
        cursor.execute(
            "INSERT INTO user_transaction VALUES (?, ?, ?, ?, ?, ?, ?)",
            (unique_id, name, account_no, unique_id, "open account", 0, timestamp),
        )
        cursor.execute(
            "INSERT INTO user_history_transaction VALUES (?, ?, ?, ?)",
            (unique_id, name, account_no, f"Opened account on {timestamp}\n\n"),
        )

    print("\nRegistration successful!\n")
    print(f"Your account number is {account_no}")
    print(f"Your unique ID is {unique_id}\n")
    print("Kindly remember your account number and password for logging in.\n")


def log_in():
    account_no = input("What is your account number: ")
    password = prompt_password("Password: ")

    with connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM user_register WHERE account_no = ?", (account_no,)
        )
        result = cursor.fetchone()

    if result and check_password(password, result[8]):
        print(f"\nAccess granted. Welcome {result[3]}, you are logged in now!\n")
        main_bank_app(result)
    else:
        print(
            "\nAccess denied. Incorrect account number or password. "
            "If you don't have an account with us yet, kindly register "
            "before logging in.\n"
        )


def delete_account():
    account_no = prompt_amount("Account number to be deleted: ")
    password = prompt_password("Password: ")

    with connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM user_register WHERE account_no = ?", (account_no,)
        )
        result = cursor.fetchone()
        if not result or not check_password(password, result[8]):
            print("\nAccount not found or password incorrect. Nothing deleted.\n")
            return
        for table in (
            "user_register",
            "user_transaction",
            "user_history_transaction",
        ):
            cursor.execute(
                f"DELETE FROM {table} WHERE account_no = ?", (account_no,)
            )

    print(f"\nAccount {account_no} was successfully deleted!\n")


def main():
    init_db()
    print("\nWelcome to W.A.V.E Bank, how can we help you?\n")
    while True:
        try:
            choice = int(
                input(
                    "1. Open an account\n2. Log into my account\n"
                    "3. Close down my account\n4. Quit\n\nUser's response: "
                )
            )
        except ValueError:
            print("\nPlease enter a number from 1 to 4.\n")
            continue

        if choice == 4:
            print("\nThank you for banking with us. We look forward to "
                  "seeing you soon. Bye!\n")
            break
        elif choice == 1:
            print("\nKindly register your bio data with us\n")
            register()
        elif choice == 2:
            print("\nLog in\n")
            log_in()
        elif choice == 3:
            print("\nClose down my account\n")
            delete_account()
        else:
            print("\nWrong input, kindly input the right option.\n")


if __name__ == "__main__":
    main()
