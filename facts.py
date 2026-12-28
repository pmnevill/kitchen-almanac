"""Turn what is known (church calendar, forecast, family plans, the date) into the facts each screen needs.

The shapes are the ones sample.py shows; screens.py draws them. Nothing here fetches anything: whatever is
missing is simply left out, and each page has a way to do without it.
"""
import calendar
from datetime import date, timedelta

import church
import family
import sun

DAY_NAMES = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
OFFLINE_VERSE = dict(verse=['This is the day', 'which the Lord hath made;', 'we will rejoice', 'and be glad in it.'], where='Psalm 117:24')


def long_date(day):
    return f'{calendar.month_name[day.month]} {day.day}'


def days_from(day, count, start=0):
    return [day + timedelta(days=i) for i in range(start, start + count)]


class Facts:
    """`days` is {date: the day as orthocal tells it}; `forecast` {'2026-12-21': {...}}; `events` as family.read gives
    them; `stories` {date: [lives]}. `hidden` says, in words, what is missing and since when."""

    def __init__(self, today, days, forecast, events, stories, place, hidden=None):
        self.today, self.days, self.forecast, self.events, self.stories = today, days, forecast, events, stories
        self.latitude, self.longitude, self.zone = place
        self.hidden = hidden

    def knows(self, day):
        return day in self.days

    def tomorrow(self):
        """The same news, told as it will be tomorrow."""
        return Facts(self.today + timedelta(days=1), self.days, self.forecast, self.events, {}, (self.latitude, self.longitude, self.zone), self.hidden)

    def _one_day(self, day):
        """A day in the strip of seven."""
        told = dict(day=DAY_NAMES[day.weekday()], n=day.day, fast=church.fast(self.days[day]) if day in self.days else 'none',
                    events=family.on(self.events, day, first=day == self.today))
        weather = self.forecast.get(day.isoformat())
        if weather:
            told.update(sky=weather['sky'], high=weather['high'])
        return told

    def home(self):
        day, d = self.today, self.days[self.today]
        season, feast, greeting = church.season(d), church.feast(d), church.greeting(d)
        sunrise, sunset = sun.times(day, self.latitude, self.longitude, self.zone)
        told = dict(weekday=calendar.day_name[day.weekday()], date=long_date(day), sunrise=sunrise, sunset=sunset,
                    week=[self._one_day(x) for x in days_from(day, 7)])
        if feast:
            told['feast'] = feast[0]
        elif season:
            told['season'] = season
        names = church.saints(d, besides=season)
        if greeting:
            told['greeting'] = greeting
        elif names:
            told['saints'] = names[:2]
        weather = self.forecast.get(day.isoformat())
        if weather:
            told['now'] = dict(sky=weather['sky'], temp=weather['high'], words=weather['words'], low=weather['low'])
        if self.hidden:
            told['note'] = self.hidden
        return told

    def detail(self):
        told, d = self.home(), self.days[self.today]
        names = church.saints(d)
        life = church.life(self.stories.get(self.today), names)
        if life:                                            # the saint whose life is told comes first
            names = [life[0]] + [n for n in names if n != life[0]]
        weather = self.forecast.get(self.today.isoformat())
        told['detail'] = dict(fast=church.fast_in_words(d), hours=weather['hours'] if weather else [], readings=church.readings(d),
                              saints=names[:4], life=life[1] if life else '')
        return told

    def week(self, first):
        """(what the page says beneath its title, its seven days)"""
        days = days_from(first, 7)
        last = days[-1]
        beneath = f'{long_date(first)} to {last.day if last.month == first.month else long_date(last)}'
        return beneath, [dict(day=DAY_NAMES[x.weekday()], n=x.day, fast=church.fast(self.days[x]) if x in self.days else 'none',
                              saint=church.chief(self.days[x]) if x in self.days else '',
                              events=family.on(self.events, x, first=x == first)) for x in days]

    def month(self):
        day, length = self.today, calendar.monthrange(self.today.year, self.today.month)[1]
        first = day.replace(day=1)
        known = {n: self.days[first.replace(day=n)] for n in range(1, length + 1) if first.replace(day=n) in self.days}
        events = {}
        for e in self.events:                               # one-off plans only: weekly ones would fill every row
            if not e['routine'] and (e['start'].year, e['start'].month) == (day.year, day.month):
                events.setdefault(e['start'].day, family.words(e))
        return dict(name=calendar.month_name[day.month], beneath=church.season(self.days[day]) or str(day.year), today=day.day,
                    first_weekday=(first.weekday() + 1) % 7, length=length, length_before=(first - timedelta(days=1)).day,
                    fasts={n: church.fast(d) for n, d in known.items()}, saints={n: church.short(d) for n, d in known.items() if church.short(d)},
                    events=events)

    def night(self):
        tomorrow = self.today + timedelta(days=1)
        d, weather = self.days[tomorrow], self.forecast.get(tomorrow.isoformat())
        told = dict(date=f'{calendar.day_name[self.today.weekday()]}, {long_date(self.today)}', events=family.on(self.events, tomorrow, first=True),
                    fast=church.fast(d), saint=church.chief(d))
        if weather:
            told.update(sky=weather['sky'], words=f'{weather["words"]}, {weather["high"]}°'.replace('-', '−'))
        return told

    def offline(self, since):
        """`since` is the last day there was news, or None. It is drawn afresh each good day with that day's date,
        ready for a screen that loses touch with this computer."""
        return dict(OFFLINE_VERSE, note=f'no news from home since {long_date(since)}' if since else 'no news from home yet')
