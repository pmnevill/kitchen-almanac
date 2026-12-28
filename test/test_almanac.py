"""Everything but the look of the pages:  python3 -m unittest discover test        (no network; a few seconds)

The church facts are a real month from orthocal.info. The forecast and plans are made up.
"""
import json
import os
import re
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import almanac  # noqa: E402
import church  # noqa: E402
import family  # noqa: E402
import sun  # noqa: E402
import weather  # noqa: E402

ZONE = ZoneInfo('America/Chicago')
JANUARY = json.loads((HERE / 'data/orthocal-2022-01.json').read_text())


def month(year, number):
    """A plain month in orthocal's shape, for the months around the real one."""
    days, day = [], date(year, number, 1)
    while day.month == number:
        days.append(dict(JANUARY[25], year=year, month=number, day=day.day, weekday=(day.weekday() + 1) % 7, feast_level=0, titles=None, feasts=None,
                         pascha_distance=(day - date(2022, 4, 24)).days, fast_level=0, fast_abstentions=[]))
        day += timedelta(days=1)
    return days


def forecast(first, days=8, code=0, chance=0, **odd):
    """`odd` changes some hours: {hour: code}, e.g. h3=61."""
    times = [datetime(first.year, first.month, first.day) + timedelta(hours=h) for h in range(24 * days)]
    codes = [odd.get(f'h{t.hour}', code) for t in times]
    return dict(hourly=dict(time=[t.strftime('%Y-%m-%dT%H:%M') for t in times], temperature_2m=[30.4 + t.hour for t in times], weather_code=codes,
                            precipitation_probability=[90 if c > 48 else chance for c in codes], is_day=[int(7 <= t.hour < 18) for t in times]),
                daily=dict(time=[(first + timedelta(days=d)).isoformat() for d in range(days)], temperature_2m_max=[53.6] * days, temperature_2m_min=[-4.4] * days))


def ics(*events):
    return 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//\r\n' + ''.join(
        f'BEGIN:VEVENT\r\nUID:{i}\r\nDTSTAMP:20220101T000000Z\r\n' + '\r\n'.join(e.split('|')) + '\r\nEND:VEVENT\r\n' for i, e in enumerate(events)) + 'END:VCALENDAR\r\n'


PLANS = ics('SUMMARY:Piano lesson|DTSTART;TZID=America/Chicago:20220103T160000|DTEND;TZID=America/Chicago:20220103T170000|RRULE:FREQ=WEEKLY',
            'SUMMARY:Dentist|DTSTART:20220111T161500Z|DTEND:20220111T170000Z',
            'SUMMARY:Grandparents visit|DTSTART;VALUE=DATE:20220105|DTEND;VALUE=DATE:20220109',
            'SUMMARY:A surprise|CLASS:PRIVATE|DTSTART;VALUE=DATE:20220106|DTEND;VALUE=DATE:20220107',
            'SUMMARY:Called off|STATUS:CANCELLED|DTSTART;VALUE=DATE:20220106|DTEND;VALUE=DATE:20220107')


