"""SBI Card SMS parsers."""

import datetime
import re

from bank_sms_parser.exceptions import ParseError
from bank_sms_parser.models import Money, ParsedSms, SmsTransactionAlert
from bank_sms_parser.parsers.base import BankSmsParser, BaseSmsParser
from bank_sms_parser.parsing import (
    normalize_whitespace,
    parse_amount,
    parse_date,
    parse_datetime,
    received_at_to_ist,
)


class SbiCcTransactionAlertParser(BaseSmsParser):
    """SBI credit-card spend alert.

    Sample shape::

        "Rs.123.45 spent on your SBI Credit Card ending 0000 at
         SampleMerchant on 19/07/26. Trxn. not done by you? Report at
         https://sbicard.com/Dispute"

    The template supplies no transaction time or available limit. The fraud
    reporting trailer is required so that a truncated or unrelated SBI Card
    message cannot be accepted based only on an amount and card number.
    """

    bank = "sbi"
    email_type = "sbi_cc_transaction_alert"

    _PATTERN = re.compile(
        r"Rs\.\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"spent\s+on\s+your\s+SBI\s+Credit\s+Card\s+"
        r"ending\s+(?P<card>\d{4})\s+at\s+"
        r"(?P<merchant>.+?)\s+on\s+"
        r"(?P<date>\d{1,2}/\d{1,2}/\d{2,4})\.\s+"
        r"Trxn\.\s+not\s+done\s+by\s+you\?\s+Report\s+at\s+"
        r"https://sbicard\.com/Dispute\s*$",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI CC transaction alert pattern did not match")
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
                card_mask=match.group("card"),
                channel="card",
            ),
        )


class SbiAccountCreditAlertParser(BaseSmsParser):
    """SBI savings/current account inbound credit (NEFT/IMPS/UPI).

    Sample::

        "Dear SBI User, your A/c X0000-credited by Rs.12345 on
         28Jul26 transfer from Sample Name Ref No 123456789012 -SBI"
    """

    bank = "sbi"
    email_type = "sbi_account_credit_alert"

    _PATTERN = re.compile(
        r"Dear\s+(?:SBI|UPI)\s+User,\s+your\s+A/c\s+"
        r"(?P<account>X+\d+)-credited\s+by\s+"
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+on\s+"
        r"(?P<date>\S+)\s+transfer\s+from\s+"
        r"(?P<sender>.+?)\s+Ref\s+No\s+"
        r"(?P<ref>\d+)\s+-\s*SBI",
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
            raise ParseError("SBI account credit pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=match.group("sender").strip(),
                reference_number=match.group("ref"),
                account_mask=match.group("account"),
            ),
        )


class SbiAccountImpsCreditAlertParser(BaseSmsParser):
    """SBI savings/current account inbound IMPS credit.

    Sample::

        "Dear Customer, Your a/c no. XXXXXXXX0000 is credited by Rs.100.00
         on 01-01-26 by a/c linked to mobile 9XXXXXX000-Mr Sample Name
         (IMPS Ref# 000000000000)-SBI"

    IMPS is a mobile-linked instant transfer, so the template names the
    sender's masked mobile and name instead of an account and IFSC. The
    sender is the counterparty and the IMPS reference is the reference, so
    a self-transfer from one of the user's own accounts dedupes against the
    matching outbound debit by reference. The channel is ``imps``. The
    "-SBI" trailer is required so a truncated or unrelated SBI message
    cannot match on an amount and account alone.
    """

    bank = "sbi"
    email_type = "sbi_account_imps_credit_alert"

    _PATTERN = re.compile(
        r"Dear\s+Customer,\s+Your\s+a/c\s+no\.\s+(?P<account>X+\d+)\s+"
        r"is\s+credited\s+by\s+Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+on\s+"
        r"(?P<date>\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}))\s+"
        r"by\s+a/c\s+linked\s+to\s+mobile\s+[\dX]+-(?P<sender>.+?)\s+"
        r"\(IMPS\s+Ref#\s*(?P<ref>\w+)\)-SBI",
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
            raise ParseError("SBI account IMPS credit pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=match.group("sender").strip(),
                reference_number=match.group("ref"),
                account_mask=match.group("account"),
                channel="imps",
            ),
        )


