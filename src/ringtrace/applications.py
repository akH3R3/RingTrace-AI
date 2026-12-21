"""Parse the official CSV and keep opaque identifiers exact."""
import csv
import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

HEADER = ('application_id', 'ts', 'name', 'dob', 'pin_code', 'device_id',
          'sim_hash', 'payout_account_hash', 'ifsc', 'amount', 'channel')
IST = timezone(timedelta(hours=5, minutes=30))
Entity = tuple[str, str]


@dataclass(frozen=True, slots=True)
class Application:
    application_id: str
    ts: datetime
    name: str
    dob: date
    pin_code: str
    device_id: str
    sim_hash: str
    payout_account_hash: str
    ifsc: str
    amount: float
    channel: str

    @property
    def entities(self) -> tuple[Entity, ...]:
        return (('device', self.device_id), ('sim', self.sim_hash),
                ('payout', self.payout_account_hash))

    @property
    def identity(self) -> tuple[str, date]:
        return self.name, self.dob


def parse(row: list[str]) -> Application:
    aid, ts, name, dob, pin, device, sim, payout, ifsc, amount, channel = (
        value.strip() for value in row)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', aid):
        raise ValueError('invalid application_id')
    if not all((name, device, sim, payout)):
        raise ValueError('empty name or entity')
    if not re.fullmatch(r'[1-9][0-9]{5}', pin) or not re.fullmatch(r'[A-Z]{4}0[A-Z0-9]{6}', ifsc):
        raise ValueError('invalid PIN or IFSC')
    value = float(amount)
    if not math.isfinite(value) or not 1000 <= value <= 50000 or channel not in ('android', 'ios', 'web'):
        raise ValueError('invalid amount or channel')
    timestamp = datetime.fromisoformat(ts)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=IST)
    normalized = ' '.join(unicodedata.normalize('NFKC', name).casefold().split())
    return Application(aid, timestamp.astimezone(timezone.utc), normalized,
                       date.fromisoformat(dob), pin, device, sim, payout, ifsc, value, channel)


def read_applications(path) -> list[Application]:
    apps, seen = [], set()
    with open(path, newline='', encoding='utf-8-sig') as stream:
        reader = csv.reader(stream)
        if tuple(c.strip() for c in next(reader, [])) != HEADER:
            raise ValueError('expected the 11 PS-02 application columns in order')
        for row in reader:
            if not row:
                continue
            try:
                app = parse(row)
                if app.application_id in seen:
                    raise ValueError('duplicate application_id')
            except ValueError as exc:
                raise ValueError(f'line {reader.line_num}: {exc}') from exc
            seen.add(app.application_id)
            apps.append(app)
    return apps
