"""The church day, from https://orthocal.info, put into the page's own words.

A month at a time is fetched and kept, months ahead, so the fasts and saints outlast a long outage.
"""
import calendar
import html
import re
from datetime import date, timedelta

SITE = 'https://orthocal.info/api'
# Which calendar a parish keeps: what ALMANAC_CHURCH may say, and where orthocal answers for it.
KINDS = {'new': 'gregorian', 'old': 'julian', 'greek': 'greek/gregorian'}


def month_address(year, month, kind='new'):
    return f'{SITE}/{KINDS[kind]}/{year}/{month}/'


def day_address(day, kind='new'):
    return f'{SITE}/{KINDS[kind]}/{day.year}/{day.month}/{day.day}/'


def read_month(answer, year, month):
    """{date: the day as orthocal tells it}. Raises if the answer isn't that whole month. The month asked for is
    the wall calendar's; on the old calendar each day in the answer carries its own church date, 13 days behind."""
    if len(answer) != calendar.monthrange(year, month)[1]:
        raise ValueError('not a whole month')
    days = {date(year, month, n): d for n, d in enumerate(answer, 1)}
    if any(d['weekday'] != (day.weekday() + 1) % 7 for day, d in days.items()):
        raise ValueError('not the month asked for')
    for d in days.values():
        d['fast_abstentions'], d['feast_level'], d['pascha_distance']       # KeyError if the service has changed
    return days


# ---------------------------------------------------------------- the great feasts
# The two lines of the heading, and a name short enough for the month. Days are fixed, or counted from Pascha.
FEASTS = {
    (1, 1): (['The Circumcision', 'of Our Lord'], 'Circumcision'),
    (1, 6): (['The Theophany', 'of Our Lord'], 'Theophany'),
    (2, 2): (['The Meeting', 'of Our Lord'], 'Meeting'),
    (3, 25): (['The Annunciation', 'of the Theotokos'], 'Annunciation'),
    (6, 24): (['The Nativity', 'of the Forerunner'], 'Forerunner'),
    (6, 29): (['Saints Peter', 'and Paul'], 'Peter & Paul'),
    (8, 6): (['The Transfiguration', 'of Our Lord'], 'Transfiguration'),
    (8, 15): (['The Dormition', 'of the Theotokos'], 'Dormition'),
    (8, 29): (['The Beheading', 'of the Forerunner'], 'Forerunner'),
    (9, 8): (['The Nativity', 'of the Theotokos'], 'Theotokos'),
    (9, 14): (['The Exaltation', 'of the Cross'], 'Holy Cross'),
    (10, 1): (['The Protection', 'of the Theotokos'], 'Protection'),
    (11, 21): (['The Entry', 'of the Theotokos'], 'Entry'),
    (12, 25): (['The Nativity', 'of Our Lord'], 'Nativity'),
}
FROM_PASCHA = {
    -7: (['Palm Sunday'], 'Palm Sunday'), 0: (['Holy Pascha'], 'Pascha'),
    39: (['The Ascension', 'of Our Lord'], 'Ascension'), 49: (['Holy Pentecost'], 'Pentecost'),
}
GREETINGS = {(12, 25): 'Christ is born! Glorify Him!', (1, 6): 'Christ is baptized! In the Jordan!'}


def feast(d):
    return FROM_PASCHA.get(d['pascha_distance']) or (d['feast_level'] >= 6 and FEASTS.get((d['month'], d['day']))) or None


def greeting(d):
    if 0 <= d['pascha_distance'] < 7:
        return 'Christ is risen! Indeed He is risen!'
    return GREETINGS.get((d['month'], d['day']))


# ---------------------------------------------------------------- the fast
def fast(d):
    """Which mark the day gets. It goes by what is given up, which orthocal lists plainly, and not by
    its wording. A great feast that falls in a fast keeps the fast's mark, since that is what the cook needs."""
    without = set(d['fast_abstentions'] or ())
    if not without:
        return 'feast' if feast(d) else 'none'
    if 'oil' in without:
        return 'strict'
    if 'fish' in without:
        return 'oil'
    return 'fish' if 'dairy' in without else 'dairy'


def fast_in_words(d):
    """(name, what it means) for the detailed day, the one page that says it."""
    without = set(d['fast_abstentions'] or ())
    if without and 'oil' in without and 'wine' not in without:
        return 'Strict fast', 'Wine is allowed'
    return {'strict': ('Strict fast', 'No fish, wine or oil'), 'oil': ('Fast day', 'Wine and oil allowed'),
            'fish': ('Fast day', 'Fish, wine and oil allowed'), 'dairy': ('No meat', 'Eggs and dairy allowed'),
            'feast': ('Feast', 'No fast today'), 'none': ('No fast', '')}[fast(d)]


