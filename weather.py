"""The forecast, from Open-Meteo (https://open-meteo.com): free for a household, no account or key. Data CC BY 4.0."""
from collections import Counter
from urllib.parse import urlencode

DAYTIME = range(8, 21)          # the hours that decide what a day looks like
HOURS = (('Morning', 8), ('Midday', 12), ('Afternoon', 16), ('Night', 21))

# World Meteorological Organization weather code: (picture, words)
CODES = {
    0: ('sunny', 'Sunny'), 1: ('sunny', 'Mostly sunny'), 2: ('partly', 'Partly cloudy'), 3: ('cloudy', 'Cloudy'),
    45: ('cloudy', 'Fog'), 48: ('cloudy', 'Freezing fog'),
    51: ('rain', 'Light drizzle'), 53: ('rain', 'Drizzle'), 55: ('rain', 'Drizzle'), 56: ('rain', 'Freezing drizzle'), 57: ('rain', 'Freezing drizzle'),
    61: ('rain', 'Light rain'), 63: ('rain', 'Rain'), 65: ('rain', 'Heavy rain'), 66: ('rain', 'Freezing rain'), 67: ('rain', 'Freezing rain'),
    71: ('snow', 'Light snow'), 73: ('snow', 'Snow'), 75: ('snow', 'Heavy snow'), 77: ('snow', 'Snow'),
    80: ('rain', 'Showers'), 81: ('rain', 'Showers'), 82: ('rain', 'Heavy showers'), 85: ('snow', 'Snow showers'), 86: ('snow', 'Snow showers'),
    95: ('rain', 'Thunderstorms'), 96: ('rain', 'Thunderstorms'), 97: ('rain', 'Thunderstorms'), 99: ('rain', 'Thunderstorms'),
}


def address(latitude, longitude, zone_name, units='fahrenheit'):
    return 'https://api.open-meteo.com/v1/forecast?' + urlencode({
        'latitude': latitude, 'longitude': longitude, 'timezone': zone_name, 'temperature_unit': units, 'forecast_days': 8,
        'hourly': 'temperature_2m,weather_code,precipitation_probability,is_day', 'daily': 'temperature_2m_max,temperature_2m_min'})


def _look(hours):
    """The code that best describes a day. Open-Meteo's own daily code is the worst hour of the 24, so a
    little drizzle at 3 a.m. would draw rain on a fine day. Here rain or snow must be likely (40%) in at
    least two daytime hours; otherwise it's the middle one of the day's skies, clearest to cloudiest."""
    wet = [h['code'] for h in hours if h['code'] > 48 and h['chance'] >= 40]
    if len(wet) >= 2:
        return Counter(wet).most_common(1)[0][0]
    dry = sorted(min(h['code'], 3) if h['code'] not in (45, 48) else h['code'] for h in hours)
    return dry[len(dry) // 2]


def read(answer):
    """{'2026-12-21': {sky, words, high, low, hours}} from Open-Meteo's answer. Raises if it isn't one."""
    hourly, daily, days = answer['hourly'], answer['daily'], {}
    for i, moment in enumerate(hourly['time']):
        row = (hourly['temperature_2m'][i], hourly['weather_code'][i])
        if None in row:                     # the far end of a forecast can be blank
            continue
        days.setdefault(moment[:10], {})[int(moment[11:13])] = {
            'temp': round(row[0]), 'code': int(row[1]), 'chance': hourly['precipitation_probability'][i] or 0, 'day': hourly['is_day'][i]}
    found = {}
    for i, day in enumerate(daily['time']):
        hours, high, low = days.get(day, {}), daily['temperature_2m_max'][i], daily['temperature_2m_min'][i]
        daytime = [hours[h] for h in DAYTIME if h in hours]
        if len(daytime) < 6 or high is None or low is None:
            continue
        sky, words = CODES.get(_look(daytime), ('cloudy', 'Cloudy'))
        told = []
        for name, hour in HOURS:
            if hour in hours:
                picture = CODES.get(hours[hour]['code'], ('cloudy',))[0]
                if not hours[hour]['day']:                      # no sun in a night sky
                    picture = {'sunny': 'night', 'partly': 'cloudy'}.get(picture, picture)
                told.append((name, picture, hours[hour]['temp']))
        found[day] = dict(sky=sky, words=words, high=round(high), low=round(low), hours=told)
    if not found:
        raise ValueError('no days in the forecast')
    return found
