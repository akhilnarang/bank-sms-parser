"""Fixture-driven tests: one parametrized case per real SMS shape."""

import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from bank_sms_parser import parse_sms
from bank_sms_parser.exceptions import ParseError

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "sms"


def _read(rel: str) -> str:
    return (FIXTURES_DIR / rel).read_text()


def _assert_matches(parsed, expected: dict) -> None:
    """Assert the per-field expected dict matches the parsed.transaction.

    Field 'email_type' is on parsed, not parsed.transaction.
    'amount' and 'currency' compare against parsed.transaction.amount.
    'balance' compares against parsed.transaction.balance.amount (if set).
    Other fields compare directly.
    """
    assert parsed.email_type == expected["email_type"]
    if "ledger_role" in expected:
        assert parsed.ledger_role == expected["ledger_role"]
    txn = parsed.transaction
    assert txn is not None, "parsed.transaction was None"
    if "direction" in expected:
        assert txn.direction == expected["direction"]
    if "amount" in expected:
        assert txn.amount.amount == expected["amount"]
    if "currency" in expected:
        assert txn.amount.currency == expected["currency"]
    if "card_mask" in expected:
        assert txn.card_mask == expected["card_mask"]
    if "account_mask" in expected:
        assert txn.account_mask == expected["account_mask"]
    if "counterparty" in expected:
        assert txn.counterparty == expected["counterparty"]
    if "balance" in expected:
        assert txn.balance is not None
        assert txn.balance.amount == expected["balance"]
    if "transaction_date" in expected:
        assert txn.transaction_date == expected["transaction_date"]
    if "transaction_time" in expected:
        assert txn.transaction_time == expected["transaction_time"]
    if "channel" in expected:
        assert txn.channel == expected["channel"]
    if "reference_number" in expected:
        assert txn.reference_number == expected["reference_number"]


