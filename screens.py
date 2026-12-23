#!/usr/bin/env python3
"""Draw every almanac screen as a web page, ready for render.js to turn into pictures.

    python3 screens.py        writes build/*.html from the facts in sample.py

This file decides how a screen looks. It holds no facts: the date, fast, weather, saints and
events all come from sample.py, and later from the live calendar. Sizes and spacing are in screens.css.
"""
import html
import itertools
from pathlib import Path

import sample

HERE = Path(__file__).parent
BUILD = HERE / 'build'
WIDTH, HEIGHT = 1872, 1404
INK = '#111111'

# ---------------------------------------------------------------- pictures
# Size of each picture in art/, in its own pixels.
ART = {
    'border': (1872, 1404), 'heaven': (1838, 386), 'angels': (2415, 651), 'waves': (2735, 256),
    'sun-king': (801, 488), 'moon-lady': (909, 536), 'star': (291, 294), 'snowflake': (198, 200),
    'sun': (887, 900), 'moon': (459, 800),
    'turnip': (526, 900), 'turnip-small': (307, 500), 'grapes': (301, 230), 'fish': (720, 200),
}


def picture(name, width=None, height=None, at='', alt=''):
    """An <img>. Give a width or a height and the other follows. `at` places it, e.g. 'left:0;top:0'."""
    w, h = ART[name]
    width, height = width or round(w * height / h), height or round(h * width / w)
    place = f' class="place" style="{at}"' if at else ''
    return f'<img src="../art/{name}.png" alt="{alt}" width="{width}" height="{height}"{place}>'


# The hand-drawn pictures must keep the scale they were drawn at, so their lines all come out the
# same thickness. This is the usual line width in each drawing, measured in its own pixels. The
# waves have to span the screen, so they set the thickness (3.4 px) and the others are sized to it.
DRAWN_LINE = {'waves': 5, 'sun-king': 9, 'moon-lady': 9, 'star': 9, 'angels': 13}
SCREEN_LINE = DRAWN_LINE['waves'] * WIDTH / ART['waves'][0]


def drawn_size(name):
    scale = SCREEN_LINE / DRAWN_LINE[name]
    return round(ART[name][0] * scale), round(ART[name][1] * scale)


def drawn(name, at, alt=''):
    width, height = drawn_size(name)
    return picture(name, width, height, at, alt)


def frame(night=False):
    """The border, heaven with the angels, sun on the left, moon on the right, and the waves."""
    heaven_width = 600
    heaven_height = round(ART['heaven'][1] * heaven_width / ART['heaven'][0])
    angels_left = (WIDTH - drawn_size('angels')[0]) / 2
    parts = [
        picture('border', WIDTH, HEIGHT, 'left:0;top:0'),
        picture('heaven', heaven_width, at=f'left:{(WIDTH - heaven_width) // 2}px;top:72px', alt='The segment of heaven'),
        drawn('angels', f'left:{angels_left:.0f}px;top:{72 + heaven_height - 22}px', 'Two angels bearing the Chi-Rho'),
        '<div class="cover"></div>',        # the border has no foot: only slivers would show between the waves
        drawn('waves', 'left:0;bottom:0'),
    ]
    if night:                               # the sun has set, so stars take its place
        parts.append(drawn('moon-lady', 'right:112px;top:84px', 'The moon'))
        parts += [drawn('star', f'left:{x}px;top:{y}px') for x, y in ((150, 118), (330, 232), (478, 104))]
    else:
        parts.append(drawn('sun-king', 'left:112px;top:92px', 'The sun'))
        parts.append(drawn('moon-lady', 'right:112px;top:84px', 'The moon'))
    return ''.join(parts)


def initial(letter, size):
    return f'<img src="../art/initial-{letter}.png" alt="{letter}" width="{size}" height="{size}">'


# ---------------------------------------------------------------- weather and fast pictures
SKY = {'sunny': 'Sunny', 'clear': 'Clear', 'partly': 'Partly cloudy', 'cloudy': 'Cloudy',
       'rain': 'Rain', 'snow': 'Snow', 'night': 'Clear night'}
