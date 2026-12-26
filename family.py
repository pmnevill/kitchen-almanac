"""The family's plans, read from the private .ics address that Google Calendar and iCloud both offer.

An event marked Private is left off the page. Google Calendar can mark one; Apple's Calendar has no such mark,
so there it goes in a calendar the almanac isn't given.

A parish's calendar can be read too. Its events come after the family's own on each day, and its notes about
fasting are left out, because guests read these pages and the marks already tell the cook.
"""
import re
from datetime import date, datetime, time, timedelta

import icalendar
import recurring_ical_events

import sun

FASTING = re.compile(r'\bfast(s|ing)?\b', re.I)                         # not "breakfast"
# Only in an all-day note, such as "Great Lent" or "Fish, wine & oil allowed": a Lenten supper at 6:00 is a plan.
FASTING_NOTE = re.compile(r"""\blent(en)?\b | fare\b | \babst(ain|inence) | xerophag | \bdry\ eating | \bstrict\b
    | \bwine\b.*\boil\b | \boil\b.*\bwine\b | \b(no|without)\ (meat|dairy|fish|oil|wine)\b | \b(meat|dairy|cheese|eggs?|fish|oil|wine)\b.*\b(allowed|permitted)\b
    | \bmeatless\b""", re.I | re.X)


def _rules(event):
    rules = event.get('RRULE') or []
    return rules if isinstance(rules, list) else [rules]        # some programs write two for one event


def _readable(event):
    try:
        return bool(event.start and event.end)
    except Exception:                                           # icalendar has a different one for each way to go wrong
        return False


def read(files, first, last, zone, parish=()):
    """Events that touch first..last, in order: [{title, start, end, at, routine}], both ends whole days.
    `files` is the text of each family calendar and `parish` of each parish one. `routine` marks what comes round every day or week."""
    found = {}
    for words, theirs in [(w, False) for w in files] + [(w, True) for w in parish]:
        calendar = icalendar.Calendar.from_ical(words)
        # One spoiled event must not cost the family the whole calendar.
        calendar.subcomponents = [e for e in calendar.subcomponents if e.name != 'VEVENT' or _readable(e)]
        often = {str(e.get('UID')) for e in calendar.walk('VEVENT') if any(str(rule.get('FREQ', [''])[0]).upper() in ('DAILY', 'WEEKLY') for rule in _rules(e))}
        for event in recurring_ical_events.of(calendar, skip_bad_series=True).between(first, last + timedelta(days=1)):
            title = ' '.join(str(event.get('SUMMARY', '')).split())
            if not title or str(event.get('STATUS', '')).upper() == 'CANCELLED' or str(event.get('CLASS', 'PUBLIC')).upper() != 'PUBLIC':
                continue
            begins, ends = event.start, event.end
            if isinstance(begins, datetime):
                begins, ends = (m.astimezone(zone) if m.tzinfo else m.replace(tzinfo=zone) for m in (begins, ends))
                start, at = begins.date(), sun.clock(begins)
                # Something that ends at midnight, or runs a little past it, belongs to the evening it began.
                end = start if ends - begins < timedelta(hours=12) else (ends - timedelta(seconds=1)).date()
                order = begins.time()
            else:
                start, at, order = begins, None, time.min
                end = max(start, ends - timedelta(days=1))          # an all-day event ends the morning after
            if theirs and (FASTING.search(title) or not at and FASTING_NOTE.search(title)):
                continue
            if theirs and (start, False, order, title) in found:      # the family wrote it down as well
                continue
            if start <= last and end >= first:
                found[(start, theirs, order, title)] = dict(title=title, start=start, end=end, at=at, routine=str(event.get('UID')) in often)
    return [found[key] for key in sorted(found)]


def words(event):
    return f'{event["title"]}, {event["at"]}' if event['at'] else event['title']


def on(events, day: date, first=False):
    """What to print for a day. One that lasts several days is told on the day it starts, and also on
    the `first` day of a list if it is already under way."""
    return [words(e) for e in events if e['start'] == day or first and e['start'] < day <= e['end']]
