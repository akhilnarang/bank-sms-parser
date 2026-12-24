"""ICICI credit-card SMS parser."""

import datetime
import re

from bank_sms_parser.exceptions import ParseError
from bank_sms_parser.models import Money, ParsedSms, SmsTransactionAlert
from bank_sms_parser.parsers.base import BaseSmsParser
from bank_sms_parser.parsing import (
    normalize_whitespace,
    parse_amount,
    parse_date,
    parse_datetime,
)


class IciciCcTransactionAlertParser(BaseSmsParser):
    """ICICI credit-card spend alert.

    Two cosmetic body shapes share this event type:

    variant 1 — ``INR ... spent using ICICI Bank Card`` (uses ``on`` for
    merchant and ``Avl Limit: INR`` for the limit):
        "INR X spent using ICICI Bank Card XX0000 on 01-May-26
         on MERCHANT. Avl Limit: INR Y. ..."

    variant 2 — ``Rs ... spent on ICICI Bank Card`` (uses ``at`` for
    merchant and ``Avl Lmt: Rs`` for the limit):
        "Rs X spent on ICICI Bank Card XX0000 on 16-May-26 at
         MERCHANT. Avl Lmt: Rs Y. To dispute, call ..."

    Both emit ``email_type="icici_cc_transaction_alert"`` so downstream
    consumers do not need to distinguish wire-templates.
    """

    bank = "icici"
    email_type = "icici_cc_transaction_alert"

    _PATTERN_USING = re.compile(
        r"INR\s+(?P<amount>[\d,]+(?:\.\d+)?)\s+spent\s+using\s+"
        r"ICICI\s+Bank\s+Card\s+(?P<card>XX\d+)\s+on\s+(?P<date>\d{2}-\w+-\d{2})\s+"
        r"on\s+(?P<merchant>.+?)\.\s+Avl\s+Limit:\s+INR\s+(?P<limit>[\d,]+(?:\.\d+)?)"
    )

    _PATTERN_ON = re.compile(
        r"Rs\s+(?P<amount>[\d,]+(?:\.\d+)?)\s+spent\s+on\s+"
        r"ICICI\s+Bank\s+Card\s+(?P<card>XX\d+)\s+on\s+(?P<date>\d{1,2}-\w+-\d{2})\s+"
        r"at\s+(?P<merchant>.+?)\.\s+Avl\s+Lmt:\s+Rs\s+(?P<limit>[\d,]+(?:\.\d+)?)"
    )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        text = normalize_whitespace(body)
        for pattern in (self._PATTERN_USING, self._PATTERN_ON):
            if match := pattern.search(text):
                return ParsedSms(
                    email_type=self.email_type,
                    bank=self.bank,
                    transaction=SmsTransactionAlert(
                        direction="debit",
                        amount=Money(
                            amount=parse_amount(match.group("amount")), currency="INR"
                        ),
                        transaction_date=parse_date(match.group("date")),
                        counterparty=match.group("merchant").strip(),
                        balance=Money(
                            amount=parse_amount(match.group("limit")), currency="INR"
                        ),
                        card_mask=match.group("card"),
                        channel="card",
                    ),
                )
        raise ParseError("ICICI CC transaction alert pattern did not match")