class SbiAccountNeftCreditAlertParser(BaseSmsParser):
    """SBI savings account inbound NEFT credit.

    Sample::

        "Dear Customer, INR 12,345.00 credited to your A/c No XX0000 on
         01/01/2026 through NEFT with UTR SAMP0000X0000000 by Mr. SAMPLE
         NAME, INFO: BATCHID:0000-SBI"

    The UTR is the reference, so a transfer from one of the user's own
    accounts dedupes against the sending bank's debit. The payer name is kept
    as sent. A title such as "Mr." is part of the name that the sending bank
    holds, and the SBI email for the same credit shows it too. The "-SBI"
    trailer is required, so a body cut short does not parse.
    """

    bank = "sbi"
    email_type = "sbi_account_neft_credit_alert"

    _PATTERN = re.compile(
        r"Dear\s+Customer,\s+INR\s+(?P<amount>[\d,]+\.\d{2})\s+"
        r"credited\s+to\s+your\s+A/c\s+No\s+(?P<account>X+\d+)\s+"
        r"on\s+(?P<date>\d{2}/\d{2}/\d{4})\s+through\s+NEFT\s+"
        r"with\s+UTR\s+(?P<ref>[A-Z0-9]{8,})\s+by\s+(?P<sender>.+?),\s+"
        r"INFO:\s*.*?-SBI\s*",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI account NEFT credit pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=match.group("sender").strip(),
                reference_number=match.group("ref").upper(),
                account_mask=match.group("account"),
                channel="neft",
            ),
        )


class SbiAccountUpiDebitAlertParser(BaseSmsParser):
    """SBI savings/current account outbound UPI debit.

    Sample::

        "Dear UPI user A/C X0000 debited by 100.00 on date 01Jan26 trf to
         Sample Name Refno 000000000000 If not u? call-0000000000 for other
         services-00000000-SBI"

    The amount carries no currency prefix. The bank cuts the payee name at
    16 characters. The reference is the UPI RRN. The fraud trailer is
    required, so a truncated or unrelated SBI message cannot match on an
    amount and an account alone.

    The body has no time, and SBI sends the message at the moment of the
    debit. Thus ``event_time_source`` is ``message_arrival``.
    """

    bank = "sbi"
    email_type = "sbi_account_upi_debit_alert"
    event_time_source = "message_arrival"

    _PATTERN = re.compile(
        r"Dear\s+UPI\s+user\s+A/C\s+(?P<account>X+\d+)\s+"
        r"debited\s+by\s+(?:Rs\.?\s*)?(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"on\s+date\s+(?P<date>\d{1,2}[A-Za-z]{3}\d{2,4})\s+"
        r"trf\s+to\s+(?P<payee>.+?)\s+Refno\s+(?P<ref>\d+)\s+"
        r"If\s+not\s+u\?\s+call-?\d+\s+for\s+other\s+services-?\d+-SBI",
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
            raise ParseError("SBI account UPI debit pattern did not match")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="debit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=parse_date(match.group("date")),
                counterparty=match.group("payee").strip(),
                reference_number=match.group("ref"),
                account_mask=match.group("account"),
                channel="upi",
            ),
        )