class Church(unittest.TestCase):
    days = church.read_month(JANUARY, 2022, 1)

    def at(self, n, **changes):
        return dict(self.days[date(2022, 1, n)], **changes)

    def test_fasts(self):
        self.assertEqual([church.fast(self.at(n)) for n in (1, 2, 5, 6, 7, 12)], ['feast', 'none', 'strict', 'feast', 'fish', 'strict'])
        self.assertEqual(church.fast(self.at(3, fast_abstentions=['meat', 'fish', 'dairy', 'eggs'])), 'oil')
        self.assertEqual(church.fast(self.at(3, fast_abstentions=['meat'])), 'dairy')
        # A great feast on a fast day shows the fast: that is what the cook needs.
        self.assertEqual(church.fast(self.at(6, fast_abstentions=['meat', 'dairy', 'eggs'])), 'fish')

    def test_names_of_days(self):
        def sunday(**d):
            return self.at(16, weekday=0, **d)
        self.assertEqual(church.season(sunday(pascha_distance=21, feasts=None, titles=['4th Sunday of Pascha'])), 'Sunday of the Paralytic')
        self.assertEqual(church.season(sunday(pascha_distance=240, feasts=['Sunday before Nativity'])), 'Sunday before the Nativity')
        self.assertEqual(church.season(self.at(4, feasts=['Leavetaking Exaltation'])), 'Leavetaking of the Exaltation')
        self.assertEqual(church.season(self.at(4, feasts=['Leavetaking of Pascha / Forefeast of Ascension'])), 'Leavetaking of Pascha')
        self.assertEqual(church.saints(self.at(4, feasts=None, summary_title='', saints=['Presanctified Liturgy', 'Samaritan Woman', 'St Nina'])), ['Saint Nina'])

    def test_saints_with_fast_or_lent_in_their_names(self):
        names = ['Hieromartyr Valentine, Bishop of Interamna', 'St John the Silent', 'St John the Faster', 'Begin Dormition Fast']
        self.assertEqual(church.saints(self.at(4, feasts=None, summary_title='', saints=names)),
                         ['Hieromartyr Valentine, Bishop of Interamna', 'Saint John the Silent', 'Saint John the Faster'])

    def test_season_counts_and_never_names_the_fast(self):
        december = self.at(3, month=12, day=21, fast_level=5, fast_abstentions=['meat'], feasts=None, titles=['Tuesday of the 27th week after Pentecost'])
        self.assertEqual(church.season(december), 'Four days until the Nativity')
        self.assertEqual(church.season(dict(december, day=24)), 'The Eve of the Nativity')
        self.assertEqual(church.season(dict(december, month=11, day=20)), '35 days until the Nativity')
        lent = self.at(3, month=3, day=7, fast_level=2, pascha_distance=-48, titles=['Monday of the First Week of Lent'], feasts=['Beginning of the Great Fast'])
        self.assertEqual(church.season(lent), '48 days until Pascha')
        self.assertEqual(church.season(dict(lent, pascha_distance=-2, titles=['Great and Holy Friday'], feasts=None)), 'Great and Holy Friday')
        cheese = dict(lent, fast_level=1, pascha_distance=-52, titles=['Cheesefare Thursday'], feasts=None)
        self.assertIsNone(church.season(cheese))
        self.assertNotRegex(' '.join(church.saints(dict(cheese, saints=['Begin Dormition Fast', 'Martyr Conon'], summary_title=''))), '(?i)fast')

    def test_names_are_plain(self):
        for told, plain in {'Our Father among the Saints Basil the Great (379).': 'Saint Basil the Great', 'St Gregory of Nyssa': 'Saint Gregory of Nyssa',
                            'Our Holy Father Peter, Metropolitan of Moscow (1326)': 'Saint Peter, Metropolitan of Moscow',
                            'Ven. Melania the Younger of Rome': 'Venerable Melania the Younger of Rome', 'Transl. Relics of St John Chrysostom': 'Relics of Saint John Chrysostom',
                            'SS Cyril and Methodius, Apostles to the Slavs': 'Saints Cyril and Methodius, Apostles to the Slavs',
                            'Greatmartyr Anastasia and Companions': 'Great Martyr Anastasia and Companions'}.items():
            self.assertEqual(church.tidy(told), plain)

    def test_readings(self):
        self.assertEqual(church.readings(self.at(3)), ['Hebrews 3:5–11, 17–19', 'Luke 19:37–44'])

    def test_life(self):
        stories = [dict(title='St One', story='<p>See Matthew ch. 2.</p>'), dict(title='St Two (300)', story='<p>“He was a friend of St. John. He wept. ' + 'Long ' * 60 + '.</p>')]
        self.assertEqual(church.life(stories, ['Saint One', 'Saint Two']), ('Saint Two', 'He was a friend of St. John. He wept.'))
        self.assertIsNone(church.life([], ['Saint One']))

    def test_old_calendar(self):
        """On the old calendar January 7 on the wall is December 25 in church."""
        answer = [dict(d, month=12, day=n + 18) if n <= 13 else dict(d, day=n - 13) for n, d in enumerate(JANUARY, 1)]
        days = church.read_month(answer, 2022, 1)
        self.assertEqual(church.feast(dict(days[date(2022, 1, 7)], feast_level=8))[0], ['The Nativity', 'of Our Lord'])

    def test_a_wrong_answer_is_refused(self):
        for answer in (JANUARY[:-1], [dict(d, weekday=(d['weekday'] + 1) % 7) for d in JANUARY]):
            with self.assertRaises(ValueError):
                church.read_month(answer, 2022, 1)


