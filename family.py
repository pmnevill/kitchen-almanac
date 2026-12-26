"""The family's plans, read from the private .ics address that Google Calendar and iCloud both offer.

An event marked Private in the calendar is left off the page: that is the way to keep something off the
kitchen wall without moving it to another calendar.
"""
from datetime import date, datetime, time, timedelta

import icalendar
import recurring_ical_events

import sun


def read(files, first, last, zone):
    """Events that touch first..last, in order: [{title, start, end, at, routine}], both ends whole days.
    `files` is the text of each calendar. `routine` marks what comes round every day or week."""
    found = {}
    for words in files:
        calendar = icalendar.Calendar.from_ical(words)
        often = {str(e.get('UID')) for e in calendar.walk('VEVENT')
                 if e.get('RRULE') and str(e['RRULE'].get('FREQ', [''])[0]).upper() in ('DAILY', 'WEEKLY')}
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
            if start <= last and end >= first:
                found[(start, order, title)] = dict(title=title, start=start, end=end, at=at, routine=str(event.get('UID')) in often)
    return [found[key] for key in sorted(found)]


def words(event):
    return f'{event["title"]}, {event["at"]}' if event['at'] else event['title']


def on(events, day: date, first=False):
    """What to print for a day. One that lasts several days is told on the day it starts, and also on
    the `first` day of a list if it is already under way."""
    return [words(e) for e in events if e['start'] == day or first and e['start'] < day <= e['end']]