class SbiCcPaymentReceivedAlertParser(BaseSmsParser):
    """SBI Card bill-payment processed notification.

    Sample::

        "Dear SBI Cardholder, payment of Rs. 12345.00 for your SBI
         Credit Card has been successfully processed.
         ref no : ABC00DE0FG0HIJ."

    Direction is ``credit``: the payment reduces outstanding CC debt.
    The body carries no card mask (the user may hold more than one SBI
    card) and no merchant, so ``identifies_by`` is ``none``; the
    alphanumeric ``ref no`` is the reference. It also carries no date:
    ``received_at`` (UTC→IST) fills the transaction date when supplied,
    and SBI sends the SMS at the moment the payment is processed, so
    ``event_time_source`` is ``message_arrival``. The full
    ``has been successfully processed`` clause plus the ``ref no``
    trailer are both required so a payment reminder or promo quoting an
    amount cannot fabricate a credit.
    """

    bank = "sbi"
    email_type = "sbi_cc_payment_received_alert"
    event_time_source = "message_arrival"
    identifies_by = "none"

    _PATTERN = re.compile(
        r"Dear\s+SBI\s+Cardholder,\s+payment\s+of\s+"
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"for\s+your\s+SBI\s+Credit\s+Card\s+has\s+been\s+"
        r"successfully\s+processed\.\s*"
        r"ref\s+no\s*:\s*(?P<ref>[A-Za-z0-9]+)",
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
            raise ParseError("SBI CC payment-received pattern did not match")
        txn_date: datetime.date | None = None
        if received_at is not None:
            txn_date = received_at_to_ist(received_at).date()
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty="Payment received",
                reference_number=match.group("ref"),
                channel="card",
            ),
        )


class SbiCcReversalAlertParser(BaseSmsParser):
    """SBI credit-card reversal or cashback credit.

    Sample::

        "Rs. 12345 has been credited to your SBI Credit Card xxxx0000,
         towards reversal/cashback from SAMPLE SHOP PRIV https://www.s IND
         for trxn. dated 01/11/2026"

    Direction is ``credit``: the amount goes back to the card. The merchant
    is the counterparty. The body date is the date of the original
    purchase, not of this credit, so the parser does not use it. The body
    has no time, and SBI sends the SMS when it posts the credit. Thus
    ``received_at`` (UTC to IST) gives the transaction date, and
    ``event_time_source`` is ``message_arrival``. The full "towards
    reversal/cashback from ... for trxn. dated" clause is required, so a
    promo that quotes an amount cannot make a credit.
    """

    bank = "sbi"
    email_type = "sbi_cc_reversal_alert"
    event_time_source = "message_arrival"

    _PATTERN = re.compile(
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"has\s+been\s+credited\s+to\s+your\s+SBI\s+Credit\s+Card\s+"
        r"(?P<card>x*\d{4}),\s+towards\s+reversal/cashback\s+from\s+"
        r"(?P<merchant>.+?)\s+for\s+trxn\.\s+dated\s+"
        r"(?P<date>\d{2}/\d{2}/\d{4})\.?",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI CC reversal alert pattern did not match")
        # A date that does not parse marks a corrupt body. The parser does not
        # use the date: it is the date of the original purchase.
        parse_date(match.group("date"))
        txn_date: datetime.date | None = None
        if received_at is not None:
            txn_date = received_at_to_ist(received_at).date()
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty=match.group("merchant").strip(),
                card_mask=match.group("card"),
                channel="card",
            ),
        )


class SbiCcBbpsPaymentAlertParser(BaseSmsParser):
    """SBI credit-card bill payment through BBPS.

    Sample::

        "We have received payment of Rs.12,345.00 via BBPS & the same has
         been credited to your SBI Credit Card. Your available limit is
         Rs.99,999.99."

    The wording is that of the first notice of a debit card payment. For a
    BBPS payment, SBI sends no later "successfully processed" SMS, so this
    SMS is the ledger event. The body has no card mask, no reference and no
    date, so ``identifies_by`` is ``none``, ``received_at`` (UTC to IST)
    gives the date, and ``event_time_source`` is ``message_arrival``. The
    available limit goes in ``balance``.
    """

    bank = "sbi"
    email_type = "sbi_bbps_cc_payment_alert"
    event_time_source = "message_arrival"
    identifies_by = "none"

    _PATTERN = re.compile(
        r"We\s+have\s+received\s+payment\s+of\s+"
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+via\s+BBPS\s+&\s+"
        r"the\s+same\s+has\s+been\s+credited\s+to\s+your\s+SBI\s+Credit\s+"
        r"Card\.\s+Your\s+available\s+limit\s+is\s+"
        r"Rs\.?\s*(?P<limit>\d[\d,]*\.\d{2})\.",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI CC BBPS payment pattern did not match")
        txn_date: datetime.date | None = None
        if received_at is not None:
            txn_date = received_at_to_ist(received_at).date()
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty="Payment received",
                balance=Money(
                    amount=parse_amount(match.group("limit")), currency="INR"
                ),
                channel="card",
            ),
        )