class Sky(unittest.TestCase):
    def look(self, **more):
        return weather.read(forecast(date(2022, 1, 3), **more))['2022-01-03']

    def test_a_day(self):
        day = self.look()
        self.assertEqual((day['sky'], day['words'], day['high'], day['low']), ('sunny', 'Sunny', 54, -4))
        self.assertEqual(day['hours'], [('Morning', 'sunny', 38), ('Midday', 'sunny', 42), ('Afternoon', 'sunny', 46), ('Night', 'night', 51)])

    def test_rain_must_matter(self):
        self.assertEqual(self.look(h3=61, h4=61, h5=61)['sky'], 'sunny')         # before anyone is up
        self.assertEqual(self.look(h14=61)['sky'], 'sunny')                       # one hour
        self.assertEqual(self.look(h14=73, h15=73, h16=73)['words'], 'Snow')

    def test_half_an_answer_is_refused(self):
        with self.assertRaises((ValueError, KeyError)):
            weather.read({'error': True, 'reason': 'no'})


class Sun(unittest.TestCase):
    def test_against_published_times(self):
        """timeanddate.com and the U.S. Naval Observatory give 7:17 and 4:32 for New York at the 2026 winter solstice."""
        self.assertEqual(sun.times(date(2026, 12, 21), 40.7128, -74.006, ZoneInfo('America/New_York')), ('7:17', '4:32'))
        self.assertEqual(sun.times(date(2026, 6, 21), 51.5074, -0.1278, ZoneInfo('Europe/London')), ('4:43', '9:22'))


