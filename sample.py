"""Sample facts for the screens, until they come from the live calendar and forecast.

The fasts, feasts, saints and readings are the real ones for December 2026, from https://orthocal.info
(Orthodox Church in America). The weather, sunrise and family events are made up.
"""


def d(day, n, fast, **more):
    return dict(day=day, n=n, fast=fast, **more)


WEEK_21 = [
    d('Mon', 21, 'strict', sky='sunny', high=44),
    d('Tue', 22, 'oil', sky='partly', high=49),
    d('Wed', 23, 'strict', sky='rain', high=41),
    d('Thu', 24, 'strict', sky='cloudy', high=36),
    d('Fri', 25, 'feast', sky='clear', high=38, name='Nativity'),
    d('Sat', 26, 'none', sky='snow', high=31),
    d('Sun', 27, 'none', sky='cloudy', high=50),
]
TODAY = dict(
    weekday='Monday', date='December 21', season='Nativity Fast · day 37 of 40',
    now=dict(sky='sunny', temp=44, words='Mostly sunny', low=27, sunset='5:00'),
    week=WEEK_21,
    events=[('Mon 21', ['Piano lesson, 4:00', 'Story night']), ('Wed 23', ['Library books due'])],
    saints=['Saint Peter, Metropolitan of Moscow', 'Martyr Juliana of Nicomedia'],
    detail=dict(
        hours=[('Morning', 'sunny', 31), ('Midday', 'sunny', 40), ('Afternoon', 'partly', 44), ('Night', 'night', 27)],
        sunrise='7:30',
        events=['Piano lesson, 4:00', 'Story night'],
        readings=['Hebrews 8:7–13', 'Mark 9:42–10:1'],
        saints=['Martyr Juliana of Nicomedia', 'Saint Peter, Metropolitan of Moscow', 'Saint Procopius of Vyatka'],
        life='She would not marry a man who served the old gods, and died for Christ in the year 304.',
    ),
)
BUSY = {**TODAY, 'events': [('Mon 21', ['Piano lesson, 4:00', 'Story night']), ('Tue 22', ['Dentist, 10:15'])], 'more': 5}

FEAST = dict(
    weekday='Friday', date='December 25', feast=['The Nativity', 'of Our Lord'],
    now=dict(sky='clear', temp=38, words='Clear and cold', low=22, sunset='5:00'),
    week=[
        d('Fri', 25, 'feast', sky='clear', high=38, name='Nativity'),
        d('Sat', 26, 'none', sky='snow', high=31),
        d('Sun', 27, 'none', sky='cloudy', high=50),
        d('Mon', 28, 'none', sky='partly', high=47),
        d('Tue', 29, 'none', sky='rain', high=43),
        d('Wed', 30, 'none', sky='cloudy', high=39),
        d('Thu', 31, 'none', sky='snow', high=31),
    ],
    events=[('Sun 27', ['Lunch with friends, 1:00']), ('Mon 28', ['Piano lesson, 4:00', 'Story night'])],
    saints_heading='Today', saints=['Christ is born! Glorify Him!', 'Fast-free until January 4'],
)
NO_WEATHER = dict(
    weekday='Thursday', date='December 24', season='Nativity Fast · day 40 of 40',
    week=[
        d('Thu', 24, 'strict'), d('Fri', 25, 'feast', name='Nativity'), d('Sat', 26, 'none'), d('Sun', 27, 'none'),
        d('Mon', 28, 'none'), d('Tue', 29, 'none'), d('Wed', 30, 'none'),
    ],
    events=[('Sun 27', ['Lunch with friends, 1:00']), ('Mon 28', ['Piano lesson, 4:00', 'Story night']), ('Wed 30', ['Library books due'])],
    saints=['Eve of the Nativity of Christ', 'Virgin Martyr Eugenia of Rome'],
    note='weather hidden: no update since yesterday',
)

WEEK_PAST = [
    d('Mon', 14, 'strict', saint='Martyrs Thyrsus and Leucius', events=['Piano lesson, 4:00', 'Story night']),
    d('Tue', 15, 'oil', saint='Hieromartyr Eleutherius'),
    d('Wed', 16, 'strict', saint='Prophet Haggai', events=['Library books due']),
    d('Thu', 17, 'oil', saint='Prophet Daniel and the Three Youths'),
    d('Fri', 18, 'strict', saint='Martyr Sebastian of Rome'),
    d('Sat', 19, 'fish', saint='Martyr Boniface'),
    d('Sun', 20, 'oil', saint='Sunday before the Nativity', events=['Lunch with friends, 1:00']),
]
WEEK_TO_COME = [
    d('Mon', 28, 'none', saint='The 20,000 Martyrs of Nicomedia', events=['Piano lesson, 4:00', 'Story night']),
    d('Tue', 29, 'none', saint='The Holy Innocents', events=['Dentist, 10:15']),
    d('Wed', 30, 'none', saint='Martyr Anysia of Thessalonica', events=['Library books due']),
    d('Thu', 31, 'none', saint='Saint Melania the Younger'),
    d('Fri', 1, 'feast', saint='The Circumcision of Our Lord'),
    d('Sat', 2, 'none', saint='Saint Seraphim of Sarov'),
    d('Sun', 3, 'none', saint='Sunday before Theophany', events=['Lunch with friends, 1:00']),
]

_STRICT, _OIL, _FISH = (2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 24), (1, 3, 8, 10, 15, 17, 20, 22), (5, 6, 12, 13, 19)
MONTH = dict(
    name='December', beside='The Nativity Fast ends on the 24th', today=21,
    first_weekday=2, length=31, length_before=30,       # December 2026 starts on a Tuesday
    fasts={25: 'feast', **dict.fromkeys(_STRICT, 'strict'), **dict.fromkeys(_OIL, 'oil'), **dict.fromkeys(_FISH, 'fish')},
    saints={4: 'St Barbara', 6: 'St Nicholas', 12: 'St Spyridon', 13: 'St Herman', 25: 'Nativity', 27: 'St Stephen'},
    events={10: 'Eye exam, 2:00', 29: 'Dentist, 10:15'},
)

NIGHT = dict(date='Monday, December 21', saint='Great Martyr Anastasia', sky='partly', words='Partly cloudy, 49°', fast='oil', fast_words='Wine and oil')
OFFLINE = dict(verse=['This is the day which the Lord hath made;', 'we will rejoice and be glad in it.'], where='Psalm 117:24',
               note='no news from home since Tue 5:00 a.m.')