_numbers = itertools.count(1)


def cloud(x, y, w, h, px):
    """A cloud in the engraved manner. `px` is one screen pixel in drawing units, so that the
    outline and shading keep their thickness however small the cloud is."""
    name = f'cloud{next(_numbers)}'
    lobes = [(.18, .70, .20), (.36, .48, .25), (.60, .40, .28), (.82, .62, .20)]
    shape = ''.join(f'<ellipse cx="{x + w*cx:.1f}" cy="{y + h*cy:.1f}" rx="{w*r:.1f}" ry="{h*r*1.35:.1f}"/>' for cx, cy, r in lobes)
    shape += f'<rect x="{x + w*.08:.1f}" y="{y + h*.62:.1f}" width="{w*.86:.1f}" height="{h*.34:.1f}" rx="{h*.17:.1f}"/>'
    lengths = [.42, .30, .55, .47, .70, .62, .84, .78, .93, .97]      # shading runs further right lower down
    step, line, shading = max(4.6 * px, h * .085), y + h * .40, ''
    for i in itertools.count():
        if line >= y + h * .93:
            break
        end = x + w * lengths[min(i, 9)]
        shading += f'<path d="M{x:.1f},{line:.1f} Q{(x + end)/2:.1f},{line + step*.45:.1f} {end:.1f},{line:.1f}"/>'
        line += step
    return (f'<defs><clipPath id="{name}">{shape}</clipPath></defs>'
            f'<g fill="#fff" stroke="{INK}" stroke-width="{5.2*px:.1f}">{shape}</g><g fill="#fff">{shape}</g>'
            f'<g clip-path="url(#{name})" fill="none" stroke="{INK}" stroke-width="{1.9*px:.2f}" stroke-linecap="round">{shading}</g>')


def weather(kind, size):
    px = 200 / size
    svg = lambda body: f'<svg width="{size}" height="{size}" viewBox="0 0 200 200">{body}</svg>'
    if kind in ('sunny', 'clear'):
        body = f'<div style="margin:auto">{picture("sun", height=size)}</div>'
    elif kind == 'night':
        body = f'<div style="margin:auto">{picture("moon", height=round(size * .95))}</div>'
    elif kind == 'partly':
        body = picture('sun', height=round(size * .76), at='left:-4px;top:-2px') + svg(cloud(56, 92, 142, 98, px))
    elif kind == 'cloudy':
        body = svg(cloud(6, 42, 188, 120, px))
    elif kind == 'rain':
        drops = ''.join(f'<line x1="{x}" y1="{y}" x2="{x - 15}" y2="{y + 38}"/>' for x, y in ((52, 144), (88, 156), (126, 144), (162, 156)))
        body = svg(cloud(6, 6, 188, 120, px) + f'<g stroke="{INK}" stroke-width="{2.8*px:.1f}" stroke-linecap="round">{drops}</g>')
    elif kind == 'snow':
        flakes = ''.join(picture('snowflake', height=round(size * .30), at=f'left:{round(size*x)}px;top:{round(size*y)}px')
                         for x, y in ((.04, .64), (.36, .74), (.68, .64)))
        body = svg(cloud(6, 2, 188, 116, px)) + flakes
    return f'<div class="weather" role="img" aria-label="{SKY[kind]}" style="width:{size}px;height:{size}px">{body}</div>'


# Each fast: its picture, how tall that picture stands beside the others, and its words.
FASTS = {'strict': ('turnip-small', 1.14, 'Strict'), 'oil': ('grapes', .92, 'Wine &amp; oil'),
         'fish': ('fish', .56, 'Fish'), 'feast': ('star', 1.0, 'Feast')}
FREE = 'No fast'


def fast_picture(fast, height, extra=''):
    name, share, words = FASTS[fast]
    return f'<div class="fast-picture {extra}" role="img" aria-label="{words}" style="height:{height}px">{picture(name, height=round(height * share))}</div>'


# ---------------------------------------------------------------- pieces of a page
text = html.escape


def rubric(words):
    return f'<p class="rubric caps">¶ {words}</p>'