class Family(unittest.TestCase):
    events = family.read([PLANS], date(2022, 1, 1), date(2022, 1, 31), ZONE)

    def test_days(self):
        self.assertEqual(family.on(self.events, date(2022, 1, 3)), ['Piano lesson, 4:00'])
        self.assertEqual(family.on(self.events, date(2022, 1, 11)), ['Dentist, 10:15'])            # given in UTC
        self.assertEqual(family.on(self.events, date(2022, 1, 5)), ['Grandparents visit'])
        self.assertEqual(family.on(self.events, date(2022, 1, 6)), [])                             # private, called off, or told already
        self.assertEqual(family.on(self.events, date(2022, 1, 8), first=True), ['Grandparents visit'])
        self.assertEqual(family.on(self.events, date(2022, 1, 9), first=True), [])                 # an all-day event ends the morning after

    def test_routine(self):
        self.assertEqual({e['title'] for e in self.events if not e['routine']}, {'Dentist', 'Grandparents visit'})

    def test_a_parish_calendar(self):
        parish = ics('SUMMARY:Great Vespers|DTSTART;TZID=America/Chicago:20220103T090000', 'SUMMARY:Piano lesson|DTSTART;TZID=America/Chicago:20220103T160000',
                     'SUMMARY:Strict Fast|DTSTART;VALUE=DATE:20220103', 'SUMMARY:Great Lent|DTSTART;VALUE=DATE:20220103',
                     'SUMMARY:Lenten supper|DTSTART;TZID=America/Chicago:20220103T180000', 'SUMMARY:Pancake breakfast|DTSTART;VALUE=DATE:20220103')
        events = family.read([PLANS], date(2022, 1, 3), date(2022, 1, 3), ZONE, [parish])
        self.assertEqual(family.on(events, date(2022, 1, 3)), ['Piano lesson, 4:00', 'Pancake breakfast', 'Great Vespers, 9:00', 'Lenten supper, 6:00'])

    def test_a_parish_tells_the_fast_in_many_ways(self):
        notes = ('Fish, Wine & Oil Allowed', 'Wine and oil', 'Abstain from meat', 'Xerophagy', 'No meat', 'Cheesefare Week', 'Strict', 'Oil permitted')
        plans = ('Fish fry', 'Cheese making class', 'Saint Valentine')
        parish = ics(*[f'SUMMARY:{name}|DTSTART;VALUE=DATE:20220103' for name in notes + plans])
        self.assertEqual({e['title'] for e in family.read([], date(2022, 1, 3), date(2022, 1, 3), ZONE, [parish])}, set(plans))

    def test_a_spoiled_event_does_not_cost_the_rest(self):
        plans = ics('SUMMARY:Dentist|DTSTART;TZID=America/Chicago:20220103T101500', 'SUMMARY:No start', 'SUMMARY:Bad start|DTSTART:soon',
                    'SUMMARY:Two rules|DTSTART;TZID=America/Chicago:20220103T120000|RRULE:FREQ=WEEKLY|RRULE:FREQ=MONTHLY')
        events = family.read([plans], date(2022, 1, 3), date(2022, 1, 3), ZONE)
        self.assertEqual([(e['title'], e['routine']) for e in events], [('Dentist', False), ('Two rules', True)])

    def test_a_late_evening_stays_on_its_day(self):
        party = family.read([ics('SUMMARY:Party|DTSTART;TZID=America/Chicago:20220107T200000|DTEND;TZID=America/Chicago:20220108T010000')], date(2022, 1, 8), date(2022, 1, 9), ZONE)
        self.assertEqual(party, [])


