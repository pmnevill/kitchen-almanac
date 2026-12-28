"""Draw hard days for the eye, and fail if anything runs off the page:  python3 test/look.py [folder]

Two halves: real January 2022 days from orthocal.info, and a day with far too much in it.
"""
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import church  # noqa: E402
import facts  # noqa: E402
import family  # noqa: E402
import pocket  # noqa: E402
import sample  # noqa: E402
import screens  # noqa: E402
import weather  # noqa: E402
from test_almanac import JANUARY, PLANS, ZONE, forecast, ics, month  # noqa: E402

DAYS = {**church.read_month(month(2021, 12), 2021, 12), **church.read_month(JANUARY, 2022, 1), **church.read_month(month(2022, 2), 2022, 2)}
LONG = 'Holy Royal Martyrs of Russia: Tsar Nicholas II, Tsaritsa Alexandra, Crown Prince Alexei, and Grand duchesses Olga, Tatiana, Maria, and Anastasia'
CROWDED = ics(*[f'SUMMARY:{name}|DTSTART;TZID=America/Chicago:202201{day:02}T{hour:02}3000|DURATION:PT1H' for day in range(12, 26) for name, hour in (
    ('Orthodontist appointment for the two older children', 9), ('Piano lesson', 16), ('Choir practice at church', 18))],
    *[f'SUMMARY:Errand number {n} in town|DTSTART;TZID=America/Chicago:20220112T1{n}0000|DURATION:PT1H' for n in range(5)])


def told(day, plans, days=DAYS, sky=None, stories=()):
    events = family.read([plans], date(2021, 12, 25), date(2022, 2, 20), ZONE)
    f = facts.Facts(day, days, weather.read(sky or forecast(day)), events, {day: stories}, (39.5, -98.35, ZONE))
    first = facts.days_from(day, 1, -7)[0], facts.days_from(day, 1, 7)[0]
    return {'pocket': ('', pocket.page(f.home()))} | screens.pages(f.home(), f.detail(), f.week(first[0]), f.week(first[1]), f.month(), f.night(), f.offline(day))


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp())
    html = out / 'html'
    html.mkdir(parents=True, exist_ok=True)
    wanted = {}
    for name, day in (('eve', date(2022, 1, 5)), ('theophany', date(2022, 1, 6)), ('sunday', date(2022, 1, 9))):
        pages = told(day, PLANS)
        wanted[name], wanted[f'{name}-pocket'] = pages['today'][1], pages['pocket'][1]
    full = {**DAYS}
    for n in range(12, 27):
        full[date(2022, 1, n)] = dict(DAYS[date(2022, 1, n)], saints=[LONG, LONG + ' too', 'Saint Two', LONG], feasts=None, summary_title='', fast_abstentions=['meat'])
    life = [dict(title=LONG, story='<p>' + 'He was a man of whom a very great deal could be said by those who knew him. ' * 5 + '</p>')]
    crowded = told(date(2022, 1, 12), CROWDED, full, forecast(date(2022, 1, 12), code=75, chance=90), life)
    wanted |= {f'full-{name}': body for name, (_, body) in crowded.items() if name not in ('icon', 'offline')}
    # Five plans today and one on each of the next three days: whatever is left off must be told.
    today = [(12, h, f'Errand number {h} in town') for h in range(9, 14)]
    later = ics(*[f'SUMMARY:{name}|DTSTART;TZID=America/Chicago:202201{day:02}T{hour:02}0000' for day, hour, name in today + [(13, 9, 'Dentist'), (14, 9, 'Library'), (15, 9, 'Bake sale')]],
                *[f'SUMMARY:{name}|DTSTART;TZID=America/Chicago:202201{day}T180000' for day, name in ((18, 'Pack coats, boots, gloves, hats'), (20, 'Supper'))])
    wanted |= {f'three-{name}': body for name, (_, body) in told(date(2022, 1, 12), later).items() if name in ('today', 'month', 'pocket')}
    wanted['no-weather-pocket'] = pocket.page(sample.NO_WEATHER)
    for name, body in wanted.items():
        (html / f'{name}.html').write_text(body)
    done = subprocess.run(['node', str(Path(__file__).parent.parent / 'render.js'), str(html), str(out)], capture_output=True, text=True)
    print(done.stdout + done.stderr + f'pictures are in {out}')
    sys.exit(done.returncode or 'does not quite fit' in done.stderr)


if __name__ == '__main__':
    main()