class SbiCcPaymentProvisionalAlertParser(BaseSmsParser):
    """SBI credit-card bill payment, first notice.

    Sample::

        "We have received payment of Rs.12,345.00 via RuPay Debit Card &
         the same has been credited to your SBI Credit Card. Your available
         limit is Rs.99,999.99."

    SBI sends this notice a few minutes before the "payment ... has been
    successfully processed. ref no : ..." SMS for the same payment. That
    later SMS carries the reference, so it is the ledger event, and
    ``ledger_role`` here is ``provisional``. The body has no card mask, no
    reference and no date, so ``identifies_by`` is ``none``,
    ``received_at`` (UTC to IST) gives the date, and ``event_time_source``
    is ``message_arrival``. The available limit goes in ``balance``.
    """

    bank = "sbi"
    email_type = "sbi_cc_payment_provisional_alert"
    event_time_source = "message_arrival"
    identifies_by = "none"

    _PATTERN = re.compile(
        r"We\s+have\s+received\s+payment\s+of\s+"
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+via\s+(?!BBPS\s+&\s)"
        r".+?\s+&\s+"
        r"the\s+same\s+has\s+been\s+credited\s+to\s+your\s+SBI\s+Credit\s+"
        r"Card\.\s+Your\s+available\s+limit\s+is\s+"
        r"Rs\.?\s*(?P<limit>\d[\d,]*\.\d{2})\.",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI CC provisional payment pattern did not match")
        txn_date: datetime.date | None = None
        if received_at is not None:
            txn_date = received_at_to_ist(received_at).date()
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            ledger_role="provisional",
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty="Payment received",
                balance=Money(
                    amount=parse_amount(match.group("limit")), currency="INR"
                ),
                channel="card",
            ),
        )


class SbiCcCashbackAlertParser(BaseSmsParser):
    """SBI credit-card monthly cashback credit.

    Sample::

        "It's Cashback Time! Happy to share that Rs. 1234 has been credited
         to your CASHBACK SBI Card account for the month of Jan'26 - SBI
         Card."

    Direction is ``credit``. The body has no card mask and no date. SBI
    sends the SMS when it posts the cashback, so ``received_at`` (UTC to
    IST) gives the date, and ``event_time_source`` is ``message_arrival``.
    The counterparty is the fixed label ``Cashback``, so it does not show
    the event, and ``identifies_by`` is ``none``.
    """

    bank = "sbi"
    email_type = "sbi_cc_cashback_alert"
    event_time_source = "message_arrival"
    identifies_by = "none"

    _PATTERN = re.compile(
        r"It['’]s\s+Cashback\s+Time!\s+Happy\s+to\s+share\s+that\s+"
        r"Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+has\s+been\s+credited\s+to\s+"
        r"your\s+.*?SBI\s+Card\s+account\s+for\s+the\s+month\s+of\s+\S+\s+"
        r"-\s*SBI\s+Card\.?",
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
        if not (match := self._PATTERN.fullmatch(text)):
            raise ParseError("SBI CC cashback pattern did not match")
        txn_date: datetime.date | None = None
        if received_at is not None:
            txn_date = received_at_to_ist(received_at).date()
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="credit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_date,
                counterparty="Cashback",
                channel="card",
            ),
        )


