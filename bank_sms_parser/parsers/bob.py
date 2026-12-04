"""Bank of Baroda SMS parsers.

Supported SMS types:
- bob_account_upi_debit_alert: Outbound account UPI debit alert
- bob_account_upi_credit_alert: Inbound account UPI credit alert
- bob_cc_transaction_alert: BOBCARD credit card spend alert
- bob_cc_payment_received_alert: BOBCARD bill payment received
- bob_cc_statement_notice_stub: BOBCARD statement-ready notice (no transaction)
"""

import datetime
import re

from bank_sms_parser.exceptions import ParseError, ParserStubError
from bank_sms_parser.models import Money, ParsedSms, SmsTransactionAlert
from bank_sms_parser.parsers.base import BankSmsParser, BaseSmsParser
from bank_sms_parser.parsing import (
    normalize_whitespace,
    parse_amount,
    parse_date,
    parse_datetime,
)

_UPI_MERCHANT = re.compile(r"^UPI-(?P<name>.+)$", re.IGNORECASE)


class BobAccountUpiDebitAlertParser(BaseSmsParser):
    """Bank of Baroda account outbound UPI debit alert.

    The body clock has no AM/PM marker, so the parser leaves the transaction
    time unset rather than treating an ambiguous 12-hour value as 24-hour time.

    Sample::

        "Rs.230.00 Dr. from A/C XXXXXX1234 and Cr. to example@okbank. Ref:000000000000.
         AvlBal:Rs618.85(2026:09:06 09:56:33). Not you? Call 18005700/5000-BOB"
    """

    bank = "bob"
    email_type = "bob_account_upi_debit_alert"

    _PATTERN = re.compile(
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+Dr\.\s+from\s+A/C\s+(?P<account>[X\d]+)\s+"
        r"and\s+Cr\.\s+to\s+(?P<payee>.+?)\.\s+Ref:\s*(?P<ref>[A-Za-z0-9]+)\.\s+"
        r"AvlBal:Rs\s*(?P<balance>-?[\d,]+(?:\.\d+)?)\s*"
        r"\((?P<date>\d{4}[:-]\d{2}[:-]\d{2})\s+\d{1,2}:\d{2}:\d{2}\)",
        re.IGNORECASE,
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        text = normalize_whitespace(body)
        if not (match := self._PATTERN.search(text)):
            raise ParseError("BOB account UPI debit pattern did not match")
        date_str = match.group("date").replace(":", "-")
        txn_date = parse_date(date_str)

        balance = None
        bal_raw = match.group("balance")
        if bal_raw is not None and not bal_raw.startswith("-"):
            balance = Money(amount=parse_amount(bal_raw), currency="INR")

        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="debit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty=match.group("payee").strip() or None,
                reference_number=match.group("ref"),
                account_mask=match.group("account"),
                channel="upi",
                balance=balance,
            ),
        )


class BobAccountUpiCreditAlertParser(BaseSmsParser):
    """Bank of Baroda account inbound UPI credit alert.

    Sample::

        "Dear BOB UPI User, your account is credited INR 15179.00 on Date
         2026-08-19 02:10:08 PM by UPI Ref No 000000000000 - BOB"

    Also matches the AvlBal variant::

        "Dear BOB UPI User: Your account is credited with INR 50000.00 on
         2026-09-03 10:47:14 AM by UPI Ref No 000000000000; AvlBal: Rs80509.13 - BOB"
    """

    bank = "bob"
    email_type = "bob_account_upi_credit_alert"
    identifies_by = "none"

    _PATTERN = re.compile(
        r"Dear\s+BOB\s+UPI\s+User[:,]\s+[Yy]our\s+account\s+is\s+credited\s+(?:with\s+)?INR\s+"
        r"(?P<amount>[\d,]+(?:\.\d+)?)\s+on\s+(?:Date\s+)?"
        r"(?P<datetime>\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}:\d{2}\s+(?:AM|PM))\s+"
        r"by\s+UPI\s+Ref\s+No\s+(?P<ref>[A-Za-z0-9]+)"
        r"(?:;\s*AvlBal:\s*Rs\s*(?P<balance>-?[\d,]+(?:\.\d+)?))?\s*-\s*BOB",
        re.IGNORECASE,
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        text = normalize_whitespace(body)
        if not (match := self._PATTERN.search(text)):
            raise ParseError("BOB account UPI credit pattern did not match")
        txn_dt = parse_datetime(match.group("datetime"))
        balance = None
        bal_raw = match.group("balance")
        if bal_raw is not None and not bal_raw.startswith("-"):
            balance = Money(amount=parse_amount(bal_raw), currency="INR")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_dt.date(),
                transaction_time=txn_dt.time(),
                reference_number=match.group("ref"),
                channel="upi",
                balance=balance,
            ),
        )