@pytest.mark.parametrize(
    "bank, fixture, expected",
    [
        (
            "hdfc",
            "hdfc/dc_spend.txt",
            {
                "email_type": "hdfc_dc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("3000"),
                "currency": "INR",
                "card_mask": "x0000",
                "counterparty": "PZCREDIT0000000",
                "balance": Decimal("142.26"),
                "transaction_date": datetime.date(2026, 5, 2),
                "transaction_time": datetime.time(0, 17, 56),
            },
        ),
        (
            "hdfc",
            "hdfc/cc_spend.txt",
            {
                "email_type": "hdfc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("10290"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "EAZYDINE0000000",
                "transaction_date": datetime.date(2026, 5, 2),
                "transaction_time": datetime.time(22, 26, 1),
                "channel": "card",
            },
        ),
        # Amount-first CC spend variant: "Rs.X spent on HDFC Bank Card x0000 at
        # MERCHANT on <dt>.Not U?" — lowercase verbs, x-prefixed mask, and the
        # ".Not U?" trailer glued to the datetime (no space).
        (
            "hdfc",
            "hdfc/cc_spend_amount_first.txt",
            {
                "email_type": "hdfc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("569"),
                "currency": "INR",
                "card_mask": "x0000",
                "counterparty": "RAZ*SampleFood",
                "transaction_date": datetime.date(2026, 7, 12),
                "transaction_time": datetime.time(17, 0, 56),
                "channel": "card",
            },
        ),
        (
            "hdfc",
            "hdfc/cc_refund.txt",
            {
                "email_type": "hdfc_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("254"),
                "currency": "INR",
                "card_mask": "0000",
                "channel": "upi",
                "reference_number": "000000000000",
                "transaction_date": datetime.date(2026, 5, 1),
                "ledger_role": "settlement",
            },
        ),
        (
            "hdfc",
            "hdfc/cc_merchant_refund.txt",
            {
                "email_type": "hdfc_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("262.56"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "SampleMerchant Payments BANGALORE IND",
                "channel": "card",
                "transaction_date": datetime.date(2026, 5, 17),
                "ledger_role": "settlement",
            },
        ),
        (
            "hdfc",
            "hdfc/cc_payment_received.txt",
            {
                "email_type": "hdfc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1000"),
                "currency": "INR",
                "card_mask": "0000",
                "reference_number": "000XXXXXXXXXXXX",
                "transaction_date": datetime.date(2026, 5, 8),
            },
        ),
        # Spaced "Rs. 1,000" variant — guards the optional `\s*` after `Rs.`
        # and the grouped-digit amount.
        (
            "hdfc",
            "hdfc/cc_payment_received_spaced.txt",
            {
                "email_type": "hdfc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1000"),
                "currency": "INR",
                "card_mask": "0000",
                "reference_number": "000XXXXXXXXXXXX",
                "transaction_date": datetime.date(2026, 5, 8),
            },
        ),
        (
            "hdfc",
            "hdfc/account_imps_credit.txt",
            {
                "email_type": "hdfc_account_transaction_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "xx0000",
                "counterparty": "Customer",
                "reference_number": "000000000000",
                "channel": "imps",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 5, 3),
            },
        ),
        (
            "hdfc",
            "hdfc/account_upi_credit.txt",
            {
                "email_type": "hdfc_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("1.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "customer@bank",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 9),
            },
        ),
        (
            "equitas",
            "equitas/cc_spend.txt",
            {
                "email_type": "equitas_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("30.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "CITY REALTY AND DEVELO",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 5, 1),
                "transaction_time": datetime.time(19, 53, 18),
            },
        ),
        # AU debit: the order ID before the hyphen is dropped, because one
        # order can debit twice (transfer and fee) with the same ID.
        (
            "au",
            "au/account_debit.txt",
            {
                "email_type": "au_account_debit_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "account_mask": "X0000",
                "counterparty": "International Transfe",
                "reference_number": None,
                "balance": Decimal("1000.00"),
                "transaction_date": datetime.date(2026, 11, 16),
            },
        ),
        # AU compact debit: the rail sets the channel and its number is the
        # reference.
        (
            "au",
            "au/account_neft_debit.txt",
            {
                "email_type": "au_account_debit_alert",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "account_mask": "X0000",
                "counterparty": "SAMPLE PAYEE",
                "reference_number": "AUBLN00000000000000000000",
                "channel": "neft",
                "balance": Decimal("0.00"),
                "transaction_date": datetime.date(2026, 11, 25),
            },
        ),
        (
            "au",
            "au/account_debit_fee.txt",
            {
                "email_type": "au_account_debit_alert",
                "amount": Decimal("123.45"),
                "counterparty": "CURRENCY CONVERSION T",
                "reference_number": None,
            },
        ),
        # AU IMPS credit: the rail prefix becomes the channel and the bare
        # number is the reference.
        (
            "au",
            "au/account_imps_credit.txt",
            {
                "email_type": "au_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "account_mask": "X0000",
                "counterparty": "CUSTOMER",
                "reference_number": "000000000000",
                "channel": "imps",
                "balance": Decimal("13345.00"),
                "transaction_date": datetime.date(2026, 11, 16),
            },
        ),
        (
            "au",
            "au/account_credit.txt",
            {
                "email_type": "au_account_credit_alert",
                "direction": "credit",
                "counterparty": "samplepayer-S",
                "reference_number": "ABCDE_0000_00000000000000",
                "channel": None,
            },
        ),
        # AU interest: the "Ref" text is a description, so no reference.
        (
            "au",
            "au/account_interest_credit.txt",
            {
                "email_type": "au_account_interest_credit_alert",
                "direction": "credit",
                "amount": Decimal("12.34"),
                "account_mask": "X0000",
                "counterparty": None,
                "reference_number": None,
                "channel": "interest",
                "balance": Decimal("56.78"),
                "transaction_date": datetime.date(2026, 11, 30),
            },
        ),
        # AU NEFT confirmation completes the earlier debit by its reference.
        (
            "au",
            "au/account_neft_completion.txt",
            {
                "email_type": "au_account_neft_completion_alert",
                "ledger_role": "completion",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "account_mask": None,
                "reference_number": "AUBLN00000000000000000000",
                "channel": "neft",
                "transaction_date": datetime.date(2026, 11, 25),
                "transaction_time": datetime.time(18, 19),
            },
        ),
        (
            "axis",
            "axis/cc_payment_received.txt",
            {
                "email_type": "axis_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("15000"),
                "currency": "INR",
                "card_mask": "XX0000",
                "transaction_date": datetime.date(2026, 5, 2),
            },
        ),
        (
            "idfc",
            "idfc/cc_payment_received.txt",
            {
                "email_type": "idfc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("3000.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "transaction_date": datetime.date(2026, 5, 2),
            },
        ),
        (
            "idfc",
            "idfc/cc_spend.txt",
            {
                "email_type": "idfc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("370.80"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT LTD",
                "channel": "card",
                "balance": Decimal("99999.9"),
                "transaction_date": datetime.date(2026, 7, 5),
                "transaction_time": datetime.time(11, 54),
            },
        ),
        (
            "idfc",
            "idfc/cc_spend_foreign.txt",
            {
                "email_type": "idfc_cc_transaction_alert",
                "amount": Decimal("100.00"),
                "currency": "SGD",
                "counterparty": "SAMPLE MERCHANT",
                "balance": Decimal("99999.9"),
                "transaction_date": datetime.date(2026, 9, 1),
            },
        ),
        (
            "idfc",
            "idfc/cc_spend_google_pay.txt",
            {
                "email_type": "idfc_cc_transaction_alert",
                "amount": Decimal("12.40"),
                "currency": "SGD",
                "card_mask": "XXXX0000",
                "counterparty": "SAMPLE CAFE",
                "balance": Decimal("99999"),
                "transaction_date": datetime.date(2026, 9, 1),
                "transaction_time": datetime.time(7, 26),
            },
        ),
        (
            "idfc",
            "idfc/cc_spend_zero_forex.txt",
            {
                "email_type": "idfc_cc_transaction_alert",
                "amount": Decimal("1500.50"),
                "currency": "THB",
                "counterparty": "SAMPLE RESTAURANT",
                "balance": Decimal("88888.8"),
                "transaction_date": datetime.date(2026, 9, 2),
                "transaction_time": datetime.time(20, 45),
            },
        ),
        (
            "idfc",
            "idfc/cc_reversal.txt",
            {
                "email_type": "idfc_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("75.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT",
                "transaction_date": datetime.date(2026, 9, 3),
            },
        ),
        (
            "idfc",
            "idfc/cc_excess_refund.txt",
            {
                "email_type": "idfc_cc_excess_refund_alert",
                "direction": "debit",
                "amount": Decimal("1234.56"),
                "card_mask": "XXXXXXXXXXXX0000",
                "reference_number": "1000000001",
                "transaction_date": None,
            },
        ),
        (
            "idfc",
            "idfc/account_spend.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("2448.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "INSTAMART",
                "channel": "card",
                "transaction_date": datetime.date(2026, 5, 4),
            },
        ),
        (
            "idfc",
            "idfc/account_upi_debit.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("20000.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "CUSTOMER NAME",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("16442.65"),
                "transaction_date": datetime.date(2026, 5, 9),
            },
        ),
        # Dotted-payee variant — guards against a `[^.]+?` payee class that
        # would silently reject merchants like "M/S A.B. MART".
        (
            "idfc",
            "idfc/account_upi_debit_dotted_payee.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("750.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "M/S A.B. MART",
                "reference_number": "000000000001",
                "channel": "upi",
                "balance": Decimal("10000.00"),
                "transaction_date": datetime.date(2026, 5, 9),
            },
        ),
        (
            "idfc",
            "idfc/account_balance_credit_165.txt",
            {
                "email_type": "idfc_account_balance_credit_alert",
                "direction": "credit",
                "amount": Decimal("50000.00"),
                "currency": "INR",
                "account_mask": "XXXXX000001",
                "balance": Decimal("99999.00"),
                "transaction_date": datetime.date(2026, 5, 25),
                "transaction_time": datetime.time(12, 53),
            },
        ),
        (
            "idfc",
            "idfc/account_balance_debit_166.txt",
            {
                "email_type": "idfc_account_balance_debit_alert",
                "direction": "debit",
                "amount": Decimal("50000.00"),
                "currency": "INR",
                "account_mask": "XXXXX000002",
                "balance": Decimal("0.00"),
                "transaction_date": datetime.date(2026, 5, 25),
                "transaction_time": datetime.time(12, 53),
            },
        ),
        (
            "indusind",
            "indusind/account_upi_credit.txt",
            {
                "email_type": "indusind_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "9999999999@bank",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("12345.00"),
            },
        ),
        (
            "indusind",
            "indusind/account_upi_debit.txt",
            {
                "email_type": "indusind_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("46500.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "9999999999@bank",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("0.00"),
            },
        ),
        (
            "indusind",
            "indusind/account_imps_debit.txt",
            {
                "email_type": "indusind_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("12345"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "Acct XXXXXXX0001/Customer",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 3),
            },
        ),
        # IndusInd narration credit: "N/<UTR>/<IFSC>/<name>" is a NEFT credit.
        (
            "indusind",
            "indusind/account_neft_credit.txt",
            {
                "email_type": "indusind_account_transaction_alert",
                "direction": "credit",
                "amount": Decimal("1234.56"),
                "account_mask": "XXXXXXXX0000",
                "counterparty": "Sample Payer",
                "reference_number": "SAMP000000000000",
                "channel": "neft",
            },
        ),
        # IndusInd credit-card spend (distinct from the account UPI/IMPS shapes):
        # carries an in-body date + 12-hour time and an "Avl Lmt" credit limit.
        (
            "indusind",
            "indusind/cc_spend.txt",
            {
                "email_type": "indusind_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "PYU*SWIGGY FOOD",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 5, 22),
                "transaction_time": datetime.time(19, 58, 13),
                "channel": "card",
            },
        ),
        (
            "indusind",
            "indusind/cc_payment_received.txt",
            {
                "email_type": "indusind_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1234.56"),
                "currency": "INR",
                "card_mask": None,
                "counterparty": "Payment received",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 18),
            },
        ),
        (
            "indusind",
            "indusind/cc_refund.txt",
            {
                "email_type": "indusind_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("1234"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SampleMerchant BENGALURU IND",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 27),
            },
        ),
        # IndusInd generic account inbound credit (a refund). The "Ref-"
        # clause is descriptive narration (the refund source), stored as
        # counterparty; reference_number stays None so a descriptive string
        # cannot collide downstream as a fake reference.
        (
            "indusind",
            "indusind/account_credit.txt",
            {
                "email_type": "indusind_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("1234.56"),
                "currency": "INR",
                "account_mask": "**0000",
                "counterparty": "Refund Frm SampleSource Payments",
                "reference_number": None,
                "balance": Decimal("2345.67"),
                "transaction_date": None,
            },
        ),
        (
            "icici",
            "icici/account_imps_debit.txt",
            {
                "email_type": "icici_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("10000.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "Acct XX001",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 2),
            },
        ),
        (
            "icici",
            "icici/account_upi_debit.txt",
            {
                "email_type": "icici_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("14.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "Pune Metro",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 9),
            },
        ),
        # Dotted-payee variant — guards against a `[^.]+?` payee class that
        # would silently reject merchants like "A.B. Traders".
        (
            "icici",
            "icici/account_upi_debit_dotted_payee.txt",
            {
                "email_type": "icici_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("250.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "A.B. Traders",
                "reference_number": "000000000001",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 9),
            },
        ),
        (
            "icici",
            "icici/account_upi_credit_201.txt",
            {
                "email_type": "icici_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "SAMPLE CUSTOMER",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 28),
            },
        ),
        (
            "icici",
            "icici/account_mandate_debit.txt",
            {
                "email_type": "icici_account_mandate_debit_alert",
                "direction": "debit",
                "amount": Decimal("1234.56"),
                "currency": "INR",
                "account_mask": None,
                "counterparty": "SAMPLE FUND MANAGER",
                "reference_number": "000000000000",
                "channel": "emandate",
                "transaction_date": datetime.date(2026, 7, 18),
            },
        ),
        (
            "icici",
            "icici/cc_spend.txt",
            {
                "email_type": "icici_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1604.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "ONYX BAR",
                "balance": Decimal("9999999.99"),
                "transaction_date": datetime.date(2026, 5, 1),
            },
        ),
        (
            "onecard",
            "onecard/cc_charge_bill_cleared.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("49.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SampleSubs Monthly",
            },
        ),
        (
            "onecard",
            "onecard/cc_charge_spent.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "QuickGroceries Marketplace",
            },
        ),
        (
            "onecard",
            "onecard/cc_charge_paid_usd.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("42.50"),
                "currency": "USD",
                "card_mask": "XX0000",
                "counterparty": "OffshoreVendor Pte. Ltd.",
            },
        ),
        (
            "onecard",
            "onecard/cc_charge_transfer.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234.60"),
                "currency": "INR",
                "card_mask": "xxXX0000",
                "counterparty": "Paypal *samplestore",
                "channel": "card",
            },
        ),
        (
            "onecard",
            "onecard/cc_payment_received_10000.txt",
            {
                "email_type": "onecard_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("10000.00"),
                "currency": "INR",
                "transaction_date": datetime.date(2026, 4, 29),
            },
        ),
        (
            "onecard",
            "onecard/cc_payment_received_1050.txt",
            {
                "email_type": "onecard_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1050.00"),
                "currency": "INR",
                "transaction_date": datetime.date(2026, 4, 28),
            },
        ),
        (
            "onecard",
            "onecard/cc_payment_received_1799.txt",
            {
                "email_type": "onecard_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1799.94"),
                "currency": "INR",
                "transaction_date": datetime.date(2026, 4, 25),
            },
        ),
        # HDFC CC spend with a multi-word merchant — guards against an
        # `\S+` merchant class that would silently reject names like
        # "URBAN BISTRO" by capturing only the first word.
        (
            "hdfc",
            "hdfc/cc_spend_multiword_merchant.txt",
            {
                "email_type": "hdfc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "URBAN BISTRO",
                "transaction_date": datetime.date(2026, 5, 16),
                "transaction_time": datetime.time(15, 55, 55),
                "channel": "card",
            },
        ),
        (
            "hdfc",
            "hdfc/cc_payment_received_uppercase.txt",
            {
                "email_type": "hdfc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "0000",
                "transaction_date": datetime.date(2026, 5, 17),
            },
        ),
        # Mixed-case "Payment of ... was credited" variant with no reference
        # number (distinct from the "Online Payment ... vide Ref#" shape).
        (
            "hdfc",
            "hdfc/cc_payment_received_220.txt",
            {
                "email_type": "hdfc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("100"),
                "currency": "INR",
                "card_mask": "0000",
                "reference_number": None,
                "transaction_date": datetime.date(2026, 5, 28),
            },
        ),
        (
            "hdfc",
            "hdfc/account_credit_alert.txt",
            {
                "email_type": "hdfc_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "CUSTOMER NAME-XXXXXXXXXX0000 - REMITTER NAME",
                "channel": "imps",
                "balance": Decimal("200.00"),
                "transaction_date": datetime.date(2026, 5, 16),
            },
        ),
        # NEFT inbound credit: same "Update! ... deposited ..." template as the
        # FT- variant above, but the transfer tag is "for NEFT Cr-<route>-
        # <remitter>-<beneficiary>-<UTR>". Counterparty is the remitter.
        (
            "hdfc",
            "hdfc/account_neft_credit.txt",
            {
                "email_type": "hdfc_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "Sample Remitter Inc",
                "channel": "neft",
                "balance": Decimal("200.00"),
                "transaction_date": datetime.date(2026, 6, 29),
            },
        ),
        # Hyphenated remitter name must stay intact in the counterparty (the
        # greedy remitter capture leaves the single-segment beneficiary and UTR
        # pinned to the right).
        (
            "hdfc",
            "hdfc/account_neft_credit_hyphenated.txt",
            {
                "email_type": "hdfc_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "State-Bank Remitter",
                "channel": "neft",
                "reference_number": "SAMPLEH00000000000",
                "balance": Decimal("200.00"),
                "transaction_date": datetime.date(2026, 6, 29),
            },
        ),
        (
            "hdfc",
            "hdfc/account_upi_debit.txt",
            {
                "email_type": "hdfc_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "0000",
                "counterparty": "CUSTOMER NAME",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 17),
            },
        ),
        (
            "hdfc",
            "hdfc/cc_smartpay_bbps.txt",
            {
                "email_type": "hdfc_cc_smartpay_bbps_alert",
                "direction": "debit",
                "amount": Decimal("100"),
                "currency": "INR",
                "card_mask": "0000",
                "reference_number": "00000",
                "counterparty": "SpayBBPS 00000",
                "channel": "card",
            },
        ),
        (
            "icici",
            "icici/cc_spend_variant2.txt",
            {
                "email_type": "icici_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT",
                "balance": Decimal("200.00"),
                "transaction_date": datetime.date(2026, 5, 16),
            },
        ),
        # ICICI CC bill-payment received (money credited to the card via BBPS).
        # Mirrors the axis/idfc cc_payment_received convention: direction=credit,
        # card_mask + date, no counterparty/balance.
        (
            "icici",
            "icici/cc_payment_received.txt",
            {
                "email_type": "icici_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "transaction_date": datetime.date(2026, 5, 21),
            },
        ),
        # ICICI CC bill-payment received, second template: "INR" amount,
        # "Credit Card Account" with a first-digit mask, no payment rail,
        # and ".Thank you." glued to the date.
        (
            "icici",
            "icici/cc_payment_received_1507.txt",
            {
                "email_type": "icici_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1234.00"),
                "currency": "INR",
                "card_mask": "4xxx0000",
                "transaction_date": datetime.date(2026, 9, 6),
            },
        ),
        # HSBC credit-card spend: lowercase "xxxxx####" card mask, "used at"
        # merchant, "for INR", DD/MM/YY date, and "Limit Rs" available credit
        # limit stored in balance (the trailing "Due Rs" outstanding is dropped).
        (
            "hsbc",
            "hsbc/cc_spend.txt",
            {
                "email_type": "hsbc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "xxxxx0000",
                "counterparty": "SampleMerchant Store",
                "balance": Decimal("99999.99"),
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 1),
            },
        ),
        # HSBC spend, August 2026 template: "Credit Card xx####" mask, a space
        # after the date, and "Avl limit INR ...; due INR ..." instead of
        # "Limit Rs ... Due Rs ...". Same fields, same email_type.
        (
            "hsbc",
            "hsbc/cc_spend_variant2.txt",
            {
                "email_type": "hsbc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "xx0000",
                "counterparty": "SampleMerchant Store",
                "balance": Decimal("99999.99"),
                "channel": "card",
                "transaction_date": datetime.date(2026, 8, 1),
            },
        ),
        # HSBC foreign spend: the amount is in the purchase currency; the
        # limit stays INR.
        (
            "hsbc",
            "hsbc/cc_spend_foreign.txt",
            {
                "email_type": "hsbc_cc_transaction_alert",
                "amount": Decimal("100.00"),
                "currency": "EUR",
                "counterparty": "SampleMerchant Store",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 9, 1),
            },
        ),
        # HSBC credit-card payment received: "we have received a payment of
        # INR ... for credit card ending ####" with a bare-digit card mask and
        # a DD-MON-YY date. Mirrors the equitas cc_payment convention:
        # direction=credit, counterparty="Payment received", channel="card".
        (
            "hsbc",
            "hsbc/cc_payment_received.txt",
            {
                "email_type": "hsbc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("15000.00"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "Payment received",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 2),
            },
        ),
        (
            "hsbc",
            "hsbc/cc_payment_posted.txt",
            {
                "email_type": "hsbc_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("15000.50"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "Payment received",
                "channel": "card",
                "transaction_date": datetime.date(2026, 12, 2),
            },
        ),
        # SBI Card spend alerts from SMS 889/890 share one shape: amount first,
        # a bare last-four mask, merchant, and DD/MM/YY date.
        (
            "sbi",
            "sbi/cc_spend_889.txt",
            {
                "email_type": "sbi_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("123.45"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "SAMPLE MART",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 19),
            },
        ),
        (
            "sbi",
            "sbi/cc_spend_890.txt",
            {
                "email_type": "sbi_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("678.90"),
                "currency": "INR",
                "card_mask": "0001",
                "counterparty": "SAMPLE STORE",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 20),
            },
        ),
        # SBI debit-card spend. The body carries a reference number, card mask,
        # merchant, in-body date and time, and the updated available balance.
        (
            "sbi",
            "sbi/dc_transaction.txt",
            {
                "email_type": "sbi_dc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "X0000",
                "counterparty": "SAMPLE MART",
                "reference_number": "000000000000",
                "balance": Decimal("200.00"),
                "channel": "card",
                "transaction_date": datetime.date(2026, 8, 19),
                "transaction_time": datetime.time(13, 35, 48),
            },
        ),
        # SBI Card bill-payment processed: no card mask, no date (received_at
        # fallback asserted separately), alphanumeric ref, constant counterparty.
        (
            "sbi",
            "sbi/cc_payment_received.txt",
            {
                "email_type": "sbi_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "counterparty": "Payment received",
                "reference_number": "ABC00DE0FG0HIJ",
                "channel": "card",
            },
        ),
        # A BBPS payment gets no later SMS, so its notice is the ledger event.
        (
            "sbi",
            "sbi/cc_payment_bbps.txt",
            {
                "email_type": "sbi_bbps_cc_payment_alert",
                "ledger_role": "primary",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "counterparty": "Payment received",
                "balance": Decimal("99999.99"),
                "channel": "card",
                "transaction_date": None,
            },
        ),
        # SBI Card bill-payment first notice. The later "successfully
        # processed" SMS with the ref is the ledger event.
        (
            "sbi",
            "sbi/cc_payment_provisional.txt",
            {
                "email_type": "sbi_cc_payment_provisional_alert",
                "ledger_role": "provisional",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "counterparty": "Payment received",
                "balance": Decimal("99999.99"),
                "channel": "card",
                "transaction_date": None,
            },
        ),
        (
            "sbi",
            "sbi/cc_cashback.txt",
            {
                "email_type": "sbi_cc_cashback_alert",
                "direction": "credit",
                "amount": Decimal("1234"),
                "currency": "INR",
                "counterparty": "Cashback",
                "channel": "card",
                "transaction_date": None,
            },
        ),
        (
            "axis",
            "axis/cc_cashback.txt",
            {
                "email_type": "axis_cc_cashback_alert",
                "direction": "credit",
                "amount": Decimal("1234"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "Cashback",
                "channel": "card",
                "transaction_date": None,
            },
        ),
        # BOBCARD One reversal: no card mask; the body date is the original
        # purchase date, so transaction_date is None without received_at.
        (
            "onecard",
            "onecard/cc_reversal.txt",
            {
                "email_type": "onecard_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("123.00"),
                "currency": "INR",
                "counterparty": "SampleShop In",
                "channel": "card",
                "transaction_date": None,
            },
        ),
        # SBI Card reversal/cashback credit. The body date is the original
        # purchase date, so transaction_date is None without received_at.
        (
            "sbi",
            "sbi/cc_reversal.txt",
            {
                "email_type": "sbi_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("12345"),
                "currency": "INR",
                "card_mask": "xxxx0000",
                "counterparty": "SAMPLE SHOP PRIV https://www.s IND",
                "channel": "card",
                "transaction_date": None,
            },
        ),
        # IDFC merchant debit: "for <merchant> transaction." with a DD-Mon-YYYY
        # date + 24-hour time and no balance trailer.
        (
            "idfc",
            "idfc/account_merchant_debit.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "SamplePay Private Limited",
                "transaction_date": datetime.date(2026, 8, 5),
                "transaction_time": datetime.time(13, 34),
            },
        ),
        (
            "idfc",
            "idfc/account_card_repayment.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("5000.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "card_mask": None,
                "counterparty": "IDFC FIRST Bank Credit Card XX1111",
                "balance": Decimal("9999.99"),
                "transaction_date": datetime.date(2026, 11, 8),
            },
        ),
        (
            "sbi",
            "sbi/account_credit.txt",
            {
                "email_type": "sbi_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("12345"),
                "currency": "INR",
                "account_mask": "X0000",
                "counterparty": "Sample Name",
                "reference_number": "123456789012",
                "transaction_date": datetime.date(2026, 7, 28),
            },
        ),
        (
            "sbi",
            "sbi/account_imps_credit.txt",
            {
                "email_type": "sbi_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XXXXXXXX0000",
                "counterparty": "Mr Sample Name",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 1, 1),
            },
        ),
        (
            "sbi",
            "sbi/account_neft_credit.txt",
            {
                "email_type": "sbi_account_neft_credit_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "account_mask": "XX0000",
                "counterparty": "Mr. SAMPLE NAME",
                "reference_number": "SAMP0000X0000000",
                "channel": "neft",
                "transaction_date": datetime.date(2026, 1, 1),
            },
        ),
        (
            "sbi",
            "sbi/account_upi_debit.txt",
            {
                "email_type": "sbi_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "X0000",
                "counterparty": "Sample Name",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 1, 1),
            },
        ),
        (
            "slice",
            "slice/cc_spend.txt",
            {
                "email_type": "slice_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100"),
                "currency": "INR",
                "card_mask": "xx0000",
                "counterparty": "SampleMerchant",
                "reference_number": "000000000000",
                "channel": "card",
                "transaction_date": datetime.date(2026, 5, 12),
            },
        ),
        # slice CC manual repayment received (autopay paused/off). No mask,
        # no date, no ref; counterparty is the constant "Bill repayment".
        (
            "slice",
            "slice/cc_repayment_received.txt",
            {
                "email_type": "slice_cc_repayment_received_alert",
                "direction": "credit",
                "amount": Decimal("3750"),
                "currency": "INR",
                "counterparty": "Bill repayment",
                "channel": "card",
            },
        ),
        # slice CC refund (credit back to the card). Merchant in "from ...",
        # a four-x card mask (xxxx0000, distinct from the spend shape's
        # xx0000), no in-body date, no reference.
        (
            "slice",
            "slice/cc_refund.txt",
            {
                "email_type": "slice_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("500"),
                "currency": "INR",
                "card_mask": "xxxx0000",
                "counterparty": "SampleMerchant",
                "channel": "card",
            },
        ),
        # slice account IMPS credit (distinct from the UPI credit shape:
        # "via IMPS" not "via UPI"). Amount arrives without decimals; the
        # balance uses Indian digit grouping.
        (
            "slice",
            "slice/account_imps_credit.txt",
            {
                "email_type": "slice_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("45000"),
                "currency": "INR",
                "account_mask": "xx0000",
                "counterparty": "SENDER NAME",
                "reference_number": "000000000000",
                "channel": "imps",
                "balance": Decimal("123456.78"),
                "transaction_date": datetime.date(2026, 6, 11),
            },
        ),
        (
            "slice",
            "slice/account_rtgs_credit.txt",
            {
                "email_type": "slice_account_rtgs_credit_alert",
                "direction": "credit",
                "amount": Decimal("12345"),
                "currency": "INR",
                "account_mask": "xx0000",
                "counterparty": "CUSTOMER NAME",
                "reference_number": "SAMPLE00000000000000000",
                "channel": "rtgs",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 7, 18),
            },
        ),
        # Axis CC POS/online spend (distinct from the payment-received credit):
        # in-body "DD-MM-YY HH:MM:SS IST" stamp; the "Avl Limit" credit limit
        # is stored in `balance`.
        (
            "axis",
            "axis/cc_spend.txt",
            {
                "email_type": "axis_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("123.45"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SampleMerchant Store",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 5, 2),
                "transaction_time": datetime.time(19, 53, 18),
                "channel": "card",
            },
        ),
        # Axis CC transaction reversal — "Txn reversal of INR ... at MERCHANT
        # was successful." credits the card back; shares the spend shape's
        # in-body IST stamp and "Avl Limit" line (stored in `balance`).
        (
            "axis",
            "axis/cc_reversal.txt",
            {
                "email_type": "axis_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("2499"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLESHOP IN",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 5, 2),
                "transaction_time": datetime.time(19, 53, 18),
                "channel": "card",
            },
        ),
        (
            "axis",
            "axis/account_upi_debit.txt",
            {
                "email_type": "axis_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("726.00"),
                "currency": "INR",
                "account_mask": "XX1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 5),
                "transaction_time": datetime.time(10, 19, 49),
            },
        ),
        (
            "axis",
            "axis/account_upi_credit.txt",
            {
                "email_type": "axis_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("1500.00"),
                "currency": "INR",
                "account_mask": "XX1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 8, 30),
                "transaction_time": datetime.time(20, 20, 52),
            },
        ),
        # HDFC credit-card-on-UPI spend — same `hdfc_cc_transaction_alert`
        # event as the POS spend, distinguished by channel="upi"; carries the
        # payee VPA + UPI ref. The "On DD-MM" date has no year/time, so date
        # falls back to received_at (asserted separately; None without it).
        (
            "hdfc",
            "hdfc/cc_upi_spend.txt",
            {
                "email_type": "hdfc_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "sample.vpa@hdfcbank",
                "reference_number": "000000000000",
                "channel": "upi",
            },
        ),
        (
            "hdfc",
            "hdfc/account_imps_sent.txt",
            {
                "email_type": "hdfc_account_imps_outward_alert",
                "direction": "debit",
                "amount": Decimal("123456.78"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "Acct xxxxxxxxxx0000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 12),
            },
        ),
        (
            "hdfc",
            "hdfc/account_imps_outward_174.txt",
            {
                "email_type": "hdfc_account_imps_outward_alert",
                "direction": "debit",
                "amount": Decimal("100000.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "Acct xxxxxxxxxx0000",
                "reference_number": "000000000001",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 26),
            },
        ),
        (
            "hdfc",
            "hdfc/account_imps_outward_199.txt",
            {
                "email_type": "hdfc_account_imps_outward_alert",
                "direction": "debit",
                "amount": Decimal("123456.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "Acct xxxxxxxxxx0000",
                "reference_number": "000000000002",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 28),
            },
        ),
        (
            "idfc",
            "idfc/account_imps_credit.txt",
            {
                "email_type": "idfc_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("50000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXXX000",
                "counterparty": "Mobile XXXXXXXXX000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 2),
            },
        ),
        (
            "idfc",
            "idfc/account_imps_credit_175.txt",
            {
                "email_type": "idfc_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("100000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXXX000",
                "counterparty": "Mobile XXXXXXXXX000",
                "reference_number": "000000000001",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 26),
            },
        ),
        (
            "idfc",
            "idfc/account_imps_credit_200.txt",
            {
                "email_type": "idfc_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("123456.00"),
                "currency": "INR",
                "account_mask": "XXXXXXXX000",
                "counterparty": "Mobile XXXXXXXXX000",
                "reference_number": "000000000002",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 5, 28),
            },
        ),
        (
            "idfc",
            "idfc/account_debit_with_balance.txt",
            {
                "email_type": "idfc_account_balance_debit_alert",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "currency": "INR",
                "account_mask": "XXXXX000",
                "balance": Decimal("0.00"),
                "transaction_date": datetime.date(2026, 5, 16),
                "transaction_time": datetime.time(9, 30),
            },
        ),
        (
            "idfc",
            "idfc/account_credit_with_balance.txt",
            {
                "email_type": "idfc_account_balance_credit_alert",
                "direction": "credit",
                "amount": Decimal("1234.00"),
                "currency": "INR",
                "account_mask": "XXXXX000",
                "balance": Decimal("999999.99"),
                "transaction_date": datetime.date(2026, 5, 16),
                "transaction_time": datetime.time(9, 30),
            },
        ),
        (
            "idfc",
            "idfc/account_balance_credit_182.txt",
            {
                "email_type": "idfc_account_balance_credit_alert",
                "direction": "credit",
                "amount": Decimal("20000.00"),
                "currency": "INR",
                "account_mask": "XXXXX000001",
                "balance": Decimal("123456.00"),
                "transaction_date": datetime.date(2026, 5, 26),
                "transaction_time": datetime.time(15, 35),
            },
        ),
        (
            "indusind",
            "indusind/account_dc_purchase.txt",
            {
                "email_type": "indusind_account_dc_purchase_alert",
                "direction": "debit",
                "amount": Decimal("2345.00"),
                "currency": "INR",
                "account_mask": "000***000000",
                "balance": Decimal("12345.67"),
                "channel": "card",
            },
        ),
        (
            "indusind",
            "indusind/account_dc_purchase_170.txt",
            {
                "email_type": "indusind_account_dc_purchase_alert",
                "direction": "debit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "account_mask": "000***000000",
                "balance": Decimal("0.00"),
                "channel": "card",
            },
        ),
        # Jupiter Edge CC spend: ₹-prefixed amount, ISO-8601 timestamp with an
        # embedded +05:30 (IST) offset, and no card mask in the template.
        (
            "jupiter",
            "jupiter/cc_spend_227.txt",
            {
                "email_type": "jupiter_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "card_mask": None,
                "counterparty": "SampleMerchant Bengaluru kaIN",
                "channel": "card",
                "transaction_date": datetime.date(2026, 5, 29),
                "transaction_time": datetime.time(17, 55, 25, 123456),
            },
        ),
        # Kotak debit card spend. The body gives a date and a balance but no
        # time, so the parser takes the time from received_at.
        (
            "kotak",
            "kotak/dc_spend_990.txt",
            {
                "email_type": "kotak_dc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234.56"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 16),
                "transaction_time": None,
            },
        ),
        (
            "kotak",
            "kotak/dc_spend_991.txt",
            {
                "email_type": "kotak_dc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("2500.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "TESTCO",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 27),
                "transaction_time": None,
            },
        ),
        # Kotak UPI debit, long wording ("Kotak Bank A/c", numeric date,
        # "UPI Ref").
        (
            "kotak",
            "kotak/account_upi_debit.txt",
            {
                "email_type": "kotak_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("500.00"),
                "currency": "INR",
                "account_mask": "X0000",
                "counterparty": "SampleCo Services Ind",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 10),
                "transaction_time": None,
            },
        ),
        # Kotak UPI debit, short wording (bare mask, month-name date,
        # "UPI ref no."). Same email_type as the long wording.
        (
            "kotak",
            "kotak/account_upi_debit_short.txt",
            {
                "email_type": "kotak_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("9.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "SampleRide",
                "reference_number": "000000000001",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 8),
            },
        ),
        # HDFC NEFT debit, "NEFT transaction" wording. The bank also sends
        # "NEFT txn"; both are one email_type.
        (
            "hdfc",
            "hdfc/account_neft_debit_transaction_wording.txt",
            {
                "email_type": "hdfc_account_neft_debit_alert",
                "direction": "debit",
                "amount": Decimal("99999.99"),
                "currency": "INR",
                "account_mask": "XX0000",
                "channel": "neft",
            },
        ),
        # ICICI CC merchant refund. The merchant leads the body. The
        # "Revised total due" is the new outstanding, not a balance.
        (
            "icici",
            "icici/cc_refund.txt",
            {
                "email_type": "icici_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("2.00"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT AI",
                "channel": "card",
                "transaction_date": datetime.date(2026, 9, 6),
            },
        ),
        (
            "icici",
            "icici/cc_refund_your_card.txt",
            {
                "email_type": "icici_cc_refund_alert",
                "direction": "credit",
                "amount": Decimal("2.00"),
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT AI",
                "transaction_date": datetime.date(2026, 10, 1),
            },
        ),
        (
            "icici",
            "icici/cc_reversal.txt",
            {
                "email_type": "icici_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("123.45"),
                "currency": "INR",
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT SYST",
                "balance": Decimal("999999.99"),
                "channel": "card",
                "transaction_date": datetime.date(2026, 12, 12),
                "transaction_time": datetime.time(18, 12, 17),
            },
        ),
        # slice CC foreign spend: the card bills INR, so the ledger amount
        # is INR. The foreign charge goes to raw_description, which a
        # separate test checks. This wording carries no UPI reference.
        (
            "slice",
            "slice/cc_spend_foreign.txt",
            {
                "email_type": "slice_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "card_mask": "xx0000",
                "counterparty": "SAMPLEVENDOR, INC NEW YORK US",
                "reference_number": None,
                "channel": "card",
                "transaction_date": datetime.date(2026, 9, 7),
            },
        ),
        # OneCard foreign charge with the bare "xxXX0000" mask (no
        # "ending in"). USD stays USD, as in the "ending in" variant.
        (
            "onecard",
            "onecard/cc_charge_paid_usd_bare_mask.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("42.50"),
                "currency": "USD",
                "card_mask": "xxXX0000",
                "counterparty": "SampleCloud",
                "channel": "card",
            },
        ),
        # IDFC monthly savings interest. Its own email_type, because
        # interest is income and not a transfer.
        (
            "idfc",
            "idfc/account_interest_credit.txt",
            {
                "email_type": "idfc_account_interest_credit_alert",
                "direction": "credit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "balance": Decimal("999999.99"),
                "channel": "interest",
                "transaction_date": datetime.date(2026, 8, 31),
            },
        ),
        # Newer interest alerts write the date as DD-MM-YYYY.
        (
            "idfc",
            "idfc/account_interest_credit_dash_date.txt",
            {
                "email_type": "idfc_account_interest_credit_alert",
                "direction": "credit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "balance": Decimal("99999.99"),
                "channel": "interest",
                "transaction_date": datetime.date(2026, 11, 30),
            },
        ),
        # Jupiter Edge CC payment messages do not contain a date or card mask.
        # A separate test checks the received_at value.
        (
            "jupiter",
            "jupiter/cc_payment_received_963.txt",
            {
                "email_type": "jupiter_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("123.45"),
                "currency": "INR",
                "card_mask": None,
                "counterparty": "Payment received",
                "channel": "card",
                "transaction_date": None,
                "transaction_time": None,
            },
        ),
        (
            "jupiter",
            "jupiter/cc_payment_received_964.txt",
            {
                "email_type": "jupiter_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("678.90"),
                "currency": "INR",
                "card_mask": None,
                "counterparty": "Payment received",
                "channel": "card",
                "transaction_date": None,
                "transaction_time": None,
            },
        ),
        # HDFC debit-card transaction reversal: money returned to the DC, so
        # direction is credit. "By PAYZAPP0000000" is the reversing
        # merchant/acquirer; the colon-separated datetime is the reversal time.
        (
            "hdfc",
            "hdfc/dc_reversal.txt",
            {
                "email_type": "hdfc_dc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("2"),
                "currency": "INR",
                "card_mask": "xx0000",
                "counterparty": "PAYZAPP0000000",
                "channel": "card",
                "transaction_date": datetime.date(2026, 6, 1),
                "transaction_time": datetime.time(13, 21, 20),
            },
        ),
        # HDFC credit-card transaction reversal: same "Transaction Reversed!On"
        # template as the DC reversal but on the CREDIT card, so it emits the
        # CC-specific email_type. Money returns to the CC → direction credit.
        (
            "hdfc",
            "hdfc/cc_reversal.txt",
            {
                "email_type": "hdfc_cc_reversal_alert",
                "direction": "credit",
                "amount": Decimal("2"),
                "currency": "INR",
                "card_mask": "xx0000",
                "counterparty": "PAYZAPP0000000",
                "channel": "card",
                "transaction_date": datetime.date(2026, 7, 6),
                "transaction_time": datetime.time(17, 23, 32),
            },
        ),
        # IDFC outward IMPS debit phrased as "a/c ending <digits> ... debited
        # ... and a/c ending <digits> credited (IMPS Ref no ...)". The source
        # masks use "ending <digits>" (no XX prefix); destination account is the
        # counterparty.
        (
            "idfc",
            "idfc/account_imps_outward.txt",
            {
                "email_type": "idfc_account_imps_outward_alert",
                "direction": "debit",
                "amount": Decimal("15000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXXX000",
                "counterparty": "Acct XXXXXXXXX000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 6, 1),
            },
        ),
        # ICICI account IMPS credit: "ICICI Bank Account XX### is credited with
        # Rs ... by Account linked to mobile number XXXXX####. IMPS Ref. no. ...".
        # Distinct from the UPI credit shape ("Dear Customer, Acct ... UPI:...").
        (
            "icici",
            "icici/account_imps_credit.txt",
            {
                "email_type": "icici_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("15000.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "Mobile XXXXX00000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 6, 1),
            },
        ),
        # ICICI account "debited Rs. ... Info<X>.Avl Bal" outward debit. The
        # Info descriptor is the channel/narration; "RTGS*<ref>" yields channel
        # rtgs + a reference. The trailing "To dispute call..." boilerplate must
        # never leak into counterparty/reference.
        (
            "icici",
            "icici/account_debit_info_rtgs.txt",
            {
                "email_type": "icici_account_debit_info_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "RTGS*ICICR000",
                "reference_number": "ICICR000",
                "channel": "rtgs",
                "balance": Decimal("0.00"),
                "transaction_date": datetime.date(2026, 6, 11),
            },
        ),
        # "TRF TO FD no." is a transfer into a fixed deposit — counterparty is
        # labeled "ICICI FD" so the categorizer reads it as an investment. It
        # carries no ref token, so reference_number stays None (must not scrape
        # boilerplate as a ref).
        (
            "icici",
            "icici/account_debit_info_trf_fd.txt",
            {
                "email_type": "icici_account_debit_info_alert",
                "direction": "debit",
                "amount": Decimal("23456.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "ICICI FD",
                "reference_number": None,
                "channel": None,
                "balance": Decimal("32109.00"),
                "transaction_date": datetime.date(2026, 6, 11),
            },
        ),
        # ICICI account "credited:Rs. ... Info <Y>. Available Balance is Rs. Z"
        # inward credit. "BIL*INFT*<ref>*" → channel imps (INFT) + ref.
        (
            "icici",
            "icici/account_credit_info_bil_inft.txt",
            {
                "email_type": "icici_account_credit_info_alert",
                "direction": "credit",
                "amount": Decimal("54321.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "BIL*INFT*FFF0000000*",
                "reference_number": "FFF0000000",
                "channel": "imps",
                "balance": Decimal("54321.00"),
                "transaction_date": datetime.date(2026, 6, 11),
            },
        ),
        # For NEFT text, use the sender name after the reference as counterparty.
        (
            "icici",
            "icici/account_credit_info_neft.txt",
            {
                "email_type": "icici_account_credit_info_alert",
                "direction": "credit",
                "amount": Decimal("12345.67"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "CUSTOMER NAME",
                "reference_number": "HDFCH00000000000",
                "channel": "neft",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 7, 27),
            },
        ),
        # Same credit shape with "RTGS-<ref>-" → channel rtgs + ref.
        (
            "icici",
            "icici/account_credit_info_rtgs.txt",
            {
                "email_type": "icici_account_credit_info_alert",
                "direction": "credit",
                "amount": Decimal("23456.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "RTGS-HDFCR00000000000000000-",
                "reference_number": "HDFCR00000000000000000",
                "channel": "rtgs",
                "balance": Decimal("34000.00"),
                "transaction_date": datetime.date(2026, 6, 11),
            },
        ),
        # "CAM*<machine id>*CA" is a cash-machine deposit. The machine id is
        # not a reference.
        (
            "icici",
            "icici/account_credit_info_cam.txt",
            {
                "email_type": "icici_account_credit_info_alert",
                "direction": "credit",
                "amount": Decimal("11111.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "CAM*00000ABC*CA",
                "reference_number": None,
                "channel": "cash_deposit",
                "balance": Decimal("22222.00"),
                "transaction_date": datetime.date(2026, 1, 1),
            },
        ),
        # HDFC savings-to-PPF/SSY transfer debit; no in-body date, so
        # transaction_date is None without received_at.
        (
            "hdfc",
            "hdfc/account_transfer_ppf.txt",
            {
                "email_type": "hdfc_account_transfer_debit_alert",
                "direction": "debit",
                "amount": Decimal("100000.00"),
                "currency": "INR",
                "counterparty": "PPF/SSY A/c XX0000",
                "channel": "online",
                "transaction_date": None,
            },
        ),
        # IDFC RTGS outward debit.
        (
            "idfc",
            "idfc/account_rtgs_debit.txt",
            {
                "email_type": "idfc_account_rtgs_debit_alert",
                "direction": "debit",
                "amount": Decimal("200000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "SAMPLE NAME",
                "reference_number": "IDFBR60000000000000000",
                "balance": Decimal("99999.99"),
                "channel": "rtgs",
                "transaction_date": datetime.date(2026, 6, 5),
            },
        ),
        # IDFC NEFT outward debit: same "has been debited by Rs. ... New bal:"
        # frame as RTGS, discriminated by the "Info: NEFT/ <utr>/<name>" clause.
        (
            "idfc",
            "idfc/account_neft_debit.txt",
            {
                "email_type": "idfc_account_neft_debit_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "BENEFICIARY NAME",
                "reference_number": "IDFB0000X0000000",
                "balance": Decimal("1234.56"),
                "channel": "neft",
                "transaction_date": datetime.date(2026, 6, 5),
            },
        ),
        # IDFC NEFT beneficiary-received confirmation: a confirmation that a NEFT
        # the user *initiated* reached the beneficiary. Direction=debit (money
        # left the user); no account mask and no balance in this template. It
        # completes the NEFT debit and opens no row.
        (
            "idfc",
            "idfc/account_neft_beneficiary_credit.txt",
            {
                "email_type": "idfc_account_neft_beneficiary_credit_alert",
                "ledger_role": "completion",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": None,
                "counterparty": "BENEFICIARY NAME",
                "reference_number": "IDFB0000X0000000",
                "channel": "neft",
                "transaction_date": None,
            },
        ),
        # The HDFC NEFT debit message does not contain a beneficiary, reference,
        # balance, or date.
        (
            "hdfc",
            "hdfc/account_neft_debit.txt",
            {
                "email_type": "hdfc_account_neft_debit_alert",
                "direction": "debit",
                "amount": Decimal("12345.67"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": None,
                "reference_number": None,
                "channel": "neft",
                "transaction_date": None,
                "transaction_time": None,
            },
        ),
        (
            "hdfc",
            "hdfc/account_upi_transfer_debit.txt",
            {
                "email_type": "hdfc_account_upi_transfer_debit_alert",
                "direction": "debit",
                "amount": Decimal("1.00"),
                "currency": "INR",
                "account_mask": "*1234",
                "counterparty": "a/c **5678",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 7),
            },
        ),
        # HDFC net-banking payee transfer debit. The bank names no rail, so the
        # channel is "online". The SMS carries no payee, reference, balance, or
        # in-body date.
        (
            "hdfc",
            "hdfc/account_online_transfer_debit.txt",
            {
                "email_type": "hdfc_account_online_transfer_debit_alert",
                "direction": "debit",
                "amount": Decimal("12345.67"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": None,
                "reference_number": None,
                "channel": "online",
                "transaction_date": None,
                "transaction_time": None,
            },
        ),
        # HDFC RTGS "initiated" outward debit. This "initiated" leg is the only
        # one parsed; the "RTGS Money Deposited~..." confirmation twin is
        # recognized and skipped. It names the source account (kept for
        # attribution) but no payee, reference, balance, or in-body date.
        (
            "hdfc",
            "hdfc/account_rtgs_debit.txt",
            {
                "email_type": "hdfc_account_rtgs_debit_alert",
                "direction": "debit",
                "amount": Decimal("123456"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": None,
                "reference_number": None,
                "channel": "rtgs",
                "transaction_date": None,
            },
        ),
        # Same outward RTGS debit worded "RTGS transaction initiated:" (the full
        # word) rather than "txn". Both wordings share one shape and email_type.
        # HDFC changed the wording between real transfers (June "txn", August
        # "transaction"), so both must parse.
        (
            "hdfc",
            "hdfc/account_rtgs_debit_transaction.txt",
            {
                "email_type": "hdfc_account_rtgs_debit_alert",
                "direction": "debit",
                "amount": Decimal("123456.78"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": None,
                "reference_number": None,
                "channel": "rtgs",
                "transaction_date": None,
            },
        ),
        # HDFC outward RTGS settlement leg ("RTGS Money Deposited~..."). Carries
        # the UTR, beneficiary, and exact in-body date+time; no source account
        # mask (the dashboard fuses this UTR onto the initiated debit row).
        (
            "hdfc",
            "hdfc/account_rtgs_deposited.txt",
            {
                "email_type": "hdfc_account_rtgs_deposited_alert",
                "direction": "debit",
                "amount": Decimal("200000.00"),
                "currency": "INR",
                "account_mask": None,
                "counterparty": "SAMPLE NAME",
                "reference_number": "HDFCR00000000000000000",
                "channel": "rtgs",
                "transaction_date": datetime.date(2026, 8, 21),
                "transaction_time": datetime.time(1, 6, 23),
            },
        ),
        # ICICI outward NEFT debit whose Info truncates the UTR to "IN00". That
        # token is under six chars, so the parser does not scrape it as a
        # reference; it stays the counterparty and reference_number is None. The
        # completion leg later supplies the full UTR. This guards the assumption
        # the fusion relies on.
        (
            "icici",
            "icici/account_debit_info_neft_truncated.txt",
            {
                "email_type": "icici_account_debit_info_alert",
                "direction": "debit",
                "amount": Decimal("2000.00"),
                "currency": "INR",
                "account_mask": "XX000",
                "counterparty": "BIL*NEFT*IN00",
                "reference_number": None,
                "channel": "neft",
                "balance": Decimal("99999.99"),
                "transaction_date": datetime.date(2026, 8, 21),
            },
        ),
        # ICICI outward-NEFT completion: the settlement confirmation carrying the
        # FULL UTR (the account-debit alert truncates it). direction=debit,
        # channel=neft, no source account; the dashboard fuses this UTR onto the
        # unique prior ICICI NEFT debit.
        (
            "icici",
            "icici/account_neft_completion.txt",
            {
                "email_type": "icici_account_neft_completion_alert",
                "direction": "debit",
                "amount": Decimal("2500.00"),
                "currency": "INR",
                "account_mask": None,
                "counterparty": None,
                "reference_number": "IN00000000000000",
                "channel": "neft",
                "transaction_date": datetime.date(2026, 8, 21),
                "transaction_time": datetime.time(15, 2, 16),
            },
        ),
        (
            "icici",
            "icici/account_credit_from_payer.txt",
            {
                "email_type": "icici_account_credit_from_payer_alert",
                "direction": "credit",
                "amount": Decimal("7000.00"),
                "currency": "INR",
                "account_mask": "1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "transaction_date": datetime.date(2026, 8, 19),
                "transaction_time": datetime.time(12, 0, 27),
            },
        ),
        # IDFC inbound NEFT credit: the credit counterpart of the outward NEFT
        # debit, using the same "credited with Rs. ... Info: NEFT/<utr>/<name>.
        # New bal:" frame as the RTGS credit but with the NEFT rail token.
        (
            "idfc",
            "idfc/account_neft_credit.txt",
            {
                "email_type": "idfc_account_neft_credit_alert",
                "direction": "credit",
                "amount": Decimal("2500.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "SAMPLE NAME",
                "reference_number": "IN00000000000000",
                "balance": Decimal("99999.99"),
                "channel": "neft",
                "transaction_date": datetime.date(2026, 8, 21),
            },
        ),
        # IDFC inbound RTGS credit: the "credited with Rs. ... Info: RTGS/
        # <ref>/<name>" frame is the credit counterpart of the outward RTGS
        # debit. Remitter name is the counterparty; the RTGS reference and the
        # new balance are carried.
        (
            "idfc",
            "idfc/account_rtgs_credit.txt",
            {
                "email_type": "idfc_account_rtgs_credit_alert",
                "direction": "credit",
                "amount": Decimal("200000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "SAMPLE NAME",
                "reference_number": "HDFCR00000000000000000",
                "balance": Decimal("99999.99"),
                "channel": "rtgs",
                "transaction_date": datetime.date(2026, 8, 21),
            },
        ),
        # The remitting bank can add "FOR <account number>" after the name. It
        # is a remark, not part of the remitter name.
        (
            "idfc",
            "idfc/account_rtgs_credit_remark.txt",
            {
                "email_type": "idfc_account_rtgs_credit_alert",
                "direction": "credit",
                "amount": Decimal("150000.00"),
                "currency": "INR",
                "account_mask": "XXXXXXX0000",
                "counterparty": "SAMPLE NAME",
                "reference_number": "YESBR00000000000000000",
                "balance": Decimal("99999.99"),
                "channel": "rtgs",
                "transaction_date": datetime.date(2026, 12, 1),
            },
        ),
        # Revolut wallet UPI credit: a payment into the prepaid wallet. No
        # account mask (payment-received alert). The payer is the counterparty;
        # the new balance and the body time are carried.
        (
            "revolut",
            "revolut/upi_credit.txt",
            {
                "email_type": "revolut_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("1234.50"),
                "currency": "INR",
                "counterparty": "Sample Payer",
                "balance": Decimal("5678.90"),
                "channel": "upi",
                "transaction_date": datetime.date(2026, 5, 15),
                "transaction_time": datetime.time(15, 30),
            },
        ),
        # Revolut wallet debit: money left the prepaid wallet. No payee and no
        # channel are named, so counterparty and channel stay unset. The
        # balance is a bare integer (₹0), and the body time is carried.
        (
            "revolut",
            "revolut/debit.txt",
            {
                "email_type": "revolut_debit_alert",
                "direction": "debit",
                "amount": Decimal("2500.00"),
                "currency": "INR",
                "counterparty": None,
                "channel": None,
                "balance": Decimal("0"),
                "transaction_date": datetime.date(2026, 8, 24),
                "transaction_time": datetime.time(14, 13),
            },
        ),
        (
            "uboi",
            "uboi/account_mob_bk_debit.txt",
            {
                "email_type": "uboi_account_mob_bk_debit_alert",
                "direction": "debit",
                "amount": Decimal("151.00"),
                "currency": "INR",
                "account_mask": "*0000",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "balance": Decimal("7138.46"),
                "transaction_date": datetime.date(2026, 8, 25),
                "transaction_time": datetime.time(9, 50, 1),
            },
        ),
        (
            "uboi",
            "uboi/account_mob_bk_credit.txt",
            {
                "email_type": "uboi_account_mob_bk_credit_alert",
                "direction": "credit",
                "amount": Decimal("60.00"),
                "currency": "INR",
                "account_mask": "*0000",
                "reference_number": "000000000000",
                "balance": Decimal("4364.46"),
                "transaction_date": datetime.date(2026, 8, 28),
                "transaction_time": datetime.time(11, 9, 48),
            },
        ),
        (
            "uboi",
            "uboi/account_imps_credit.txt",
            {
                "email_type": "uboi_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("1500.00"),
                "currency": "INR",
                "account_mask": "*0000",
                "reference_number": "000000000000",
                "channel": "imps",
                "balance": Decimal("2198.72"),
                "transaction_date": datetime.date(2026, 9, 11),
                "transaction_time": datetime.time(12, 4, 11),
            },
        ),
        (
            "uboi",
            "uboi/account_branch_credit.txt",
            {
                "email_type": "uboi_account_branch_credit_alert",
                "direction": "credit",
                "amount": Decimal("1500.00"),
                "currency": "INR",
                "account_mask": "*0000",
                "channel": "branch",
                "balance": Decimal("3523.40"),
                "transaction_date": datetime.date(2026, 9, 8),
                "transaction_time": datetime.time(12, 51, 28),
            },
        ),
        (
            "canara",
            "canara/account_upi_debit.txt",
            {
                "email_type": "canara_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("7.00"),
                "currency": "INR",
                "account_mask": "XXXX0000",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("8018.54"),
                "transaction_date": datetime.date(2026, 9, 13),
            },
        ),
        (
            "canara",
            "canara/account_upi_credit.txt",
            {
                "email_type": "canara_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("1250.00"),
                "currency": "INR",
                "account_mask": "XXXX0000",
                "counterparty": "Mr RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("3775.74"),
                "transaction_date": datetime.date(2026, 9, 13),
            },
        ),
        (
            "canara",
            "canara/account_txn_declined.txt",
            {
                "email_type": "canara_account_txn_declined_alert",
                "direction": "declined",
                "amount": Decimal("637.70"),
                "currency": "INR",
                "account_mask": "XX1234",
                "counterparty": "ACME STORE",
                "transaction_date": datetime.date(2026, 8, 18),
                "transaction_time": datetime.time(14, 16, 16),
            },
        ),
        (
            "bob",
            "bob/account_upi_credit.txt",
            {
                "email_type": "bob_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("15179.00"),
                "currency": "INR",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 8, 19),
                "transaction_time": datetime.time(14, 10, 8),
            },
        ),
        (
            "bob",
            "bob/account_upi_credit_with_balance.txt",
            {
                "email_type": "bob_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("50000.00"),
                "currency": "INR",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("80509.13"),
                "transaction_date": datetime.date(2026, 9, 3),
                "transaction_time": datetime.time(10, 47, 14),
            },
        ),
        (
            "bob",
            "bob/cc_spend.txt",
            {
                "email_type": "bob_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "card_mask": "0000",
                "counterparty": "Samplestore",
                "channel": "card",
                "balance": Decimal("99000.00"),
                "transaction_date": datetime.date(2026, 9, 30),
            },
        ),
        # BOBCARD UPI spend: the "Upi-" rail prefix is not part of the payee.
        (
            "bob",
            "bob/cc_spend_upi.txt",
            {
                "email_type": "bob_cc_transaction_alert",
                "counterparty": "sample Store",
                "channel": "upi",
            },
        ),
        (
            "bob",
            "bob/cc_payment_received.txt",
            {
                "email_type": "bob_cc_payment_received_alert",
                "direction": "credit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "card_mask": "0000",
                "transaction_date": datetime.date(2026, 12, 1),
            },
        ),
        (
            "bob",
            "bob/account_upi_debit.txt",
            {
                "email_type": "bob_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("230.00"),
                "currency": "INR",
                "account_mask": "XXXXXX1234",
                "counterparty": "example@okbank",
                "reference_number": "000000000000",
                "channel": "upi",
                "balance": Decimal("618.85"),
                "transaction_date": datetime.date(2026, 9, 6),
            },
        ),
        (
            "indian_bank",
            "indian_bank/account_debit.txt",
            {
                "email_type": "indian_bank_account_debit_alert",
                "direction": "debit",
                "amount": Decimal("1000.00"),
                "currency": "INR",
                "account_mask": "*0000",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": None,
                "balance": Decimal("415919.25"),
                "transaction_date": datetime.date(2026, 9, 14),
            },
        ),
        (
            "indian_bank",
            "indian_bank/account_imps_credit.txt",
            {
                "email_type": "indian_bank_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("200.00"),
                "currency": "INR",
                "account_mask": "XXXX0000",
                "counterparty": "Mobile 9XXXXXX00000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 9, 6),
            },
        ),
        (
            "indian_bank",
            "indian_bank/account_credit.txt",
            {
                "email_type": "indian_bank_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("2000.00"),
                "currency": "INR",
                "account_mask": "*1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "balance": Decimal("2154.17"),
                "transaction_date": datetime.date(2026, 9, 13),
            },
        ),
        (
            "indian_bank",
            "indian_bank/account_upi_credit.txt",
            {
                "email_type": "indian_bank_account_credit_alert",
                "direction": "credit",
                "amount": Decimal("109.00"),
                "currency": "INR",
                "account_mask": "*1234",
                "counterparty": "example@okbank",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 14),
            },
        ),
        (
            "kotak",
            "kotak/account_upi_debit_variant.txt",
            {
                "email_type": "kotak_account_upi_debit_alert",
                "direction": "debit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XX1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 3),
            },
        ),
        (
            "kotak",
            "kotak/account_upi_credit.txt",
            {
                "email_type": "kotak_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("50.00"),
                "currency": "INR",
                "account_mask": "1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 8, 19),
            },
        ),
        (
            "kotak",
            "kotak/account_upi_credit_variant.txt",
            {
                "email_type": "kotak_account_upi_credit_alert",
                "direction": "credit",
                "amount": Decimal("100.00"),
                "currency": "INR",
                "account_mask": "XX1234",
                "counterparty": "RAHUL SHARMA",
                "reference_number": "000000000000",
                "channel": "upi",
                "transaction_date": datetime.date(2026, 9, 3),
            },
        ),
        (
            "kotak",
            "kotak/account_imps_credit.txt",
            {
                "email_type": "kotak_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("3001.00"),
                "currency": "INR",
                "account_mask": "x1234",
                "counterparty": "Mobile x000",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 9, 14),
            },
        ),
        (
            "yesbank",
            "yesbank/account_cheque_deposit.txt",
            {
                "email_type": "yesbank_account_cheque_deposit_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "XX0000",
                "counterparty": "CHQ DEP SAMPLEBANK 14-OCT-26 SAMPLE BRANCH CUSTOMER NAME",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 10, 15),
                "transaction_time": datetime.time(10, 20, 30),
                "channel": "cheque",
                "reference_number": None,
            },
        ),
        # Yes Bank RTGS debit: the only SMS for an outgoing transfer. It names
        # the reference number, the beneficiary mask, and the event date and
        # time, but no source account mask.
        (
            "yesbank",
            "yesbank/account_rtgs_debit.txt",
            {
                "email_type": "yesbank_account_rtgs_debit_alert",
                "ledger_role": "primary",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": None,
                "counterparty": None,
                "reference_number": "YESBR9999010100000000",
                "channel": "rtgs",
                "transaction_date": datetime.date(2026, 8, 21),
                "transaction_time": datetime.time(10, 20, 30),
            },
        ),
        (
            "yesbank",
            "yesbank/account_neft_credit.txt",
            {
                "email_type": "yesbank_account_neft_credit_alert",
                "ledger_role": "primary",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "currency": "INR",
                "account_mask": "X0000",
                "counterparty": "Mr. SAMPLE NAME",
                "reference_number": "SAMP0000000000",
                "channel": "neft",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 1, 1),
                "transaction_time": datetime.time(10, 20),
            },
        ),
        (
            "idfc",
            "idfc/debit_card_spend.txt",
            {
                "email_type": "idfc_account_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234.00"),
                "account_mask": None,
                "card_mask": None,
                "counterparty": "SAMPLE MERCHANT",
                "channel": "card",
                "balance": Decimal("9999.99"),
                "transaction_date": datetime.date(2026, 11, 13),
            },
        ),
        (
            "axis",
            "axis/cc_spend_inline.txt",
            {
                "email_type": "axis_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("1234"),
                "card_mask": "XX0000",
                "counterparty": "SAMPLE MERCHANT",
                "channel": "card",
                "balance": Decimal("99999"),
                "transaction_date": datetime.date(2026, 11, 16),
                "transaction_time": datetime.time(1, 17, 2),
            },
        ),
        (
            "slice",
            "slice/account_transfer_debit.txt",
            {
                "email_type": "slice_account_transfer_debit_alert",
                "direction": "debit",
                "amount": Decimal("1234.56"),
                "account_mask": "xx0000",
                "counterparty": "slice",
                "reference_number": "600000000000",
                "channel": None,
                "transaction_date": datetime.date(2026, 11, 12),
            },
        ),
        (
            "yesbank",
            "yesbank/account_imps_credit.txt",
            {
                "email_type": "yesbank_account_imps_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "account_mask": "X0000",
                "counterparty": "Mr SAMPLE NAME",
                "reference_number": "600000000000",
                "channel": "imps",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 1, 1),
                "transaction_time": datetime.time(10, 20),
            },
        ),
        (
            "yesbank",
            "yesbank/account_imps_debit.txt",
            {
                "email_type": "yesbank_account_imps_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "account_mask": "X0000",
                "counterparty": "Mr SAMPLE NAME",
                "reference_number": "600000000000",
                "channel": "imps",
                "balance": Decimal("23456.78"),
                "transaction_date": datetime.date(2026, 1, 1),
                "transaction_time": datetime.time(10, 20),
            },
        ),
        (
            "yesbank",
            "yesbank/account_imps_ref_credit.txt",
            {
                "email_type": "yesbank_account_imps_ref_alert",
                "direction": "credit",
                "amount": Decimal("12345.00"),
                "account_mask": "XXXXXXXX0000",
                "counterparty": None,
                "reference_number": "600000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 1, 1),
                "transaction_time": None,
            },
        ),
        (
            "yesbank",
            "yesbank/account_imps_ref_debit.txt",
            {
                "email_type": "yesbank_account_imps_ref_alert",
                "direction": "debit",
                "amount": Decimal("12345.00"),
                "account_mask": "XXXXXXXX0000",
                "counterparty": None,
                "reference_number": "600000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 1, 1),
                "transaction_time": None,
            },
        ),
        (
            "onecard",
            "onecard/cc_charge_spent_at.txt",
            {
                "email_type": "onecard_cc_transaction_alert",
                "direction": "debit",
                "amount": Decimal("123.00"),
                "currency": "INR",
                "card_mask": "xxXX0000",
                "counterparty": "SampleFoods",
            },
        ),
        (
            "icici",
            "icici/account_imps_credit_from_acct.txt",
            {
                "email_type": "icici_account_imps_credit_alert",
                "direction": "credit",
                "amount": Decimal("1.00"),
                "account_mask": "XX000",
                "counterparty": "Acct XX999",
                "reference_number": "000000000000",
                "channel": "imps",
                "transaction_date": datetime.date(2026, 11, 5),
            },
        ),
    ],
)
def test_parses_real_sms(bank, fixture, expected) -> None:
    body = _read(fixture)
    result = parse_sms(bank, body)
    _assert_matches(result, expected)


def test_revolut_debit_identifies_by_none() -> None:
    """The debit alert names no counterparty, card, or reference, so it must
    tell the consumer it identifies by none, not the default counterparty."""
    result = parse_sms("revolut", _read("revolut/debit.txt"))
    assert result.identifies_by == "none"


@pytest.mark.parametrize("fixture", ["cc_payment_received", "cc_payment_posted"])
def test_hsbc_cc_payment_identifies_by_card_mask(fixture: str) -> None:
    result = parse_sms("hsbc", _read(f"hsbc/{fixture}.txt"))
    assert result.identifies_by == "card_mask"


def test_jupiter_cc_payment_uses_received_at_for_datetime_fallback() -> None:
    body = _read("jupiter/cc_payment_received_963.txt")
    # 21:45 UTC on 2026-07-26 is 03:15 IST on 2026-07-27.
    received = datetime.datetime(2026, 7, 26, 21, 45, tzinfo=datetime.UTC)
    result = parse_sms("jupiter", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 7, 27)
    assert result.transaction.transaction_time == datetime.time(3, 15)


@pytest.mark.parametrize(
    ("bank", "fixture", "identifies_by", "card_mask"),
    [
        ("sbi", "sbi/cc_payment_received.txt", "none", None),
        ("sbi", "sbi/cc_reversal.txt", "counterparty", "xxxx0000"),
        ("sbi", "sbi/cc_payment_provisional.txt", "none", None),
        ("sbi", "sbi/cc_payment_bbps.txt", "none", None),
        ("sbi", "sbi/cc_cashback.txt", "none", None),
        ("axis", "axis/cc_cashback.txt", "none", "XX0000"),
        ("onecard", "onecard/cc_reversal.txt", "counterparty", None),
        ("idfc", "idfc/cc_excess_refund.txt", "counterparty", "XXXXXXXXXXXX0000"),
    ],
)
def test_cc_credit_uses_received_at_for_date_fallback(
    bank: str, fixture: str, identifies_by: str, card_mask: str | None
) -> None:
    body = _read(fixture)
    # 21:45 UTC on 2026-08-13 is 03:15 IST on 2026-08-14.
    received = datetime.datetime(2026, 8, 13, 21, 45, tzinfo=datetime.UTC)
    result = parse_sms(bank, body, received_at=received)
    assert result.event_time_source == "message_arrival"
    assert result.identifies_by == identifies_by
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 8, 14)
    assert result.transaction.card_mask == card_mask


def test_sbi_dc_and_cc_spends_stay_distinct() -> None:
    """The debit-card and credit-card spend shapes must not shadow each
    other. Each parser claims only its own wording."""
    dc = parse_sms("sbi", _read("sbi/dc_transaction.txt"))
    assert dc.email_type == "sbi_dc_transaction_alert"
    cc = parse_sms("sbi", _read("sbi/cc_spend_889.txt"))
    assert cc.email_type == "sbi_cc_transaction_alert"


def test_sbi_account_credit_shapes_stay_distinct() -> None:
    """The two inbound-credit shapes must not shadow each other. Each
    parser claims only its own wording."""
    transfer = parse_sms("sbi", _read("sbi/account_credit.txt"))
    assert transfer.email_type == "sbi_account_credit_alert"
    imps = parse_sms("sbi", _read("sbi/account_imps_credit.txt"))
    assert imps.email_type == "sbi_account_imps_credit_alert"


@pytest.mark.parametrize(
    "fixture",
    [
        "sbi/cc_reversal.txt",
        "sbi/cc_payment_provisional.txt",
        "sbi/account_neft_credit.txt",
    ],
)
def test_sbi_truncated_credit_raises_parse_error(fixture: str) -> None:
    """A body cut short at the end must not parse. A cut can drop a year
    digit or the last digits of an amount and still leave a match."""
    body = _read(fixture).rstrip()[:-2]
    with pytest.raises(ParseError):
        parse_sms("sbi", body)


def test_indusind_cc_payment_is_primary_and_accepts_optional_period() -> None:
    body = _read("indusind/cc_payment_received.txt").rstrip() + "."
    result = parse_sms("indusind", body)
    assert result.email_type == "indusind_cc_payment_received_alert"
    assert result.ledger_role == "primary"
    assert result.transaction is not None
    assert result.transaction.direction == "credit"


@pytest.mark.parametrize(
    "bank, fixture",
    [
        ("onecard", "onecard/negative/limit_update.txt"),
        ("onecard", "onecard/negative/statement_ready.txt"),
        ("onecard", "onecard/negative/intl_payments_enabled.txt"),
        ("bob", "bob/negative/statement_generated.txt"),
        ("bob", "bob/negative/statement_link.txt"),
        ("equitas", "equitas/negative/payment_due.txt"),
        ("equitas", "equitas/negative/statement_generated.txt"),
        ("equitas", "equitas/negative/mobile_login_failed.txt"),
        ("idfc", "idfc/negative/asba_blocked.txt"),
        ("idfc", "idfc/negative/asba_unblocked.txt"),
        ("sbi", "sbi/negative/annual_fee_reversal_notice.txt"),
    ],
)
def test_real_negative_fixtures_raise_parse_error(bank, fixture) -> None:
    body = _read(fixture)
    with pytest.raises(ParseError):
        parse_sms(bank, body)


@pytest.mark.parametrize(
    ("fixture", "stub"),
    [
        ("idfc/negative/asba_blocked.txt", "idfc_asba_notice_stub"),
        ("idfc/negative/asba_unblocked.txt", "idfc_asba_notice_stub"),
        ("idfc/negative/cc_spend_zero_amount.txt", "idfc_cc_zero_amount_stub"),
        (
            "idfc/negative/cc_excess_refund_request.txt",
            "idfc_cc_excess_refund_request_stub",
        ),
    ],
)
def test_idfc_no_money_notices_are_recognized_stubs(fixture, stub) -> None:
    """A notice that moves no money must carry the recognized-stub marker so
    the downstream pipeline dispositions it as skipped, not failed."""
    body = _read(fixture)
    with pytest.raises(ParseError) as excinfo:
        parse_sms("idfc", body)
    assert f"{stub}: ParserStubError" in str(excinfo.value)


@pytest.mark.parametrize(
    ("fixture", "source"),
    [
        ("account_imps_ref_credit", "message_arrival"),
        ("account_imps_credit", "body"),
    ],
)
def test_yesbank_imps_time_source(fixture: str, source: str) -> None:
    """The reference-only IMPS SMS has no time, so it declares its arrival
    time. The consumer then gives it the narrow arrival window."""
    result = parse_sms("yesbank", _read(f"yesbank/{fixture}.txt"))
    assert result.event_time_source == source


@pytest.mark.parametrize(
    ("fixture", "source"),
    [
        ("account_imps_debit", "body"),
        ("account_neft_credit", "message_arrival"),
    ],
)
def test_indusind_account_time_source_follows_the_shape(
    fixture: str, source: str
) -> None:
    """One IndusInd class parses both shapes. The IMPS shape has a body date,
    and the narration credit takes the time from received_at."""
    received = datetime.datetime(2026, 8, 13, 21, 45, 37, tzinfo=datetime.UTC)
    result = parse_sms(
        "indusind", _read(f"indusind/{fixture}.txt"), received_at=received
    )
    assert result.event_time_source == source


_PARSED_FIXTURES = [
    path.relative_to(FIXTURES_DIR).as_posix()
    for path in sorted(FIXTURES_DIR.rglob("*.txt"))
    if "negative" not in path.parts
]


@pytest.mark.parametrize("fixture", _PARSED_FIXTURES)
def test_time_source_matches_where_the_parser_takes_the_time(fixture: str) -> None:
    """A parser that takes the time from ``received_at`` must declare
    ``message_arrival``. A parser that takes the time from the body must
    declare ``body``. The arrival time has a seconds value that no fixture
    body holds."""
    received = datetime.datetime(2026, 8, 13, 21, 45, 37, tzinfo=datetime.UTC)
    arrival_time = datetime.time(3, 15, 37)
    bank = fixture.split("/", 1)[0]

    result = parse_sms(bank, _read(fixture), received_at=received)

    txn_time = result.transaction.transaction_time if result.transaction else None
    if txn_time == arrival_time:
        assert result.event_time_source == "message_arrival"
    elif txn_time is not None:
        assert result.event_time_source == "body"


@pytest.mark.parametrize(
    "fixture",
    [
        "limited_transfer",
        "payee_limit_added",
        "payee_added",
        "login_failed",
        "online_registered",
        "security_qa_set",
        "debit_card_token",
        "credit_card_activate",
        "estatement",
        "account_operational",
        "account_opened",
        "nominee_updated",
    ],
)
def test_yesbank_service_sms_are_recognized_stubs(fixture) -> None:
    """A Yes Bank service SMS carries the stub marker, so the consumer
    skips it instead of failing it."""
    body = _read(f"yesbank/negative/{fixture}.txt")
    with pytest.raises(ParseError) as excinfo:
        parse_sms("yesbank", body)
    assert "yesbank_service_info_stub: ParserStubError" in str(excinfo.value)


def test_slice_fd_notice_is_a_recognized_stub() -> None:
    """A fixed deposit notice moves no money between tracked accounts, so
    the consumer skips it instead of failing it."""
    with pytest.raises(ParseError) as excinfo:
        parse_sms("slice", _read("slice/negative/fd_created.txt"))
    assert "slice_service_info_stub: ParserStubError" in str(excinfo.value)


def test_hdfc_rtgs_deposited_is_a_completion_leg() -> None:
    """The RTGS settlement leg carries the UTR for an event a prior submission
    alert already recorded. It declares ledger_role='completion' so the
    consumer fuses the reference onto that row and opens no row of its own."""
    result = parse_sms("hdfc", _read("hdfc/account_rtgs_deposited.txt"))
    assert result.ledger_role == "completion"
    assert result.transaction is not None
    assert result.transaction.reference_number == "HDFCR00000000000000000"


def test_icici_neft_completion_is_a_completion_leg() -> None:
    """The ICICI outward-NEFT confirmation carries the full UTR the account-debit
    alert truncated. It declares ledger_role='completion' so the consumer stamps
    the UTR onto the prior ICICI NEFT debit and opens no row of its own."""
    result = parse_sms("icici", _read("icici/account_neft_completion.txt"))
    assert result.ledger_role == "completion"
    assert result.transaction is not None
    assert result.transaction.reference_number == "IN00000000000000"
    assert result.transaction.direction == "debit"


def test_hdfc_neft_debit_uses_received_at_for_datetime() -> None:
    body = _read("hdfc/account_neft_debit.txt")
    # 19:33 UTC on 2026-07-26 is 01:03 IST on 2026-07-27.
    received = datetime.datetime(2026, 7, 26, 19, 33, tzinfo=datetime.UTC)
    result = parse_sms("hdfc", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 7, 27)
    assert result.transaction.transaction_time == datetime.time(1, 3)


def test_hdfc_online_transfer_debit_uses_received_at_for_datetime() -> None:
    body = _read("hdfc/account_online_transfer_debit.txt")
    # 19:33 UTC on 2026-07-26 is 01:03 IST on 2026-07-27.
    received = datetime.datetime(2026, 7, 26, 19, 33, tzinfo=datetime.UTC)
    result = parse_sms("hdfc", body, received_at=received)
    assert result.event_time_source == "message_arrival"
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 7, 27)
    assert result.transaction.transaction_time == datetime.time(1, 3)