class IciciCcPaymentReceivedAlertParser(BaseSmsParser):
    """ICICI credit-card bill-payment-received notification.

    ICICI sends two bodies for this event. The first body uses "Rs", the
    mask "XX0000", and names the payment rail:
        "Payment of Rs 50,000.00 has been received on your ICICI Bank
         Credit Card XX0000 through Bharat Bill Payment System on 21-MAY-26."
        "Dear Customer, Payment of INR 5.00 has been received on your ICICI
         Bank Credit Card Account 4xxx0000 on 06-SEP-26.Thank you."

    The second wording adds the word "Account" and masks the card as
    ``4xxx0000`` (leading BIN digit, lowercase x) instead of ``XX0000``.

    The second body uses "INR", the words "Credit Card Account", the mask
    "4xxx0000", and no rail. The text ".Thank you." follows the date with
    no space:
        "Dear Customer, Payment of INR 1,234.00 has been received on your
         ICICI Bank Credit Card Account 4xxx0000 on 06-SEP-26.Thank you."

    The payment reduces the card balance, so the parser emits a credit.
    The body names no merchant and no balance. The parser keeps the card
    mask as the bank wrote it. The consumer normalizes masks before it
    compares them.
    """

    bank = "icici"
    email_type = "icici_cc_payment_received_alert"
    # You pay your own card bill, so this alert names no merchant. The
    # card mask shows which payment it reports.
    identifies_by = "card_mask"

    _PATTERN = re.compile(
        r"Payment\s+of\s+(?:Rs\.?|INR)\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"has\s+been\s+received\s+on\s+your\s+"
        r"ICICI\s+Bank\s+Credit\s+Card\s+(?:Account\s+)?"
        r"(?P<card>XX\d+|\d[xX]+\d{4})\s+"
        r"(?:through\s+.+?\s+)?on\s+(?P<date>\d{1,2}-\w+-\d{2})\b"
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
            raise ParseError("ICICI CC payment-received pattern did not match")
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


class IciciCcRefundAlertParser(BaseSmsParser):
    """ICICI credit-card merchant refund alert.

    Sample:
        "SAMPLE MERCHANT refund of Rs 2.00 credited to ICICI Bank Credit
         Card XX0000 on 06-SEP-26. Revised total due Rs 99,999.00,
         minimum due Rs 4,999.00"
        "SAMPLE MERCHANT refund of Rs 2.00 credited to your ICICI Bank
         Credit Card XX0000 on 01-OCT-26."

    A refund credits the card, so ``direction`` is ``credit``. The
    merchant leads the body, before the word "refund".

    ICICI prefixes some messages with "Dear Customer,". The merchant
    capture starts after that prefix. It matches the greeting by name and
    not by the comma, because a merchant name can hold a comma
    ("SAMPLEVENDOR, INC").

    The body states the revised total due, not an available limit or an
    account balance. That number is the new outstanding, so the parser
    does not put it in ``balance``. The statement carries the outstanding.
    """

    bank = "icici"
    email_type = "icici_cc_refund_alert"

    _PATTERN = re.compile(
        r"^(?:Dear\s+Customer,\s*)?(?P<merchant>.+?)\s+refund\s+of\s+(?:Rs\.?|INR)\s*"
        r"(?P<amount>[\d,]+(?:\.\d+)?)\s+credited\s+to\s+(?:your\s+)?"
        r"ICICI\s+Bank\s+Credit\s+Card\s+(?:Account\s+)?"
        r"(?P<card>XX\d+|\d[xX]+\d{4})\s+on\s+(?P<date>\d{1,2}-\w+-\d{2})\b",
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
            raise ParseError("ICICI CC refund pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=match.group("merchant").strip(),
                card_mask=match.group("card"),
                channel="card",
            ),
        )


class IciciCcReversalAlertParser(BaseSmsParser):
    """ICICI credit-card reversal of a card spend.

    Sample:
        "Dear Customer, your transaction of INR 123.45 on ICICI Bank Credit
         Card XX0000 at SAMPLE MERCHANT dated 12-Dec-26 at 18:12:17 PM has
         been reversed. Available Credit limit is INR 9,99,999.99."

    The amount goes back to the card, so ``direction`` is ``credit``. The
    time is a 24-hour time, and ICICI adds "PM" to it. The parser ignores
    that suffix. The available limit goes to ``balance``.
    """

    bank = "icici"
    email_type = "icici_cc_reversal_alert"

    _PATTERN = re.compile(
        r"transaction\s+of\s+INR\s+(?P<amount>[\d,]+(?:\.\d+)?)\s+on\s+"
        r"ICICI\s+Bank\s+Credit\s+Card\s+(?P<card>XX\d+)\s+"
        r"at\s+(?P<merchant>.+?)\s+dated\s+(?P<date>\d{1,2}-\w+-\d{2})\s+"
        r"at\s+(?P<time>\d{2}:\d{2}:\d{2})\s+[AP]M\s+has\s+been\s+reversed\.\s+"
        r"Available\s+Credit\s+limit\s+is\s+INR\s+(?P<limit>[\d,]+(?:\.\d+)?)"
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
            raise ParseError("ICICI CC reversal pattern did not match")
        dt = parse_datetime(f"{match.group('date')} {match.group('time')}")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=dt.date(),
                transaction_time=dt.time(),
                counterparty=match.group("merchant").strip(),
                balance=Money(
                    amount=parse_amount(match.group("limit")), currency="INR"
                ),
                card_mask=match.group("card"),
                channel="card",
            ),
        )