class BobCcTransactionAlertParser(BaseSmsParser):
    """BOBCARD credit card spend alert.

    Sample::

        "ALERT: INR 1,000.00 is spent on your BOBCARD ending 0000 at Samplestore
         on 30-09-2026. Available credit limit is Rs 99,000.00, Current
         outstanding is Rs 0.00. Not you?  Call 18002090 (toll-free)"

    A UPI spend on the card puts "Upi-" before the payee, for example
    "at Upi-sample Store". The prefix names the rail, not the payee. The
    parser removes it and sets the ``upi`` channel.
    """

    bank = "bob"
    email_type = "bob_cc_transaction_alert"

    _PATTERN = re.compile(
        r"INR\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+is\s+spent\s+on\s+your\s+BOBCARD\s+"
        r"ending\s+(?P<card>\d{4})\s+at\s+(?P<merchant>.+?)\s+"
        r"on\s+(?P<date>\d{2}-\d{2}-\d{4})\.\s+"
        r"Available\s+credit\s+limit\s+is\s+Rs\.?\s*(?P<balance>[\d,]+(?:\.\d+)?)",
        re.IGNORECASE,
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        text = normalize_whitespace(body)
        if not (match := self._PATTERN.search(text)):
            raise ParseError("BOBCARD spend pattern did not match")
        merchant = match.group("merchant").strip()
        channel = "card"
        if upi := _UPI_MERCHANT.match(merchant):
            merchant = upi.group("name").strip()
            channel = "upi"
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="debit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=merchant,
                card_mask=match.group("card"),
                channel=channel,
                balance=Money(
                    amount=parse_amount(match.group("balance")), currency="INR"
                ),
            ),
        )


class BobCcPaymentReceivedParser(BaseSmsParser):
    """BOBCARD bill payment received.

    Sample::

        "Update: Payment of Rs 1000.00 received for your BOBCARD ending 0000
         on 2026-12-01. Visit bobcard app: bobcard.io/App or online card
         account at https://www.bobcard.co.in/ for details."

    The body has no reference number. The card mask identifies the card.
    """

    bank = "bob"
    email_type = "bob_cc_payment_received_alert"
    identifies_by = "card_mask"

    _PATTERN = re.compile(
        r"Payment\s+of\s+Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"received\s+for\s+your\s+BOBCARD\s+ending\s+(?P<card>\d{4})\s+"
        r"on\s+(?P<date>\d{4}-\d{2}-\d{2})",
        re.IGNORECASE,
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        """Parse a BOBCARD payment-received SMS.

        Args:
            body: The SMS text.
            sender: The TRAI sender ID. Not used.
            received_at: The UTC arrival time. Not used.

        Returns:
            A credit to the card.

        Raises:
            ParseError: The body is not this SMS shape.
        """
        text = normalize_whitespace(body)
        if not (match := self._PATTERN.search(text)):
            raise ParseError("BOBCARD payment-received pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                card_mask=match.group("card"),
            ),
        )


class BobCcStatementNoticeStubParser(BaseSmsParser):
    """Recognize-and-skip parser for the BOBCARD statement-ready notices.

    Samples::

        "Statement for BOBCARD **0000 for NOV26 is generated. Pay Total: Rs
         1000.00 or Min Due: Rs 20.00 by 02-12-26. View/Download Statement on
         Mobile App. ..."
        "Dear Customer, View your BOBCARD **0000 Nov26 bill at
         https://example.invalid/x . Enter first 4 letters of your name on
         card (in CAPS) & DOB (DDMM) as password."

    These are reminders, not transactions. The statement PDF carries the
    same data. The parser raises ``ParserStubError``, so the consumer skips
    the message and does not show it as a failure.
    """

    bank = "bob"
    email_type = "bob_cc_statement_notice_stub"

    _PATTERNS = (
        re.compile(
            r"Statement\s+for\s+BOBCARD\s+\*+\d{4}\s+for\s+[A-Z]{3}\d{2}\s+is\s+generated",
            re.IGNORECASE,
        ),
        re.compile(
            r"View\s+your\s+BOBCARD\s+\*+\d{4}\s+[A-Z]{3}\d{2}\s+bill\s+at\s+",
            re.IGNORECASE,
        ),
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        """Recognize a BOBCARD statement notice.

        Args:
            body: The SMS text.
            sender: The TRAI sender ID. Not used.
            received_at: The UTC arrival time. Not used.

        Returns:
            Never returns.

        Raises:
            ParserStubError: The body is a statement notice.
            ParseError: The body is not a statement notice.
        """
        text = normalize_whitespace(body)
        if not any(pattern.search(text) for pattern in self._PATTERNS):
            raise ParseError("BOBCARD statement notice pattern did not match")
        raise ParserStubError(
            "bob_cc_statement_notice_stub: recognized BOBCARD statement notice; "
            "intentionally not parsed as a transaction"
        )


_PARSERS: tuple[BaseSmsParser, ...] = (
    BobAccountUpiDebitAlertParser(),
    BobAccountUpiCreditAlertParser(),
    BobCcTransactionAlertParser(),
    BobCcPaymentReceivedParser(),
    BobCcStatementNoticeStubParser(),
)


class BobParser(BankSmsParser):
    bank = "bob"
    parsers = _PARSERS


def parse(
    body: str,
    *,
    sender: str | None = None,
    received_at: datetime.datetime | None = None,
) -> ParsedSms:
    return BobParser().parse(body, sender=sender, received_at=received_at)