def test_hdfc_online_transfer_debit_does_not_shadow_neft() -> None:
    """The "Money Transfer" shape and the "NEFT txn" shape stay distinct.

    Each parser must claim only its own wording."""
    online = parse_sms("hdfc", _read("hdfc/account_online_transfer_debit.txt"))
    assert online.email_type == "hdfc_account_online_transfer_debit_alert"
    assert online.transaction is not None
    assert online.transaction.channel == "online"
    neft = parse_sms("hdfc", _read("hdfc/account_neft_debit.txt"))
    assert neft.email_type == "hdfc_account_neft_debit_alert"


def test_hdfc_rtgs_initiated_omits_balance_and_reference() -> None:
    """The RTGS "initiated" alert carries neither a balance nor a reference
    number, and no payee; all must stay None rather than be fabricated. It
    does name the source account, which the confirmation twin omits."""
    body = _read("hdfc/account_rtgs_debit.txt")
    result = parse_sms("hdfc", body)
    assert result.transaction is not None
    assert result.transaction.balance is None
    assert result.transaction.reference_number is None
    assert result.transaction.counterparty is None
    assert result.transaction.account_mask == "XX0000"


def test_hdfc_rtgs_initiated_uses_received_at_for_date_fallback() -> None:
    """The RTGS "initiated" body carries no date; received_at (UTC→IST)
    fills transaction_date/time, like the bank's other dateless shapes."""
    body = _read("hdfc/account_rtgs_debit.txt")
    # 2026-06-13 21:30 UTC == 2026-06-14 03:00 IST
    received = datetime.datetime(2026, 6, 13, 21, 30, tzinfo=datetime.UTC)
    result = parse_sms("hdfc", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 6, 14)
    assert result.transaction.transaction_time == datetime.time(3, 0)


