"""Base parser ABC, bank-level dispatcher, and fallback-chain executor."""

import datetime
import re
import warnings
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import ClassVar, Literal

from bank_sms_parser.exceptions import ParseError, ParserStubError
from bank_sms_parser.models import ParsedSms

_STUB_MARKER = re.compile(r"_stub", re.IGNORECASE)
_EVENT_TIME_SOURCES = ("body", "message_arrival")


class BaseSmsParser(ABC):
    """The base class for one SMS shape from one bank.

    A subclass must define ``bank`` and ``email_type``. It can also define
    ``event_time_source``. ``__init_subclass__`` checks all three values when
    you define the class, so a wrong value stops the import.

    Set ``event_time_source`` to ``message_arrival`` only when both of these
    are true: the body has no time of the event, and the bank sends the
    message at the moment of the transaction. A date of an earlier event,
    such as the purchase that a reversal returns, does not count. Examine real messages before you change it.
    Override ``event_time_source_for`` only when this varies within one SMS
    shape.

    Set ``identifies_by`` to ``card_mask`` when the message reports a payment
    of the card bill and gives the card mask. Set it to ``none`` when the
    bank sends no field that shows which event the message reports. See
    ``ParsedSms`` for what the consumer does with each value. Override
    ``identifies_by_for`` only when this varies within one SMS shape.
    """

    bank: str
    email_type: str
    event_time_source: Literal["body", "message_arrival"] = "body"
    identifies_by: Literal["counterparty", "card_mask", "none"] = "counterparty"

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # Skip a class that defines none of these. Such a class is an
        # abstract intermediate. A class that defines only event_time_source
        # must still get a check. Without it, a wrong value goes to the
        # consumer, and the consumer reads that value as "body".
        if not (
            cls.__dict__.keys()
            & {"bank", "email_type", "event_time_source", "identifies_by"}
        ):
            return
        bank = getattr(cls, "bank", None)
        email_type = getattr(cls, "email_type", None)
        if not isinstance(bank, str):
            raise TypeError(f"{cls.__name__} must define a 'bank: str' class attribute")
        if not isinstance(email_type, str):
            raise TypeError(
                f"{cls.__name__} must define an 'email_type: str' class attribute"
            )
        if getattr(cls, "event_time_source", None) not in ("body", "message_arrival"):
            raise TypeError(
                f"{cls.__name__} must define 'event_time_source' as "
                "'body' or 'message_arrival'"
            )
        if getattr(cls, "identifies_by", None) not in (
            "counterparty",
            "card_mask",
            "none",
        ):
            raise TypeError(
                f"{cls.__name__} must define 'identifies_by' as "
                "'counterparty', 'card_mask' or 'none'"
            )

    @abstractmethod
    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        """Parse a single SMS body into a ParsedSms or raise ParseError."""
        ...

    def identifies_by_for(
        self, result: ParsedSms
    ) -> Literal["counterparty", "card_mask", "none"]:
        """Return identification metadata for one parsed message."""
        return self.identifies_by

    def event_time_source_for(
        self, result: ParsedSms
    ) -> Literal["body", "message_arrival"]:
        """Return the source of the event time for one parsed message.

        Args:
            result: The message that this parser parsed.

        Returns:
            The ``event_time_source`` of the class.
        """
        return self.event_time_source


class BankSmsParser:
    """Bank-level dispatcher that preserves per-bank parser ordering."""

    bank: ClassVar[str]
    parsers: ClassVar[Sequence[BaseSmsParser]]

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "bank" not in cls.__dict__ and "parsers" not in cls.__dict__:
            return
        bank = getattr(cls, "bank", None)
        bank_parsers = getattr(cls, "parsers", None)
        if not isinstance(bank, str):
            raise TypeError(f"{cls.__name__} must define a 'bank: str' class attribute")
        if not isinstance(bank_parsers, Sequence):
            raise TypeError(
                f"{cls.__name__} must define a 'parsers' sequence of parser instances"
            )

    def parse(
        self,
        body: str,
        *,
        sender: str | None = None,
        received_at: datetime.datetime | None = None,
    ) -> ParsedSms:
        return parse_with_parsers(
            self.bank, body, self.parsers, sender=sender, received_at=received_at
        )


def parse_with_parsers(
    bank: str,
    body: str,
    parsers: Sequence[BaseSmsParser],
    *,
    sender: str | None = None,
    received_at: datetime.datetime | None = None,
) -> ParsedSms:
    """Try each parser in order; first one that returns a ParsedSms wins.

    ParseError / ParserStubError → continue to next parser.
    Unexpected exceptions are collected (so a bug in one parser does not
    silently shadow the others) and surface in the final ParseError if no
    parser matches.

    Downstream (financial-dashboard's sms_pipeline) greps the final
    ParseError message for ``"_stub"`` to disposition a row as skipped
    instead of failed. A stub parser's ``email_type`` must therefore only
    appear verbatim when that stub actually *recognized* the shape (raised
    ``ParserStubError``); a stub that missed (plain ``ParseError``) or blew
    up is listed with the ``_stub`` suffix elided so an unrelated
    unparseable SMS is never silently skipped.
    """
    errors: list[tuple[BaseSmsParser, str]] = []
    unexpected_errors: list[Exception] = []
    recognized_stubs: set[str] = set()

    def describe(parser: BaseSmsParser) -> str:
        # Case-insensitive: downstream greps msg.lower(), so a mixed-case
        # "_Stub" suffix must be elided just the same.
        name = parser.email_type
        if name.lower().endswith("_stub") and name not in recognized_stubs:
            return name[: -len("_stub")] + " (stub; did not recognize)"
        return name

    def scrub(text: str) -> str:
        # Interpolated exception text must never smuggle the marker in —
        # e.g. a stub crashing with its own email_type in the message.
        return _STUB_MARKER.sub("-stub", text)

    for parser in parsers:
        try:
            result = parser.parse(body, sender=sender, received_at=received_at)
            result.identifies_by = parser.identifies_by_for(result)
        except (ParseError, ParserStubError) as exc:
            if isinstance(exc, ParserStubError):
                recognized_stubs.add(parser.email_type)
            errors.append((parser, type(exc).__name__))
            continue
        except Exception as exc:
            errors.append((parser, scrub(f"{type(exc).__name__}: {exc}")))
            unexpected_errors.append(exc)
            continue
        # The class states this fact, but the caller receives only the model.
        # Copy it across so the caller does not need to know which class
        # matched. A wrong value is a parser bug, so raise it to the caller.
        source = parser.event_time_source_for(result)
        if source not in _EVENT_TIME_SOURCES:
            raise ValueError(
                f"{type(parser).__name__}.event_time_source_for returned "
                f"{source!r}; expected 'body' or 'message_arrival'"
            )
        result.event_time_source = source
        if unexpected_errors:
            warnings.warn(
                f"Parser {parser.email_type} succeeded but earlier parsers "
                "raised unexpected errors: "
                + "; ".join(f"{type(e).__name__}: {e}" for e in unexpected_errors),
                stacklevel=2,
            )
        return result

    msg = (
        f"No parser for bank {bank!r} could handle this SMS. "
        f"Tried: {', '.join(describe(p) for p in parsers)}. "
        f"Errors: {'; '.join(f'{describe(p)}: {detail}' for p, detail in errors)}"
    )
    exc = ParseError(msg)
    if unexpected_errors:
        exc.__cause__ = (
            unexpected_errors[0]
            if len(unexpected_errors) == 1
            else ExceptionGroup("Unexpected parser errors", unexpected_errors)
        )
    raise exc
