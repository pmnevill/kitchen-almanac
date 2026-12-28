#!/usr/bin/env python3
"""The almanac itself: gathers the news, draws the pages when something has changed, and serves them.

    python3 almanac.py            run it (settings come from the environment; see README.md)
    python3 almanac.py health     ask the running one whether all is well; exit 1 and say why if not

Every minute it looks at what is due: the forecast hourly, the family calendars every ten minutes, the church
calendar weekly. What was fetched is kept in the data folder, so a restart or an outage loses nothing. Pages are
drawn again only if they would look different, because every change makes an e-ink screen flash.

News that is too old is left off the page and the page says so quietly. The health check speaks up long before.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import church
import facts
import family
import pocket
import screens
import weather

HERE = Path(__file__).parent
MINUTE, HOUR, DAY = 60, 3600, 86400


class Settings:
    def __init__(self, env):
        def need(name):
            if not env.get(name, '').strip():
                raise SystemExit(f'almanac: set {name} (see README.md)')
            return env[name].strip()
        self.zone_name = need('TZ')
        try:
            self.zone = ZoneInfo(self.zone_name)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            raise SystemExit('almanac: TZ must be a time zone such as America/Chicago')
        try:
            self.latitude, self.longitude = float(need('ALMANAC_LATITUDE')), float(need('ALMANAC_LONGITUDE'))
        except ValueError:
            raise SystemExit('almanac: ALMANAC_LATITUDE and ALMANAC_LONGITUDE must be numbers, such as 39.5 and -98.35')
        if not (abs(self.latitude) <= 90 and abs(self.longitude) <= 180):
            raise SystemExit('almanac: ALMANAC_LATITUDE runs from -90 to 90 and ALMANAC_LONGITUDE from -180 to 180')
        self.calendars, self.parish = (self._addresses(env, name) for name in ('ALMANAC_CALENDARS', 'ALMANAC_PARISH_CALENDARS'))
        self.church = env.get('ALMANAC_CHURCH', '').strip() or 'new'
        if self.church not in church.KINDS:
            raise SystemExit(f'almanac: ALMANAC_CHURCH must be one of {", ".join(church.KINDS)}')
        self.units = env.get('ALMANAC_UNITS', '').strip() or 'fahrenheit'
        if self.units not in ('fahrenheit', 'celsius'):
            raise SystemExit('almanac: ALMANAC_UNITS must be fahrenheit or celsius')
        # When each page takes its turn. After ALMANAC_ICON "tomorrow" would soon mean the wrong day, so the icon keeps the night.
        self.morning, self.night, self.icon = (self._hour(env, *x) for x in (('ALMANAC_MORNING', '5:00'), ('ALMANAC_NIGHT', '20:00'), ('ALMANAC_ICON', '22:00')))
        if not self.morning < self.night <= self.icon:
            raise SystemExit('almanac: the hours must run ALMANAC_MORNING, ALMANAC_NIGHT, ALMANAC_ICON through one day, before midnight')
        self.pocket = env.get('ALMANAC_POCKET', '').strip().lower() or 'no'
        if self.pocket not in ('yes', 'no'):
            raise SystemExit('almanac: ALMANAC_POCKET must be yes or no')
        self.data = Path(env.get('ALMANAC_DATA') or HERE / 'data')
        self.port = int(env.get('ALMANAC_PORT') or 8480)

    @staticmethod
    def _addresses(env, name):
        found = [re.sub('^webcal:', 'https:', a) for a in env.get(name, '').split()]
        if not all(a.startswith(('https://', 'http://')) for a in found):
            raise SystemExit(f'almanac: {name} must be web addresses with a space between them')       # never print them: they are secret
        return found

    @staticmethod
    def _hour(env, name, usual):
        try:
            return datetime.strptime(env.get(name, '').strip() or usual, '%H:%M').time()
        except ValueError:
            raise SystemExit(f'almanac: {name} must be a time such as {usual}')


def log(words):
    print(f'{datetime.now():%Y-%m-%d %H:%M:%S} {words}', flush=True)


# ---------------------------------------------------------------- fetching and keeping
class Shelf:
    """Fetched things, each a file whose modified time is when it was fetched. Bad answers are never kept."""

    def __init__(self, folder, clock=time.time):
        self.folder, self.clock, self.next_try, self.failing = folder, clock, {}, {}
        folder.mkdir(parents=True, exist_ok=True)

    def path(self, name):
        return self.folder / name

    def age(self, name):
        """Seconds since it was fetched, or None. One dated in the future was fetched while this computer's clock
        was wrong, so nobody knows how old it is."""
        try:
            age = self.clock() - self.path(name).stat().st_mtime
        except FileNotFoundError:
            return None
        return max(0, age) if age > -5 * MINUTE else None

    def read(self, name):
        try:
            return self.path(name).read_text()
        except FileNotFoundError:
            return None

    def freshen(self, name, address, every, check):
        """Fetch if the kept copy is older than `every`. After a failure, try again in five minutes."""
        age = self.age(name)
        if age is not None and age < every or 0 < self.next_try.get(name, 0) - self.clock() <= 5 * MINUTE:
            return
        try:
            words = fetch(address)
            check(words)
            fresh = self.path(name + '.new')
            fresh.write_text(words)
            os.utime(fresh, (self.clock(), self.clock()))
            fresh.replace(self.path(name))          # all at once, so a power cut can't leave half a file
        except Exception as problem:                # whatever went wrong, the kept copy stands and the page carries on
            why = f'HTTP {problem.code}' if isinstance(problem, urllib.error.HTTPError) else type(problem).__name__     # its text could hold a secret address
            if name not in self.failing:
                log(f'{name}: could not refresh ({why}); trying every five minutes')
            self.failing[name] = why
            self.next_try[name] = self.clock() + 5 * MINUTE
            return
        if self.failing.pop(name, None):
            log(f'{name}: refreshed again')


def fetch(address):
    request = urllib.request.Request(address, headers={'User-Agent': 'kitchen-almanac'})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return answer.read(20_000_000).decode('utf-8')


def month_of(day, ahead=0):
    index = day.year * 12 + day.month - 1 + ahead
    return index // 12, index % 12 + 1


# ---------------------------------------------------------------- the almanac
class Almanac:
    WEATHER_KEEPS, CALENDAR_KEEPS = 12 * HOUR, 24 * HOUR        # older than this is left off the page
    WORRY = 6 * HOUR                                            # older than this and the health check complains
    MONTHS_AHEAD = 3
    PATIENCE = 20                                               # seconds to wait for news before drawing what is known

    def __init__(self, settings, clock=time.time):
        self.settings, self.clock = settings, clock
        self.shelf = Shelf(settings.data / 'news', clock)
        self.pictures = settings.data / 'pages'
        self.pictures.mkdir(parents=True, exist_ok=True)
        self.drawn, self.now, self.render_problem, self.last_turn = {}, None, None, clock()
        self.pocket_until, self.pocket_problem = 0, None
        self._read_events = None
        self.gatherer, self.gather_problem, self.last_gathered = None, None, clock()

    def moment(self):
        return datetime.fromtimestamp(self.clock(), self.settings.zone)

    # ---- gathering
    def gather(self):
        s, today = self.settings, self.moment().date()
        self.shelf.freshen(self.weather_name(), self.weather_address(), HOUR, lambda w: weather.read(json.loads(w)))
        for i, address in enumerate(s.calendars + s.parish):
            self.shelf.freshen(self.calendar_name(i, address), address, 10 * MINUTE, lambda w: family.read([w], today, today, s.zone))
        for ahead in range(-1, self.MONTHS_AHEAD + 1):
            year, month = month_of(today, ahead)
            self.shelf.freshen(self.month_name(year, month), church.month_address(year, month, s.church), 7 * DAY,
                               lambda w: church.read_month(json.loads(w), year, month))
        for ahead in range(4):                      # the lives of the saints for the next few days
            day = today + timedelta(days=ahead)
            self.shelf.freshen(self.day_name(day), church.day_address(day, s.church), 30 * DAY, lambda w: json.loads(w)['stories'])
        self.tidy(today)

    def weather_address(self):
        s = self.settings
        return weather.address(s.latitude, s.longitude, s.zone_name, s.units)

    # What was asked is part of each name, so changing a setting never shows the old one's news.
    def weather_name(self):
        return f'weather-{hashlib.sha256(self.weather_address().encode()).hexdigest()[:8]}.json'

    def calendar_names(self):
        """(the family's, the parish's)"""
        s = self.settings
        names = [self.calendar_name(i, a) for i, a in enumerate(s.calendars + s.parish)]
        return names[:len(s.calendars)], names[len(s.calendars):]

    def calendar_name(self, i, address):
        return f'calendar-{i + 1}-{hashlib.sha256(address.encode()).hexdigest()[:8]}.ics'

    def month_name(self, year, month):
        return f'church-{self.settings.church}-{year}-{month:02}.json'

    def day_name(self, day):
        return f'church-{self.settings.church}-{day}.json'

    def tidy(self, today):
        """Throw away what is over, and what belongs to an earlier setting. Without this month's church calendar
        nothing goes: its last date is then all the psalm page has to say."""
        if self.shelf.age(self.month_name(today.year, today.month)) is None:
            return
        wanted = {self.weather_name(), *sum(self.calendar_names(), [])}
        for old in [*self.shelf.folder.glob('weather-*'), *self.shelf.folder.glob('calendar-*')]:
            if old.name not in wanted:
                old.unlink()
        for old in self.shelf.folder.glob('church-*.json'):
            dates = re.search(r'(\d{4})-(\d\d)(?:-(\d\d))?\.json$', old.name)
            if dates and date(int(dates[1]), int(dates[2]), int(dates[3] or 28)) < today - timedelta(days=62 if not dates[3] else 7):
                old.unlink()

    # ---- what is known, and fresh enough to show
    def known(self):
        s, moment = self.settings, self.moment()
        today, days, stories = moment.date(), {}, {}
        for ahead in range(-1, self.MONTHS_AHEAD + 1):
            year, month = month_of(today, ahead)
            words = self.shelf.read(self.month_name(year, month))
            if words:
                days.update(church.read_month(json.loads(words), year, month))
        words = self.shelf.read(self.day_name(today))
        if words:
            stories[today] = json.loads(words)['stories']

        hidden, forecast = [], {}
        if any(today + timedelta(days=n) not in days for n in range(14)):       # or a day without its mark would pass for a day with no fast
            hidden.append(('some church days', self.church_age()))
        age = self.shelf.age(self.weather_name())
        if age is not None and age < self.WEATHER_KEEPS:
            forecast = weather.read(json.loads(self.shelf.read(self.weather_name())))
        else:
            hidden.append(('weather', age))
        ours, theirs = self.calendar_names()
        ages = {n: self.shelf.age(n) for n in ours + theirs}
        fresh = [n for n, age in ages.items() if age is not None and age < self.CALENDAR_KEEPS]
        if len(fresh) < len(ages):
            hidden.append(('some plans' if fresh else 'plans', max(ages[n] or 0 for n in ages if n not in fresh) or None))
        plans = self.events([n for n in ours if n in fresh], [n for n in theirs if n in fresh], today)
        return facts.Facts(today, days, forecast, plans, stories, (s.latitude, s.longitude, s.zone), self.missing(hidden))

    def church_age(self):
        """How long since the church calendar last answered, or None if it never has."""
        ages = [self.shelf.age(p.name) for p in self.shelf.folder.glob('church-*.json')]
        return min((a for a in ages if a is not None), default=None)

    def events(self, names, parish, today):
        """Reading a calendar with years of repeating events takes a moment, so it's done only when one changes."""
        key = today, tuple((n, self.shelf.path(n).stat().st_mtime) for n in names + parish)
        if not self._read_events or self._read_events[0] != key:
            first, last = min(today.replace(day=1), today - timedelta(days=7)), today + timedelta(days=45)
            self._read_events = key, family.read([self.shelf.read(n) for n in names], first, last, self.settings.zone, [self.shelf.read(n) for n in parish])
        return self._read_events[1]

    def missing(self, hidden):
        if not hidden:
            return None
        oldest = [age for _, age in hidden if age]
        what = ' and '.join(name for name, _ in hidden)
        if not oldest:
            return f'{what} hidden: no news yet'
        since = (self.moment() - timedelta(seconds=max(oldest))).date()
        ago = (self.moment().date() - since).days
        return f'{what} hidden: no update since ' + ('this morning' if ago == 0 else 'yesterday' if ago == 1 else facts.long_date(since))

    # ---- drawing
    def turn(self):
        """(the page whose turn it is, when it stops being true)"""
        moment, s = self.moment(), self.settings
        midnight = datetime.combine(moment.date() + timedelta(days=1), datetime.min.time(), s.zone)
        if moment.time() < s.morning:
            return 'icon', datetime.combine(moment.date(), s.morning, s.zone) + timedelta(hours=1)
        if moment.time() >= s.icon:
            return 'icon', datetime.combine(moment.date() + timedelta(days=1), s.morning, s.zone) + timedelta(hours=1)
        return ('night' if moment.time() >= s.night else 'today'), midnight

    def draw(self):
        known, (page, good_until) = self.known(), self.turn()
        if known.knows(known.today):
            told = screens.pages(known.home(), known.detail(), known.week(known.today - timedelta(days=7)), known.week(known.today + timedelta(days=7)),
                                 known.month(), known.night() if known.knows(known.today + timedelta(days=1)) else None, known.offline(known.today))
        else:                                       # without the church calendar there is no page worth showing
            age = self.church_age()
            since = None if age is None else (self.moment() - timedelta(seconds=age)).date()
            page, told = 'offline', {'offline': screens.pages_offline(known.offline(since))}
        if page not in told:
            page = 'icon'
        marks = {name: hashlib.sha256(body.encode()).hexdigest()[:16] for name, (_, body) in told.items()}
        changed = [name for name, mark in marks.items() if self.drawn.get(name) != mark or not self.path(name).exists()]
        if changed:
            self.photograph({name: told[name][1] for name in changed})
            self.drawn.update((name, marks[name]) for name in changed)
            log(f'drew {", ".join(changed)}')
        self.now = dict(page=page, good_until=int(good_until.timestamp() * 1000),
                        pages={name: dict(alt=aloud, src=f'pages/{name}.png?{marks[name]}') for name, (aloud, _) in told.items()})

    def draw_pocket(self):
        """The page for a pocket reader. It fetches only when it is put to sleep, and shows what it got until the next
        time, so from ALMANAC_NIGHT on it is given tomorrow's page: right through the night, and in the morning."""
        known = self.known()
        if self.moment().time() >= self.settings.night:
            known = known.tomorrow()
        if not known.knows(known.today):
            self.pocket_until = 0                   # nothing true to send
            return
        body = pocket.page(known.home())
        mark = hashlib.sha256(body.encode()).hexdigest()[:16]
        if self.drawn.get('pocket') != mark or not self.path('pocket').exists():
            self.photograph({'pocket': body})
            self.drawn['pocket'] = mark
            log('drew pocket')
        self.pocket_until = datetime.combine(known.today + timedelta(days=1), datetime.min.time(), self.settings.zone).timestamp()

    def up(self):
        """The page to show this minute. If the pages can't be drawn any more, yesterday's must not stay up."""
        return 'offline' if self.clock() * 1000 > self.now['good_until'] and 'offline' in self.now['pages'] else self.now['page']

    def path(self, name):
        return self.pictures / (f'{name}.bmp' if name == 'pocket' else f'{name}.png')

    def photograph(self, bodies):
        work = self.settings.data / 'work'
        shutil.rmtree(work, ignore_errors=True)
        (work / 'html').mkdir(parents=True)
        for name, body in bodies.items():
            (work / 'html' / f'{name}.html').write_text(body)
        done = subprocess.run(['node', str(HERE / 'render.js'), str(work / 'html'), str(work / 'png')], capture_output=True, text=True, timeout=300)
        if done.returncode:
            raise RuntimeError(f'render.js: {done.stderr.strip()[-600:]}')
        for line in done.stderr.splitlines():
            log(line)
        for name in bodies:
            (work / 'png' / self.path(name).name).replace(self.path(name))
        shutil.rmtree(work)

    # ---- the round
    def round(self):
        """The news is gathered to one side: when the internet hangs, each address can take half a minute to give
        up, and the pages must still turn on time with what is known."""
        if not (self.gatherer and self.gatherer.is_alive()):
            self.gatherer = threading.Thread(target=self.gather_safely, daemon=True)
            self.gatherer.start()
        self.gatherer.join(self.PATIENCE)
        try:
            self.draw()
            self.render_problem = None
        except Exception as problem:                # keep the last good page up, and say so in the health check
            if not self.render_problem:
                log(f'could not draw the pages: {type(problem).__name__}: {problem}')
            self.render_problem = type(problem).__name__
        if self.settings.pocket == 'yes':
            try:                                    # by itself, so that nothing wrong here can touch the kitchen's pages
                self.draw_pocket()
                self.pocket_problem = None
            except Exception as problem:
                if not self.pocket_problem:
                    log(f'could not draw the pocket page: {type(problem).__name__}: {problem}')
                self.pocket_problem = type(problem).__name__
        self.last_turn = self.clock()

    def gather_safely(self):
        try:
            self.gather()
            self.gather_problem = None
        except Exception as problem:
            if not self.gather_problem:
                log(f'could not gather the news: {type(problem).__name__}')       # its text could hold a secret address
            self.gather_problem = type(problem).__name__
        self.last_gathered = self.clock()

    def worries(self):
        """What whoever looks after the almanac should know, a line each. None of it is shown on the page."""
        today, found = self.moment().date(), []
        for name in [self.weather_name()] + sum(self.calendar_names(), []):
            age = self.shelf.age(name)
            if age is None or age > self.WORRY:
                found.append(f'{name}: {"never fetched" if age is None else f"last fetched {age / HOUR:.0f} hours ago"} ({self.shelf.failing.get(name, "waiting")})')
        ahead = [self.shelf.age(self.month_name(*month_of(today, n))) for n in (0, 1)]
        if None in ahead:
            found.append(f'church calendar: this month or the next is missing ({self.shelf.failing.get(self.month_name(*month_of(today, ahead.index(None))), "waiting")})')
        if self.render_problem:
            found.append(f'drawing the pages fails ({self.render_problem})')
        if self.pocket_problem:
            found.append(f'drawing the pocket page fails ({self.pocket_problem})')
        if self.gather_problem:
            found.append(f'gathering the news fails ({self.gather_problem})')
        if self.clock() - min(self.last_turn, self.last_gathered) > 15 * MINUTE:
            found.append('the almanac has stopped looking for news')
        return found