def test_indusind_uses_received_at_for_date_fallback() -> None:
    """IndusInd body has no date; received_at (UTC→IST) fills transaction_date/time."""
    body = _read("indusind/account_upi_credit.txt")
    # 2026-04-30 21:30 UTC == 2026-05-01 03:00 IST
    received = datetime.datetime(2026, 4, 30, 21, 30, tzinfo=datetime.UTC)
    result = parse_sms("indusind", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 5, 1)
    assert result.transaction.transaction_time == datetime.time(3, 0)


def test_indusind_no_received_at_leaves_date_none() -> None:
    """Without received_at, transaction_date/time stay None — never fabricated."""
    body = _read("indusind/account_upi_credit.txt")
    result = parse_sms("indusind", body)
    assert result.transaction is not None
    assert result.transaction.transaction_date is None
    assert result.transaction.transaction_time is None


def test_hdfc_account_transfer_uses_received_at_for_date_fallback() -> None:
    """HDFC PPF/SSY transfer SMS carries no date; received_at (UTC→IST) fills it."""
    body = _read("hdfc/account_transfer_ppf.txt")
    # 2026-06-05 21:30 UTC == 2026-06-06 03:00 IST
    received = datetime.datetime(2026, 6, 5, 21, 30, tzinfo=datetime.UTC)
    result = parse_sms("hdfc", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 6, 6)
    assert result.transaction.transaction_time == datetime.time(3, 0)