# ---------------------------------------------------------------- the line under the date
SEASONS = {2: 'Pascha', 3: 'Saints Peter and Paul', 4: 'the Dormition', 5: 'the Nativity'}      # by orthocal's fast_level
NUMBERS = 'Zero One Two Three Four Five Six Seven Eight Nine Ten'.split()
# "Cheesefare Week" gives the fast away as surely as "Fast". Whole words, or Saint Valentine and John the Silent would go too.
TELLS_THE_FAST = re.compile(r'\bfast(s|ing)?\b|\blent(en)?\b|fare\b', re.I)


# Sundays known by a name, counted from Pascha.
SUNDAYS = {
    -49: 'Forgiveness Sunday', -42: 'Sunday of Orthodoxy', -35: 'Saint Gregory Palamas', -28: 'Sunday of the Holy Cross', -21: 'Saint John of the Ladder',
    -14: 'Saint Mary of Egypt', 7: 'Thomas Sunday', 14: 'Sunday of the Myrrhbearers', 21: 'Sunday of the Paralytic', 28: 'Sunday of the Samaritan Woman',
    35: 'Sunday of the Blind Man', 42: 'Sunday of the Holy Fathers', 56: 'Sunday of All Saints',
}
# orthocal lists the day's place in the year and its greatest saint together, as "feasts". These are the first kind.
A_TIME = re.compile(r'^(Eve|Day|Third Day) of|^(Sun|Satur)day |^Memorial |feast of|^Leavetaking')
A_SUNDAY = re.compile(r'\bSunday\b|Fathers|All Saints|^New Martyrs')
NOT_A_SAINT = re.compile(r'^Presanctified|^Beginning of|^(Paralytic|Samaritan Woman|Blind Man)$')     # the last are Sundays' names


def _season_ends(d):
    today = date(d['year'], d['month'], d['day'])
    if d['fast_level'] == 2:
        return today + timedelta(days=-d['pascha_distance'])
    month, day = {3: (6, 29), 4: (8, 15), 5: (12, 25)}[d['fast_level']]
    return date(today.year, month, day)


def season(d):
    """What the day is, in a few quiet words, or None. In a fasting season it counts toward the feast.
    It never names the fast: guests read this page (see README.md)."""
    if feast(d):
        return None
    quiet = lambda names, kind: [tidy(n.split(' / ')[0]) for n in names or () if kind.search(n) and not TELLS_THE_FAST.search(n)]
    titles, times = quiet(d['titles'], re.compile('')), quiet(d['feasts'], A_TIME)
    if -8 <= d['pascha_distance'] <= 6 and titles:              # Lazarus Saturday, Holy Week and Bright Week
        return titles[0]
    if d['weekday'] == 0:
        named = [SUNDAYS.get(d['pascha_distance'])] + quiet(d['feasts'], A_SUNDAY) + titles
        named = [n for n in named if n]
        if named:
            return named[0]
    if d['fast_level'] in SEASONS:
        days = (_season_ends(d) - date(d['year'], d['month'], d['day'])).days
        if days == 1:
            return f'The Eve of {SEASONS[d["fast_level"]]}'
        if days > 1:
            return f'{NUMBERS[days] if days < len(NUMBERS) else days} days until {SEASONS[d["fast_level"]]}'
    return times[0] if times else None


# ---------------------------------------------------------------- the saints
_PLAINER = [(re.compile(pattern), plain) for pattern, plain in (
    (r'\s*\([^)]*\)', ''),                                           # (1326), (4th c.)
    (r'\bSS?s?\.? (?=[A-Z])|\bSts\.? (?=[A-Z])', 'Saints '), (r'\bSt\.? (?=[A-Z])', 'Saint '), (r'\bVen\. ', 'Venerable '), (r'\bBl\. ', 'Blessed '),
    (r'\bAbp\. ', 'Archbishop '), (r'\bMetr\. (of )?', 'Metropolitan of '), (r'\bPatr\. (of )?', 'Patriarch of '),
    (r'^Trans(l?\.|lation of the|lation of) (Rel\.|Relics( \([^)]*\))?)( of)?( the)? |^Unc(\.|overing of the) (Rel\.|Relics)( of)?( the)? ', 'Relics of '),
    (r'^(The )?(Rep\.|Repose)( of)? ', ''),
    (r'^Synaxis 3 Hierarchs.*', 'Synaxis of the Three Hierarchs'),
    (r'^(The )?(Our )?(Holy )?Father(s?) among the Saints,?\s+', r'Saint\4 '),
    (r'^(The )?Our (Holy|Righteous|Venerable)( and God-bearing)? (Father|Mother)(s?)\s+', r'Saint\5 '),
    (r'^(The )?Venerable (Godbearing )?', 'Venerable '), (r'^Rt\. Blv\. ', 'Right-believing '), (r'\bGreatmartyr', 'Great Martyr'),
    (r'^Eve of (the )?', 'Eve of the '), (r'^Leavetaking (?!of )', 'Leavetaking of '), (r'\b(of|after|before) (?=(Nativity|Elevation|Exaltation|Meeting|Dormition|Ascension)$)', r'\1 the '),
    (r'^All Saints of America, All Saints of Russia$', 'All Saints of America and Russia'), (r'\b1st Six\b', 'First Six'), (r'\b3rd Finding\b', 'Third Finding'), (r'Constantinopole', 'Constantinople'),
    (r'\.$', ''),
)]