# ---------------------------------------------------------------- serving
def handler(almanac):
    class Handler(BaseHTTPRequestHandler):
        """/            the page for an iPad or any browser
           /now.json    which picture is up, all the others, and when it stops being true
           /screen.png  the picture that is up: all an e-ink display needs to fetch
           /pocket.bmp  the page for a pocket reader, if ALMANAC_POCKET is yes
           /health      200 if all is well, 503 with the reasons if not"""

        def do_GET(self):
            path, now = urlsplit(self.path).path, almanac.now
            if path == '/health':
                worries = almanac.worries()
                return self.send(503 if worries else 200, 'text/plain; charset=utf-8', ('\n'.join(worries) or 'all is well').encode() + b'\n')
            if path == '/':
                return self.send(200, 'text/html; charset=utf-8', (HERE / 'docs/index.html').read_bytes())
            if path == '/icon.png':
                return self.send(200, 'image/png', (HERE / 'docs/icon.png').read_bytes())
            if path == '/now.json' and now:
                return self.send(200, 'application/json', json.dumps(now).encode())
            if path == '/pocket.bmp' and almanac.settings.pocket == 'yes':
                if almanac.clock() < almanac.pocket_until:
                    return self.send(200, 'image/bmp', almanac.path('pocket').read_bytes())
                return self.send(503, 'text/plain', b'not ready yet\n')           # the reader then keeps the picture it has
            name = almanac.up() if path == '/screen.png' and now else (re.fullmatch(r'/pages/([a-z-]+)\.png', path) or [None, None])[1]
            if now and name in now['pages']:
                return self.send(200, 'image/png', almanac.path(name).read_bytes())
            self.send(503 if now is None else 404, 'text/plain', b'not ready yet\n' if now is None else b'no such page\n')

        def send(self, status, kind, body):
            tag = f'"{hashlib.sha256(body).hexdigest()[:16]}"'
            same = status == 200 and self.headers.get('If-None-Match') == tag       # so a display need not redraw
            self.send_response(304 if same else status)
            self.send_header('ETag', tag)
            self.send_header('Cache-Control', 'no-cache')
            if not same:
                self.send_header('Content-Type', kind)
                self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if not same:
                self.wfile.write(body)

        def log_message(self, *_):
            pass
    return Handler


def main():
    settings = Settings(os.environ)
    if sys.argv[1:] == ['health']:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{settings.port}/health', timeout=8) as answer:
                print(answer.read().decode().strip())
        except urllib.error.HTTPError as problem:
            raise SystemExit(problem.read().decode().strip())
        except OSError as problem:
            raise SystemExit(f'not answering: {type(problem).__name__}')
        return
    almanac = Almanac(settings)
    server = ThreadingHTTPServer(('', settings.port), handler(almanac))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log(f'listening on port {settings.port}; {len(settings.calendars)} family calendar(s), {len(settings.parish)} parish')
    while True:
        almanac.round()
        time.sleep(60 - time.time() % 60 + 1)       # just after each minute turns, so pages change on time


if __name__ == '__main__':
    main()