def test_onecard_charge_uses_received_at_for_date_fallback() -> None:
    """OneCard charge bodies carry no date; received_at (UTC→IST) fills it."""
    body = _read("onecard/cc_charge_spent.txt")
    # 2026-04-13 21:30 UTC == 2026-04-14 03:00 IST
    received = datetime.datetime(2026, 4, 13, 21, 30, tzinfo=datetime.UTC)
    result = parse_sms("onecard", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 4, 14)
    assert result.transaction.transaction_time == datetime.time(3, 0)


def test_onecard_charge_no_received_at_leaves_date_none() -> None:
    body = _read("onecard/cc_charge_spent.txt")
    result = parse_sms("onecard", body)
    assert result.transaction is not None
    assert result.transaction.transaction_date is None
    assert result.transaction.transaction_time is None


def test_hdfc_cc_upi_uses_received_at_for_date_fallback() -> None:
    """The CC-on-UPI body's "On DD-MM" has no year/time; received_at
    (UTC->IST) fills transaction_date/time, like the bank's dateless shapes."""
    body = _read("hdfc/cc_upi_spend.txt")
    # 2026-05-23 12:01:32 UTC == 2026-05-23 17:31:32 IST
    received = datetime.datetime(2026, 5, 23, 12, 1, 32, tzinfo=datetime.UTC)
    result = parse_sms("hdfc", body, received_at=received)
    assert result.transaction is not None
    assert result.transaction.transaction_date == datetime.date(2026, 5, 23)
    assert result.transaction.transaction_time == datetime.time(17, 31, 32)


