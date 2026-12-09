"""One module per statement format. Each exposes ``detect(path) -> bool`` and ``read(path) -> list[dict]``.

Common output fields: date (YYYY-MM-DD), time, account, channel, ref, description, counterparty,
amount (+ credit / - debit, account currency), balance, currency, source_file, source.
"""
from . import andes_cu, andino, andino_estatement

PARSERS = [andino, andino_estatement, andes_cu]


def parser_for(path):
    return next((p for p in PARSERS if p.detect(path)), None)