def date(day):
    """The first letter of the weekday is the large initial, so the line beside it starts at the second."""
    feast = day.get('feast')
    first = f'{day["weekday"][1:]}, {day["date"]}' if feast else day['weekday'][1:]
    lines = feast or [day['date']]
    season = f'<p class="season fell">{text(day["season"])}</p>' if day.get('season') else ''
    return (f'<header class="date{" feast" if feast else ""}">{initial(day["weekday"][0], 246)}<div><p class="rest caps">{first}</p>'
            + ''.join(f'<h1 class="fell">{text(line)}</h1>' for line in lines) + season + '</div></header>')


def weather_now(now):
    return (f'<section class="now"><div>{weather(now["sky"], 150)}<p class="temp">{now["temp"]}°</p></div>'
            f'<p class="sky">{now["words"]}</p><p class="more">Low {now["low"]}° tonight · sunset {now["sunset"]}</p></section>')


def fast_now(gloss):
    return f'<section class="fast-now"><div><p class="name">Strict fast</p><p class="gloss">{gloss}</p></div>{picture("turnip", height=246)}</section>'


def week(days):
    cells = ''
    for i, d in enumerate(days):
        sky = f'<div class="sky">{weather(d["sky"], 84)}<p>{d["high"]}°</p></div>' if 'sky' in d else ''
        fast = (f'<div class="free"><p>{FREE}</p></div>' if d['fast'] == 'none' else
                f'<div class="fast">{fast_picture(d["fast"], 84)}<p>{d.get("name") or FASTS[d["fast"]][2]}</p></div>')
        cells += (f'<div class="day{"" if i else " boxed"}"><p class="name"><span class="caps">{d["day"]}</span><b>{d["n"]}</b></p>{sky}{fast}</div>')
    return f'<section class="week">{cells}</section>'


def events(days, more=0):
    """One line for each day, so two events on a day share it."""
    lines = []
    for i, (day, what) in enumerate(days):
        rest = f'<span class="more">and {more} more this week</span>' if more and i == len(days) - 1 else ''
        lines.append(f'<li><span class="caps">{day}</span><span class="what">{text(" · ".join(what))}{rest}</span></li>')
    return f'<section class="events">{rubric("This week")}<ul>{"".join(lines)}</ul></section>'


def saints(names, heading='Commemorated today'):
    return f'<section class="saints">{rubric(heading)}<div>{"".join(f"<p>{text(n)}</p>" for n in names)}</div></section>'


def note(words):
    return f'<p class="note">{words}</p>'


def title(words, beside):
    return f'<header class="title"><h1 class="fell">{words}</h1><p class="fell">{beside}</p></header>'


# ---------------------------------------------------------------- whole pages
def home(day):
    """The page that is up all day. Without weather, today's fast takes its place."""
    right = weather_now(day['now']) if 'now' in day else fast_now('Bread and vegetables')
    return (f'<main class="panel"><div class="pair">{date(day)}{right}</div>{week(day["week"])}'
            f'<div class="pair foot">{events(day["events"], day.get("more", 0))}{saints(day["saints"], day.get("saints_heading", "Commemorated today"))}</div></main>'
            + (note(day['note']) if 'note' in day else ''))


BACK = note('back to today in two minutes, or press any button')


def week_lines(words, beside, days):
    lines = ''
    for d in days:
        fast = f'<p class="free">{FREE}</p>' if d['fast'] == 'none' else f'<div class="fast">{fast_picture(d["fast"], 74)}</div>'
        lines += (f'<li><p class="name"><span class="caps">{d["day"]}</span><b>{d["n"]}</b></p>{fast}'
                  f'<p class="saint{" great fell" if d["fast"] == "feast" else ""}">{text(d["saint"])}</p>'
                  f'<p class="event">{text(" · ".join(d.get("events", [])))}</p></li>')
    return f'<main class="panel">{title(words, beside)}<ul class="lines">{lines}</ul></main>{BACK}'