def test_hdfc_cc_upi_no_received_at_leaves_date_none() -> None:
    """Without received_at there is no date to anchor to; never fabricate."""
    body = _read("hdfc/cc_upi_spend.txt")
    result = parse_sms("hdfc", body)
    assert result.transaction is not None
    assert result.transaction.transaction_date is None
    assert result.transaction.transaction_time is None


def test_hdfc_refund_not_shadowed_by_cc_upi_pattern() -> None:
    """The CC-spend parser (which now also matches a UPI shape) runs before
    the refund parser; the existing refund fixture must still parse as a
    credit refund, not get mis-claimed as a UPI debit."""
    result = parse_sms("hdfc", _read("hdfc/cc_refund.txt"))
    assert result.email_type == "hdfc_cc_refund_alert"
    assert result.transaction is not None
    assert result.transaction.direction == "credit"


@pytest.mark.parametrize(
    "bank, body",
    [
        # HDFC OTP that mimics the spend body's surface form (amount, merchant,
        # card mask all present) but lacks the discriminating verb "Spent".
        (
            "hdfc",
            "OTP for your Rs.3000 transaction at PZCREDIT0000000 using HDFC "
            "Bank Card x0000 is 123456. Valid 5 mins. Do not share.",
        ),
        # HDFC promotional fluff with the bank name + card mask.
        (
            "hdfc",
            "Get 5% cashback on your next HDFC Card x0000 spend at any partner "
            "merchant. T&C apply.",
        ),
        # Truncated HDFC transaction missing date and balance.
        (
            "hdfc",
            "Spent Rs.3000 From HDFC Bank Card x0000",
        ),
        # Amount-first spend with a debit-card trailer ("SMS BLOCK DC"): the
        # amount-first CC pattern requires the "SMS BLOCK CC" trailer as its
        # credit-card discriminator, so this must not parse as a CC alert (no
        # amount-first DC template is known yet either).
        (
            "hdfc",
            "Rs.569 spent on HDFC Bank Card x0000 at RAZ*SampleFood on "
            "2026-07-12:17:00:56.Not U? To Block & Reissue Call "
            "18002586161/SMS BLOCK DC 0000 to 7308080808",
        ),
        # The parser requires the fraud report text in an HDFC NEFT debit.
        # This incomplete message must not match.
        (
            "hdfc",
            "Amt Deducted! Rs.100.00 from your HDFC Bank A/c XX0000 for NEFT "
            "txn via HDFC Bank Online Banking",
        ),
        # Equitas service-info SMS that is not a transaction.
        (
            "equitas",
            "Dear Customer, your Equitas CC XX0000 statement is now available. "
            "Login to view.",
        ),
        # HSBC spend truncated before the "Limit Rs" clause — the available-limit
        # clause is a mandatory truncation guard, so this must not parse.
        (
            "hsbc",
            "HSBC creditcard xxxxx0000 used at SampleMerchant Store for INR "
            "100.00 on 01/07/26.",
        ),
        # HSBC OTP surface form: card mask + amount present but no "used at" verb.
        (
            "hsbc",
            "HSBC creditcard xxxxx0000 OTP for INR 100.00 is 123456. Do not share.",
        ),
        # The parser must reject Jupiter payment OTP and pending notices.
        (
            "jupiter",
            "OTP 123456 is for your payment of Rs 100.00 for your Edge CSB Bank "
            "RuPay Credit Card. Do not share it.",
        ),
        # The parser requires the success text and the Jupiter app text.
        # These text items reject an incomplete payment message.
        (
            "jupiter",
            "Your payment of Rs 100.00 for your Edge CSB Bank RuPay Credit Card",
        ),
        # SBI OTP has the same amount and bare card mask but no canonical
        # "spent on your SBI Credit Card" transaction clause.
        (
            "sbi",
            "OTP 123456 is for Rs.100.00 on your SBI Credit Card ending 0000. "
            "Do not share it with anyone.",
        ),
        # The fraud-reporting trailer is the SBI shape's truncation guard.
        (
            "sbi",
            "Rs.100.00 spent on your SBI Credit Card ending 0000 at SAMPLE MART "
            "on 19/07/26.",
        ),
        # A generic ICICI mandate notice is not an executed debit; only the full
        # "successfully redeemed through RRN" template is transactional.
        (
            "icici",
            "Dear Customer, your account has been unblocked by INR 1,234.56 "
            "against a UPI one-time mandate - ICICI Bank.",
        ),
        # IndusInd statement reminders mention payments and amounts but are not
        # payment-received events.
        (
            "indusind",
            "Statement Alert: Amount Due on your IndusInd Bank Credit Card is "
            "INR 1,234.56. Payment to be made by 18/08/26.",
        ),
        # A truncated slice RTGS credit without its mandatory balance must fail.
        (
            "slice",
            "Rs. 12,345 has been credited to your A/c xx0000 from CUSTOMER NAME "
            "on 18-Jul-26 via RTGS (Ref ID: SAMPLE00000000000000000)",
        ),
        # HDFC "Money Deposited" frame with trailing text after "-HDFC Bank".
        # The completion parser is end-anchored, so a different outcome (e.g. a
        # returned transfer) must not be read as a settled debit.
        (
            "hdfc",
            "RTGS Money Deposited~INR 1.00~To SAMPLE NAME~Txn No: "
            "HDFCR00000000000000000~On 21-08-2026 at 01:06:23~-HDFC Bank "
            "TRANSFER FAILED; funds returned",
        ),
        # ICICI NEFT completion frame with trailing text after the time. The
        # end anchor rejects it, so a reversed/returned notice cannot be read as
        # a completion.
        (
            "icici",
            "ICICI BANK NEFT Transaction with reference number IN00000000000000 "
            "for Rs. 1.00 has been credited to the beneficiary account on "
            "21-08-2026 at 15:02:16 - later reversed",
        ),
        # BOB informational notices and upcoming mandates are not completed transactions.
        (
            "bob",
            "Your request to set UPI PIN on UPI app has failed. If it is not you kindly contact your bank on helpline no. 1800-5700 immediately -BOB",
        ),
        (
            "bob",
            "For upcoming mandate set for 2026-09-10 10:00:00 AM ,your A/C will be debited with 100.00 towards MERCHANT for the Autopay, RRN 123456789012 -BOB",
        ),
        (
            "bob",
            "We got a request for linking your account for UPI 1234. If its not you kindly contact your bank on helpline no. 1800-5700 immediately -BOB",
        ),
        # Yes Bank cheque deposit truncated before the closing balance period.
        (
            "yesbank",
            "INR 12,345.00 credited to A/c XX0000 towards CHQ DEP SAMPLEBANK "
            "14-OCT-26 SAMPLE BRANCH CUSTOMER NAME Value 15-OCT-2026 10:20:30 . "
            "Clear Bal is INR 23,456.78",
        ),
        # Yes Bank RTGS debit frame with trailing text after the time. The end
        # anchor rejects it, so a returned transfer cannot be read as a settled
        # debit.
        (
            "yesbank",
            "Your RTGS from YES BANK Ac with Ref No YESBR9999010100000000 of INR "
            "12,345.00 has been credited to beneficiary Ac XXXXXXX9999 on "
            "21-08-2026 at 10:20:30 - returned to remitter",
        ),
        # Yes Bank NEFT credit cut off inside the balance.
        (
            "yesbank",
            "INR 12,345.00 credited to YES BANK Ac X0000 on 01JAN26 10:20. "
            "NEFT:SAMP0000000000/From:Mr. SAMPLE NAME. Bal INR 23,456.",
        ),
        # BOBCARD spend cut off inside the card mask.
        (
            "onecard",
            "Tasty choice! Rs. 123.00 spent at SampleFoods on your BOBCARD One "
            "Credit Card xxXX0",
        ),
        # ICICI IMPS credit cut off inside the reference.
        (
            "icici",
            "Your ICICI Bank Acct XX000 is credited with Rs 1.00 on 05-Nov-26 by "
            "Acct XX999. IMPS Ref. no. 0",
        ),
        # Yes Bank NEFT credit cut off before the balance.
        (
            "yesbank",
            "INR 12,345.00 credited to YES BANK Ac X0000 on 01JAN26 10:20. "
            "NEFT:SAMP0000000000/From:Mr. SAMPLE NAME.",
        ),
    ],
)
def test_synthetic_adversarial_bodies_raise_parse_error(bank, body) -> None:
    with pytest.raises(ParseError):
        parse_sms(bank, body)


