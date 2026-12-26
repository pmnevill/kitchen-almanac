"""Sunrise and sunset, worked out from the date and place alone, so they never need the network.

This is NOAA's sunrise equation (https://gml.noaa.gov/grad/solcalc/), good to about a minute.
"""
from datetime import date, datetime, timedelta, timezone
from math import acos, asin, cos, degrees, floor, radians, sin, tan


def _event(day, latitude, longitude, rising):
    """Time of sunrise or sunset in UTC, or None where the sun doesn't cross the horizon that day."""
    minutes = 720 - 4 * longitude                       # start from local noon, then correct twice
    midnight = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    for _ in range(3):
        century = ((midnight - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 60 + minutes) / 1440 / 36525
        mean = radians((280.46646 + century * 36000.76983) % 360)
        anomaly = radians(357.52911 + century * 35999.05029)
        eccentricity = 0.016708634 - century * 0.000042037
        centre = (sin(anomaly) * (1.914602 - century * 0.004817) + sin(2 * anomaly) * 0.019993 + sin(3 * anomaly) * 0.000289)
        apparent = radians(degrees(mean) + centre - 0.00569 - 0.00478 * sin(radians(125.04 - 1934.136 * century)))
        tilt = radians(23.439291 - century * 0.013004 + 0.00256 * cos(radians(125.04 - 1934.136 * century)))
        declination = asin(sin(tilt) * sin(apparent))
        y = tan(tilt / 2) ** 2
        equation = 4 * degrees(y * sin(2 * mean) - 2 * eccentricity * sin(anomaly) + 4 * eccentricity * y * sin(anomaly) * cos(2 * mean)
                               - y * y * sin(4 * mean) / 2 - 1.25 * eccentricity ** 2 * sin(2 * anomaly))
        reach = cos(radians(90.833)) / (cos(radians(latitude)) * cos(declination)) - tan(radians(latitude)) * tan(declination)
        if abs(reach) > 1:
            return None
        minutes = 720 - 4 * (longitude + (1 if rising else -1) * degrees(acos(reach))) - equation
    return midnight + timedelta(minutes=minutes)


def clock(moment):
    """7:30, in the plain style used all over the page."""
    return f'{moment.hour % 12 or 12}:{moment.minute:02}'


def times(day: date, latitude, longitude, zone):
    """('7:30', '5:00') for that day, in the household's own time."""
    def told(rising):
        moment = _event(day, latitude, longitude, rising)
        if moment is None:
            return '—'
        return clock(datetime.fromtimestamp(floor(moment.timestamp() / 60 + .5) * 60, zone))
    return told(True), told(False)