def tidy(name):
    for pattern, plain in _PLAINER:
        name = pattern.sub(plain, name)
    return ' '.join(name.split()).strip(' ,;')


def saints(d, besides=None):
    """The day's saints, the greatest first, in plain words. orthocal's summary puts the greatest first when
    it is made of saints. `besides` is left out: it's already on the page."""
    names = list(d['saints'] or ())
    ranked = [n for n in (d.get('summary_title') or '').split('; ') if n in names]
    # A saint of high rank is told as the day's "feast", such as the Protomartyr Stephen.
    feasts = [f for f in d['feasts'] or () if not A_TIME.search(f) and not A_SUNDAY.search(f)]
    told = []
    for name in ([] if feast(d) else feasts) + ranked + names:
        name = '' if TELLS_THE_FAST.search(name) or A_TIME.search(name) or NOT_A_SAINT.search(name) else tidy(name)        # "Begin Dormition Fast" is listed among the saints
        if name and name != besides and name not in told:
            told.append(name)
    return told


def chief(d):
    """The one thing to say about a day in a list."""
    if feast(d):
        return ' '.join(feast(d)[0])
    named = season(d) if d['weekday'] == 0 or -8 <= d['pascha_distance'] <= 6 else None
    told = saints(d)
    return named or (told[0] if told else season(d) or '')


# Saints for the month page. orthocal's own ranking fills a month with names and shortens them oddly, so these
# are chosen by hand: well-loved ones, few enough to keep the month calm. Add or remove freely.
WELL_KEPT = {
    (1, 2): 'St Seraphim', (1, 14): 'St Nino', (1, 17): 'St Anthony', (1, 25): 'St Gregory', (1, 30): '3 Hierarchs',
    (2, 3): 'St Simeon', (2, 5): 'St Agatha', (3, 9): '40 Martyrs', (3, 17): 'St Patrick', (3, 31): 'St Innocent',
    (4, 1): 'St Mary', (4, 23): 'St George', (4, 25): 'St Mark', (5, 8): 'St John', (5, 21): 'St Helen',
    (6, 11): 'St Barnabas', (6, 30): 'Apostles', (7, 2): 'St John', (7, 15): 'St Vladimir', (7, 17): 'St Marina',
    (7, 20): 'St Elijah', (7, 22): 'Magdalene', (7, 25): 'St Anna', (8, 9): 'St Herman', (9, 9): 'St Anna',
    (9, 17): 'St Sophia', (9, 26): 'St John', (10, 6): 'St Thomas', (10, 18): 'St Luke', (10, 26): 'St Demetrius',
    (11, 8): 'St Michael', (11, 13): 'Chrysostom', (11, 16): 'St Matthew', (11, 24): 'St Catherine', (11, 30): 'St Andrew',
    (12, 4): 'St Barbara', (12, 6): 'St Nicholas', (12, 12): 'St Spyridon', (12, 13): 'St Herman', (12, 27): 'St Stephen',
}


def short(d):
    """A name for the month: every great feast, and a few saints."""
    return feast(d)[1] if feast(d) else WELL_KEPT.get((d['month'], d['day']), '')


# ---------------------------------------------------------------- readings and a life
def readings(d):
    """The Epistle and Gospel (or the Old Testament on a Lenten weekday), written as 'Hebrews 8:7–13'."""
    kept = [d['readings'][i] for i in d['abbreviated_reading_indices'] if i < len(d['readings'])]
    return [re.sub(r'(?<=\d)-(?=\d)', '–', re.sub(r'(\d)\.(?=\d)', r'\1:', r['display'])) for r in kept]


def life(stories, names, room=210):
    """(saint, a sentence or two) from the first of `names` whose life says something, or None."""
    for name in names:
        for story in stories or ():
            if tidy(story['title']) != name:
                continue
            words = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', story['story'])).split()).lstrip('“"‘ ')
            words = re.sub(r'\s+([,.;:])', r'\1', words)
            sentences = re.findall(r'.+?(?<!\bSt)(?<!\bSts)(?<!\bMatt)(?<!\bca)(?<!\bch)(?<!\bc)(?<!\bMt)(?<!\bDr)[.!?]["”’]?(?=\s+[“"‘]?[A-Z]|$)', words)
            told = ''
            for sentence in sentences:
                if re.search(r'\bsee\b|commemorated', sentence, re.I):         # "See Matthew ch. 2", "His main commemoration is..."
                    continue
                if told and len(told) + len(sentence) > room:
                    break
                told = f'{told} {sentence.strip()}'.strip()
            if told and len(told) <= room * 1.4:
                return name, told
    return None