class Running(unittest.TestCase):
    """The whole round, with the clock, the network and the camera pretended."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.time = datetime(2022, 1, 5, 9, 0, tzinfo=ZONE)
        self.down, self.asked, self.photographs = set(), [], []
        self.settings = almanac.Settings({'TZ': 'America/Chicago', 'ALMANAC_LATITUDE': '39.5', 'ALMANAC_LONGITUDE': '-98.35', 'ALMANAC_DATA': folder.name,
                                          'ALMANAC_CALENDARS': 'webcal://plans.example/secret-word/basic.ics'})
        self.said = []
        for name, stand_in in (('fetch', self.fetch), ('log', self.said.append)):
            real = getattr(almanac, name)
            setattr(almanac, name, stand_in)
            self.addCleanup(setattr, almanac, name, real)
        self.almanac = self.start()

    def start(self):
        made = almanac.Almanac(self.settings, clock=lambda: self.time.timestamp())

        def photograph(bodies):
            self.photographs.append(sorted(bodies))
            self.bodies = getattr(self, 'bodies', {}) | bodies
            for name in bodies:
                made.path(name).write_bytes(b'picture of ' + name.encode())
        made.photograph = photograph
        return made

    def fetch(self, address):
        self.asked.append(address)
        kind = 'weather' if 'open-meteo' in address else 'church' if 'orthocal' in address else 'plans'
        if kind in self.down:
            raise urllib.error.URLError(f'no route to {address}')
        if kind == 'weather':
            return json.dumps(forecast(self.time.date()))
        if kind == 'plans':
            return PLANS
        numbers = [int(n) for n in re.findall(r'/(\d+)', address)]
        if len(numbers) == 3:
            return json.dumps(dict(stories=[]))
        return json.dumps(JANUARY if numbers == [2022, 1] else month(*numbers))

    def later(self, **more):
        self.time += timedelta(**more)
        self.almanac.round()

    def test_a_good_day(self):
        self.almanac.round()
        self.assertEqual(self.almanac.now['page'], 'today')
        self.assertEqual(self.almanac.worries(), [])
        page = self.bodies['today']
        for words in ('ednesday', 'Eve of the Theophany', 'Grandparents visit', '54°', 'Apollinaria of Egypt'):
            self.assertIn(words, page)
        self.assertNotRegex(re.sub('<[^>]+>', ' ', page), r'(?i)strict|\bfast')      # guests read this page
        self.assertNotIn('hidden', page)
        self.assertIn('Strict fast', self.bodies['today-detail'])
        self.assertIn('Dentist', self.bodies['month'])
        self.assertNotIn('Piano', self.bodies['month'])

    def test_drawn_only_when_something_changes(self):
        self.almanac.round()
        for _ in range(3):
            self.later(minutes=10)
        self.assertEqual(len(self.photographs), 1)
        self.later(days=1)
        self.assertEqual(len(self.photographs), 2)

    def test_the_day_takes_its_turns(self):
        self.almanac.round()
        turns = []
        for hour in (19, 20, 22, 25, 29):
            self.time = datetime(2022, 1, 5, tzinfo=ZONE) + timedelta(hours=hour)
            self.almanac.round()
            turns.append(self.almanac.now['page'])
        self.assertEqual(turns, ['today', 'night', 'icon', 'icon', 'today'])
        self.assertIn('hursday, January 6', re.sub('<[^>]+>', '', self.bodies['today']))
        self.assertIn('The Theophany', self.bodies['today'])

    def test_old_news_is_never_shown(self):
        self.almanac.round()
        self.down = {'weather', 'plans', 'church'}
        self.later(hours=7)
        self.assertIn('54°', self.bodies['today'])                               # seven hours old still holds
        self.assertEqual(len(self.almanac.worries()), 2)                          # but the health check has spoken
        self.later(hours=18)
        self.assertNotIn('54°', self.bodies['today'])
        self.assertNotIn('Grandparents', self.bodies['today'])
        self.assertIn('weather and plans hidden: no update since yesterday', self.bodies['today'])
        self.assertIn('Sunrise', self.bodies['today'])
        self.later(days=40)                                                       # the church calendar was kept months ahead
        self.assertEqual(self.almanac.now['page'], 'today')
        self.assertIn('February 15', self.bodies['today'].replace('<span class="figures">', '').replace('</span>', ''))
        self.later(days=90)
        self.assertEqual(self.almanac.now['page'], 'offline')
        self.down = set()
        self.later(minutes=6)
        self.assertEqual((self.almanac.now['page'], self.almanac.worries()), ('today', []))

    def test_a_restart_during_an_outage(self):
        self.almanac.round()
        self.down = {'weather', 'plans', 'church'}
        self.time += timedelta(hours=2)
        self.almanac = self.start()
        self.almanac.round()
        self.assertIn('Grandparents visit', self.bodies['today'])

    def test_first_start_with_no_network(self):
        self.down = {'weather', 'plans', 'church'}
        self.almanac.round()
        self.assertEqual(self.almanac.now['page'], 'offline')

        self.assertIn('no news from home yet', self.bodies['offline'])

    def test_the_psalm_page_tells_the_day_the_news_stopped(self):
        self.almanac.round()
        self.down = {'weather', 'plans', 'church'}
        for days in (140, 1, 1):
            self.later(days=days)
            self.assertEqual(self.almanac.now['page'], 'offline')
            self.assertIn('since January 5', re.sub('<[^>]+>', '', self.bodies['offline']))
        self.assertEqual(len(self.photographs), 1)                                # the one drawn on the last good day still serves

    def test_a_new_setting_never_shows_the_old_news(self):
        self.almanac.round()
        self.settings.units, self.settings.calendars = 'celsius', []
        self.down = {'weather'}
        self.time += timedelta(minutes=5)
        self.almanac = self.start()
        self.almanac.round()
        self.assertNotIn('54°', self.bodies['today'])
        self.assertIn('weather hidden', self.bodies['today'])
        self.assertEqual([p.name for p in (self.settings.data / 'news').iterdir() if not p.name.startswith('church')], [])      # and the old is thrown away

    def test_a_full_disk_leaves_the_page_up(self):
        self.almanac.round()
        before = self.almanac.now

        def full(*_, **__):
            raise OSError(28, 'No space left on device')
        real, Path.write_text = Path.write_text, full
        self.addCleanup(setattr, Path, 'write_text', real)
        self.later(hours=2)
        self.assertEqual(self.almanac.now['page'], before['page'])
        self.later(hours=6)
        self.assertIn('OSError', ' '.join(self.almanac.worries()))

    def test_pages_turn_on_time_when_the_internet_hangs(self):
        self.almanac.round()
        hang = threading.Event()

        def hanging(_):
            hang.wait()
            raise TimeoutError
        almanac.fetch = hanging
        self.addCleanup(lambda: (hang.set(), self.almanac.gatherer.join()))
        self.almanac.PATIENCE = .05
        self.time = datetime(2022, 1, 5, 20, 0, tzinfo=ZONE)
        self.almanac.round()
        self.assertEqual(self.almanac.now['page'], 'night')
        self.later(minutes=20)
        self.assertIn('the almanac has stopped looking for news', self.almanac.worries())

    def test_a_clock_that_was_wrong(self):
        self.time += timedelta(days=400)
        self.almanac.round()
        self.time -= timedelta(days=400)
        self.asked.clear()
        self.almanac.round()
        self.assertTrue(any('open-meteo' in a for a in self.asked))
        self.assertTrue(any('plans' in a for a in self.asked))
        self.assertIn('54°', self.bodies['today'])

    def test_a_missing_church_month_is_told(self):
        self.time = datetime(2022, 1, 29, 9, 0, tzinfo=ZONE)
        self.almanac.round()
        self.assertNotIn('hidden', self.bodies['today'])
        (self.settings.data / 'news' / 'church-new-2022-02.json').unlink()
        self.down = {'church'}
        self.later(minutes=1)
        self.assertIn('some church days hidden', self.bodies['today'])

    def test_the_calendar_address_is_never_told(self):
        self.down = {'plans'}
        self.almanac.round()
        told = ' '.join(self.said + self.almanac.worries() + [str(p) for p in self.settings.data.rglob('*')]) + ''.join(self.bodies.values())
        self.assertNotIn('secret-word', told)
        self.assertTrue(any(a.startswith('https://plans.example/secret-word') for a in self.asked))

    def pocket(self):
        self.settings.pocket = 'yes'
        self.almanac.round()
        return self.bodies.get('pocket', '')

    def test_the_pocket_page_is_only_drawn_when_asked_for(self):
        self.almanac.round()
        self.assertNotIn('pocket', self.bodies)
        self.assertIn('January 5', self.pocket().replace('<span class="figures">', '').replace('</span>', ''))
        self.assertNotIn('pocket', self.almanac.now['pages'])
        self.assertNotRegex(re.sub('<[^>]+>', ' ', self.bodies['pocket']), r'(?i)strict|\bfast')

    def test_the_pocket_is_given_tomorrow_in_the_evening(self):
        self.assertIn('ednesday', self.pocket())
        self.later(hours=11)                                                        # 20:00
        self.assertIn('hursday', self.bodies['pocket'])
        self.assertEqual(datetime.fromtimestamp(self.almanac.pocket_until, ZONE), datetime(2022, 1, 7, tzinfo=ZONE))
        drawn = len(self.photographs)
        self.later(hours=5)                                                         # past midnight it is the same day's page
        self.assertNotIn(['pocket'], self.photographs[drawn:])

    def test_the_pocket_is_given_nothing_rather_than_something_old(self):
        self.down = {'church'}
        self.pocket()
        self.assertNotIn('pocket', self.bodies)
        self.assertEqual(self.almanac.pocket_until, 0)

    def test_a_fault_in_the_pocket_page_leaves_the_kitchen_alone(self):
        self.almanac.draw_pocket = lambda: 1 / 0
        self.pocket()
        self.assertEqual(self.almanac.now['page'], 'today')
        self.assertIsNone(self.almanac.render_problem)
        self.assertEqual(self.almanac.worries(), ['drawing the pocket page fails (ZeroDivisionError)'])

    def test_failed_drawing_keeps_the_last_page(self):
        self.almanac.round()
        before = self.almanac.now

        def broken(_):
            raise RuntimeError('no camera')
        self.almanac.photograph = broken
        self.later(days=1)
        self.assertEqual(self.almanac.now, before)
        self.assertIn('drawing the pages fails (RuntimeError)', self.almanac.worries())

    def test_serving(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), almanac.handler(self.almanac))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path, **headers):
            try:
                with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{server.server_port}{path}', headers=headers)) as answer:
                    return answer.status, answer.read(), answer.headers
            except urllib.error.HTTPError as problem:
                return problem.code, problem.read(), problem.headers
        self.assertEqual(get('/screen.png')[0], 503)
        self.assertEqual(get('/health')[0], 503)
        self.almanac.round()
        self.assertEqual(get('/health')[0], 200)
        status, picture, headers = get('/screen.png')
        self.assertEqual((status, picture), (200, b'picture of today'))
        self.assertEqual(get('/screen.png', **{'If-None-Match': headers['ETag']})[0], 304)
        self.time += timedelta(days=1)                                             # and nothing has been drawn since
        self.assertEqual(get('/screen.png')[1], b'picture of offline')
        self.time -= timedelta(days=1)
        news = json.loads(get('/now.json')[1])
        self.assertEqual(get('/' + news['pages']['month']['src'])[1], b'picture of month')
        self.assertIn(b'Kitchen almanac', get('/')[1])
        self.assertEqual(get('/pocket.bmp')[0], 404)                                # not asked for in the settings
        self.pocket()
        status, picture, headers = get('/pocket.bmp')
        self.assertEqual((status, picture, headers['Content-Type']), (200, b'picture of pocket', 'image/bmp'))
        self.time += timedelta(days=1)
        self.assertEqual(get('/pocket.bmp')[0], 503)                                # the reader keeps what it has
        self.time -= timedelta(days=1)
        for path in ('/pages/../almanac.py', '/pages/nothing.png', '/.env', '/news/weather.json'):
            self.assertEqual(get(path)[0], 404, path)


class Setting(unittest.TestCase):
    good = {'TZ': 'America/Chicago', 'ALMANAC_LATITUDE': '39.5', 'ALMANAC_LONGITUDE': '-98.35'}

    def test_defaults(self):
        self.assertEqual(almanac.Settings(self.good).calendars, [])

    def test_mistakes_are_explained(self):
        for wrong in ({'TZ': ''}, {'TZ': 'America/Chicgo'}, {'ALMANAC_LATITUDE': '395'}, {'ALMANAC_LATITUDE': 'north'}, {'ALMANAC_CHURCH': 'ancient'}, {'ALMANAC_NIGHT': '8pm'}, {'ALMANAC_ICON': '19:00'}, {'ALMANAC_POCKET': 'maybe'}, {'ALMANAC_CALENDARS': 'my-secret'}):
            with self.subTest(wrong), self.assertRaises(SystemExit) as told:
                almanac.Settings(self.good | wrong)
            self.assertNotIn('my-secret', str(told.exception))


if __name__ == '__main__':
    unittest.main()