def test_hdfc_cc_payment_ledger_roles_by_template() -> None:
    """The ref-bearing settlement carries the ledger event; both no-ref
    "received" shapes are provisional pre-announcements of it. The role is
    assigned per template, not inferred from ref-presence at the consumer."""
    settlement = (
        "HDFC Bank Cardmember, Online Payment of Rs.100 vide Ref# 000ABCDE "
        "was credited to your card ending 0000 On 08/MAY/2026"
    )
    provisional_upper = (
        "DEAR HDFCBANK CARDMEMBER, PAYMENT OF Rs. 100.00 RECEIVED TOWARDS "
        "YOUR CREDIT CARD ENDING WITH 0000 ON 17-5-2026. YOUR AVAILABLE "
        "LIMIT IS RS. 200.00"
    )
    provisional_noref = (
        "HDFC Bank Cardmember, Payment of Rs.100 was credited to your card "
        "ending 0000 On 08/MAY/2026"
    )
    parsed_settlement = parse_sms("hdfc", settlement)
    parsed_upper = parse_sms("hdfc", provisional_upper)
    parsed_noref = parse_sms("hdfc", provisional_noref)
    assert parsed_settlement.ledger_role == "primary"
    assert parsed_upper.ledger_role == "provisional"
    assert parsed_noref.ledger_role == "provisional"
    # All three share one email_type; the ref rides on the settlement only.
    assert parsed_settlement.transaction is not None
    assert parsed_noref.transaction is not None
    assert parsed_settlement.transaction.reference_number == "000ABCDE"
    assert parsed_noref.transaction.reference_number is None
    # The uppercase provisional carries the available limit; capture it as
    # balance. The other two templates omit it.
    assert parsed_upper.transaction is not None
    assert parsed_upper.transaction.balance is not None
    assert parsed_upper.transaction.balance.amount == Decimal("200.00")
    assert parsed_settlement.transaction.balance is None
    assert parsed_noref.transaction.balance is None