def month(m):
    """One-off family events and a few great saints only: weekly events would fill every row."""
    heads = ''.join(f'<p class="caps">{d}</p>' for d in ('Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'))
    blanks, cells = m['first_weekday'], ''           # 0 = the month starts on a Sunday
    weeks = -(-(blanks + m['length']) // 7)
    for i in range(weeks * 7):
        n = i - blanks + 1
        if not 1 <= n <= m['length']:
            cells += f'<div><b class="other">{n + m["length_before"] if n < 1 else n - m["length"]}</b></div>'
            continue
        fast = m['fasts'].get(n)
        word = (f'<p class="word">{text(m["events"][n])}</p>' if n in m['events'] else
                f'<p class="word saint">{text(m["saints"][n])}</p>' if n in m['saints'] else '')
        cells += f'<div{" class=boxed" if n == m["today"] else ""}><b>{n}</b>{fast_picture(fast, 62, fast) if fast else ""}{word}</div>'
    row = 132 if weeks <= 5 else 110                 # a month can touch six weeks
    return (f'<main class="panel">{title(m["name"], m["beside"])}<div><div class="month heads">{heads}</div>'
            f'<div class="month days" style="--row:{row}px">{cells}</div></div></main>{BACK}')


def detail(day):
    d = day['detail']
    hours = ''.join(f'<div class="hour">{weather(sky, 104)}<div><p class="caps">{when}</p><b>{temp}°</b></div></div>' for when, sky, temp in d['hours'])
    first, *others = d['saints']
    lines = lambda items, kind='': ''.join(f'<p class="{kind}">{text(i)}</p>' for i in items)
    return (f'<main class="panel"><div class="pair">{date(day)}{fast_now("No fish, wine or oil")}</div>'
            f'<section class="hours">{hours}<div class="sun-times"><p>Sunrise {d["sunrise"]}</p><p>Sunset {day["now"]["sunset"]}</p></div></section>'
            f'<div class="detail"><div><section>{rubric("Today")}{lines(d["events"])}</section><section>{rubric("Readings")}{lines(d["readings"])}</section></div>'
            f'<section>{rubric("Commemorated today")}<p class="saint first">{text(first)}</p><p class="life">{text(d["life"])}</p>{lines(others, "saint")}</section></div></main>{BACK}')


def night(n):
    row = lambda pic, words: f'<div class="row"><div>{pic}</div><p>{words}</p></div>'
    fast = '' if n['fast'] == 'none' else row(fast_picture(n['fast'], 92), n['fast_words'])
    return (f'<main class="night"><div><header>{initial("G", 260)}<div><p class="caps">ood night</p><p class="fell">{n["date"]}</p></div></header>'
            f'<section><div>{rubric("Tomorrow")}<p class="saint">{text(n["saint"])}</p></div>'
            f'{row(weather(n["sky"], 104), n["words"])}{fast}</section></div></main>')


def offline(o):
    """Shown when there is no news from home: nothing on it can go out of date."""
    return (f'<main class="panel centred">{picture("star", height=112)}<p class="verse fell">{"<br>".join(o["verse"])}</p>'
            f'<p class="where caps">{o["where"]}</p></main>{note(o["note"])}')


def page(name, body, **options):
    (BUILD / f'{name}.html').write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{name}</title>'
        f'<link rel="stylesheet" href="../screens.css"><body>{frame(**options)}{body}</body></html>\n')


def main():
    BUILD.mkdir(exist_ok=True)
    page('today', home(sample.TODAY))
    page('feast', home(sample.FEAST))
    page('busy', home(sample.BUSY))
    page('no-weather', home(sample.NO_WEATHER))
    page('week-past', week_lines('The week past', 'December 14 to 20', sample.WEEK_PAST))
    page('week-to-come', week_lines('The week to come', 'December 28 to January 3', sample.WEEK_TO_COME))
    page('month', month(sample.MONTH))
    page('today-detail', detail(sample.TODAY))
    page('night', night(sample.NIGHT), night=True)
    page('offline', offline(sample.OFFLINE))
    print(f'10 pages written to {BUILD}')


if __name__ == '__main__':
    main()