class SbiDcTransactionAlertParser(BaseSmsParser):
    """SBI debit-card spend alert.

    Sample::

        "Dear Customer, transaction number 000000000000 for Rs.100.00 by
         SBI Debit Card X0000 done at SampleMerchant on 01Jan26 at
         10:00:00. Your updated available balance is Rs.200.00. If not
         done by you, forward this SMS to 0000000000/ call 0000000000 to
         block card. GOI helpline for cyber fraud 1930."

    The body carries the reference number, the card mask, the merchant,
    the date and time, and the updated available balance. The fraud report
    trailer is required. It stops a truncated or unrelated SBI message from
    matching on an amount and a card number alone.
    """

    bank = "sbi"
    email_type = "sbi_dc_transaction_alert"

    _PATTERN = re.compile(
        r"Dear\s+Customer,\s+transaction\s+number\s+(?P<ref>\d+)\s+"
        r"for\s+Rs\.?\s*(?P<amount>[\d,]+(?:\.\d+)?)\s+"
        r"by\s+SBI\s+Debit\s+Card\s+(?P<card>X\d+)\s+"
        r"done\s+at\s+(?P<merchant>.+?)\s+"
        r"on\s+(?P<date>\d{1,2}[A-Za-z]{3}\d{2,4})\s+at\s+"
        r"(?P<time>\d{1,2}:\d{2}:\d{2})\.\s+"
        r"Your\s+updated\s+available\s+balance\s+is\s+"
        r"Rs\.?\s*(?P<balance>[\d,]+(?:\.\d+)?)\.\s+"
        r"If\s+not\s+done\s+by\s+you,\s+forward\s+this\s+SMS\s+to\s+"
        r".*?block\s+card",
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
            raise ParseError("SBI DC transaction alert pattern did not match")
        txn_dt = parse_datetime(f"{match.group('date')} {match.group('time')}")
        return ParsedSms(
            email_type=self.email_type,
            bank=self.bank,
            transaction=SmsTransactionAlert(
                direction="debit",
                amount=Money(
                    amount=parse_amount(match.group("amount")), currency="INR"
                ),
                transaction_date=txn_dt.date(),
                transaction_time=txn_dt.time(),
                counterparty=match.group("merchant").strip(),
                card_mask=match.group("card"),
                reference_number=match.group("ref"),
                balance=Money(
                    amount=parse_amount(match.group("balance")), currency="INR"
                ),
                channel="card",
            ),
        )


_PARSERS: tuple[BaseSmsParser, ...] = (
    SbiCcTransactionAlertParser(),
    SbiDcTransactionAlertParser(),
    # CC payment-received: unique "payment ... for your SBI Credit Card has
    # been successfully processed" anchor; cannot collide with the spend or
    # account-credit shapes.
    SbiCcPaymentReceivedAlertParser(),
    SbiCcReversalAlertParser(),
    SbiCcBbpsPaymentAlertParser(),
    SbiCcPaymentProvisionalAlertParser(),
    SbiCcCashbackAlertParser(),
    SbiAccountCreditAlertParser(),
    # IMPS inbound credit: unique "linked to mobile ... (IMPS Ref# ...)"
    # anchor; cannot collide with the "transfer from ... Ref No" shape.
    SbiAccountImpsCreditAlertParser(),
    SbiAccountNeftCreditAlertParser(),
    # UPI debit: unique "Dear UPI user A/C ... debited by" anchor.
    SbiAccountUpiDebitAlertParser(),
)


class SbiParser(BankSmsParser):
    bank = "sbi"
    parsers = _PARSERS


def parse(
    body: str,
    *,
    sender: str | None = None,
    received_at: datetime.datetime | None = None,
) -> ParsedSms:
    return SbiParser().parse(body, sender=sender, received_at=received_at)