def test_kotak_dc_spend_takes_the_time_from_received_at() -> None:
    """The body gives a date but no time. The bank sends this SMS at the
    moment of the transaction, so the time of receipt stands for the time of
    the event. The body date stays, because the bank states it."""
    body = (FIXTURES_DIR / "kotak" / "dc_spend_990.txt").read_text()
    result = parse_sms(
        "kotak",
        body,
        received_at=datetime.datetime(2026, 7, 16, 10, 24, 4, tzinfo=datetime.UTC),
    )
    txn = result.transaction
    assert txn is not None
    # 10:24:04 UTC is 15:54:04 IST.
    assert txn.transaction_time == datetime.time(15, 54, 4)
    assert txn.transaction_date == datetime.date(2026, 7, 16)


def test_kotak_dc_spend_keeps_the_balance() -> None:
    """Two spends of the same amount on one day differ only in the balance.
    The consumer needs it to tell them apart."""
    body = (FIXTURES_DIR / "kotak" / "dc_spend_990.txt").read_text()
    txn = parse_sms("kotak", body).transaction
    assert txn is not None
    assert txn.balance is not None
    assert txn.balance.amount == Decimal("9999.99")


def test_kotak_dc_spend_reads_a_merchant_of_several_words() -> None:
    """A merchant name can contain spaces. The capture must stop at ' on
    <date>' and not at the first space."""
    body = (
        "Rs.100.00 spent via Kotak Debit Card XX0000 at SAMPLE STORE CITY on "
        "16/07/2026. Avl bal Rs.1.00 Not you?Tap https://kotak.com/KBANKT/Fraud"
    )
    txn = parse_sms("kotak", body).transaction
    assert txn is not None
    assert txn.counterparty == "SAMPLE STORE CITY"


def test_kotak_rejects_a_body_without_the_fraud_text() -> None:
    """The fraud report text ends the message. Without it the body can be an
    OTP or a part of a message."""
    with pytest.raises(ParseError):
        parse_sms(
            "kotak",
            "Rs.100.00 spent via Kotak Debit Card XX0000 at SHOP on 16/07/2026.",
        )


def test_kotak_dc_spend_declares_that_the_time_comes_from_arrival() -> None:
    """The body gives no time, and the bank sends this SMS at the moment of
    the transaction. The consumer must know that, so it can give the row a
    smaller window when it looks for the matching message."""
    from bank_sms_parser.parsers.kotak import KotakDcTransactionAlertParser

    assert KotakDcTransactionAlertParser.event_time_source == "message_arrival"
    body = (FIXTURES_DIR / "kotak" / "dc_spend_990.txt").read_text()
    result = parse_sms(
        "kotak",
        body,
        received_at=datetime.datetime(2026, 7, 16, 10, 24, 4, tzinfo=datetime.UTC),
    )
    assert result.event_time_source == "message_arrival"


def test_kotak_processed_confirmation_carries_no_transaction() -> None:
    """The bare "processed successfully" SMS must open no ledger row.

    The body states no direction. A made-up direction would reach the
    consumer, which suppresses a notify-only role only for a credit. A
    made-up debit would thus pass that gate and put a phantom row in the
    ledger for a transfer that other messages already record.
    """
    parsed = parse_sms("kotak", _read("kotak/account_transaction_processed.txt"))
    assert parsed.email_type == "kotak_account_transaction_processed_alert"
    assert parsed.transaction is None


def test_kotak_processed_confirmation_still_recognizes_the_shape() -> None:
    """The parser must claim the shape, or it stays in the error queue."""
    parsed = parse_sms("kotak", _read("kotak/account_transaction_processed.txt"))
    assert parsed.bank == "kotak"


def test_kotak_processed_confirmation_rejects_another_shape() -> None:
    """The anchor must need the full "processed successfully" frame."""
    with pytest.raises(ParseError):
        parse_sms("kotak", "Your transaction for INR 10000.00 is pending.")


def test_kotak_upi_debit_takes_the_time_from_received_at() -> None:
    """The body gives a date but no time, so the time comes from arrival."""
    received = datetime.datetime(2026, 9, 10, 5, 0, 0, tzinfo=datetime.UTC)
    txn = parse_sms(
        "kotak",
        _read("kotak/account_upi_debit.txt"),
        received_at=received,
    ).transaction
    assert txn is not None
    # 05:00:00 UTC is 10:30:00 IST.
    assert txn.transaction_time == datetime.time(10, 30, 0)
    assert txn.transaction_date == datetime.date(2026, 9, 10)


def test_kotak_upi_debit_rejects_a_body_without_the_fraud_text() -> None:
    """The fraud text prevents a match with an OTP or a partial message."""
    with pytest.raises(ParseError):
        parse_sms(
            "kotak",
            "Sent Rs.500.00 from Kotak Bank A/c X0000 to SampleCo on 10-09-26.",
        )


def test_slice_foreign_spend_bills_inr_and_keeps_the_foreign_charge() -> None:
    """The card bills INR, so the ledger amount is INR.

    The foreign charge stays in raw_description, so the original amount
    survives for debugging.
    """
    txn = parse_sms("slice", _read("slice/cc_spend_foreign.txt")).transaction
    assert txn is not None
    assert txn.amount.amount == Decimal("1000.00")
    assert txn.amount.currency == "INR"
    assert txn.raw_description == "USD 12.00"


def test_hsbc_spend_does_not_read_a_merchant_word_as_a_currency() -> None:
    body = _read("hsbc/cc_spend_variant2.txt").replace(
        "SampleMerchant Store", "SHOP FOR THE 200 on 02/08/26. ROAD"
    )

    txn = parse_sms("hsbc", body).transaction

    assert txn.amount.currency == "INR"
    assert txn.amount.amount == Decimal("100.00")


def test_slice_inr_spend_keeps_its_upi_reference() -> None:
    """The INR wording carries a UPI reference; the foreign wording does not."""
    txn = parse_sms("slice", _read("slice/cc_spend.txt")).transaction
    assert txn is not None
    assert txn.reference_number is not None
    assert txn.raw_description is None


def test_icici_cc_refund_does_not_put_the_total_due_in_balance() -> None:
    """ "Revised total due" is the new outstanding, not an available balance."""
    txn = parse_sms("icici", _read("icici/cc_refund.txt")).transaction
    assert txn is not None
    assert txn.balance is None


def test_icici_cc_payment_received_accepts_both_mask_styles() -> None:
    """ "XX0000" and "Credit Card Account 4xxx0000" are one email_type."""
    for fixture, mask in (
        ("icici/cc_payment_received.txt", "XX0000"),
        ("icici/cc_payment_received_1507.txt", "4xxx0000"),
    ):
        parsed = parse_sms("icici", _read(fixture))
        assert parsed.email_type == "icici_cc_payment_received_alert"
        assert parsed.transaction is not None
        assert parsed.transaction.card_mask == mask


@pytest.mark.parametrize(
    "date_text, expected",
    [
        ("10-09-26", datetime.date(2026, 9, 10)),
        ("08-Sep-26", datetime.date(2026, 9, 8)),
        ("1-9-26", datetime.date(2026, 9, 1)),
        ("10/09/26", datetime.date(2026, 9, 10)),
    ],
)
def test_kotak_upi_debit_reads_every_known_date_style(
    date_text: str, expected: datetime.date
) -> None:
    """The bank writes the date several ways, so the parser accepts them all."""
    body = (
        f"Sent Rs.100.00 from XX0000 to SampleCo on {date_text}. "
        "UPI Ref 000000000000. Not you? Tap https://kotak.bank.in/KBANKT/Fraud"
    )
    txn = parse_sms("kotak", body).transaction
    assert txn is not None
    assert txn.transaction_date == expected


def test_icici_cc_refund_reads_a_merchant_holding_a_comma() -> None:
    """A real merchant name can hold a comma ("SAMPLEVENDOR, INC")."""
    body = (
        "SAMPLEVENDOR, INC refund of Rs 2.00 credited to ICICI Bank Credit "
        "Card XX0000 on 06-SEP-26. Revised total due Rs 99,999.00, minimum "
        "due Rs 4,999.00"
    )
    txn = parse_sms("icici", body).transaction
    assert txn is not None
    assert txn.counterparty == "SAMPLEVENDOR, INC"


def test_icici_cc_refund_drops_the_greeting_from_the_merchant() -> None:
    """ICICI prefixes some bodies with "Dear Customer,".

    The greeting must not become part of the merchant name.
    """
    body = (
        "Dear Customer, SAMPLE MERCHANT refund of Rs 2.00 credited to "
        "ICICI Bank Credit Card XX0000 on 06-SEP-26. Revised total due "
        "Rs 99,999.00, minimum due Rs 4,999.00"
    )
    txn = parse_sms("icici", body).transaction
    assert txn is not None
    assert txn.counterparty == "SAMPLE MERCHANT"
