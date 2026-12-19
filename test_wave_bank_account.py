import unittest

from wave_bank_account import (
    check_password,
    credit_amount,
    debit_amount,
    get_balance,
    hash_password,
    validate_password,
)


class TestCreditAmount(unittest.TestCase):
    def test_deposit_adds_to_balance(self):
        self.assertEqual(credit_amount(500, 1000), 1500)

    def test_negative_deposit_is_rejected(self):
        self.assertIsInstance(credit_amount(-50, 1000), str)

    def test_deposit_below_minimum_is_rejected(self):
        self.assertIsInstance(credit_amount(5, 1000), str)

    def test_deposit_above_maximum_is_rejected(self):
        self.assertIsInstance(credit_amount(100_001, 1000), str)


class TestDebitAmount(unittest.TestCase):
    def test_withdrawal_reduces_balance(self):
        self.assertEqual(debit_amount(400, 1000), 600)

    def test_withdrawal_above_balance_is_rejected(self):
        self.assertEqual(
            debit_amount(2000, 1000), "Debit amount exceed account balance"
        )

    def test_negative_withdrawal_is_rejected(self):
        self.assertIsInstance(debit_amount(-10, 1000), str)


class TestPassword(unittest.TestCase):
    def test_four_digit_password_is_valid(self):
        self.assertTrue(validate_password("1234"))

    def test_other_passwords_are_invalid(self):
        self.assertFalse(validate_password("123"))
        self.assertFalse(validate_password("abcd"))

    def test_hashed_password_can_be_verified(self):
        stored = hash_password("1234")
        self.assertNotIn("1234", stored)
        self.assertTrue(check_password("1234", stored))
        self.assertFalse(check_password("9999", stored))


class TestGetBalance(unittest.TestCase):
    def test_returns_balance(self):
        self.assertEqual(get_balance(2500), 2500)


if __name__ == "__main__":
    unittest.main()
