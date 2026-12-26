#!/usr/bin/env python3
"""Draw every almanac screen as a web page, ready for render.js to turn into pictures.

    python3 screens.py        writes build/*.html from the facts in sample.py

This file decides how a screen looks. It holds no facts: the date, fast, weather, saints and
events all come from sample.py, and later from the live calendar. Sizes and spacing are in screens.css.
"""
import html
import itertools
import re
from pathlib import Path

import sample

HERE = Path(__file__).parent
BUILD = HERE / 'build'
WIDTH, HEIGHT = 1404, 1872
MARGIN = 112
INK = '#111111'

# ---------------------------------------------------------------- pictures
# Size of each picture in art/, in its own pixels.
ART = {
    'border': (1404, 1872), 'heaven': (1838, 386), 'angels': (2415, 651), 'waves': (2735, 256),
    'sun-king': (801, 488), 'moon-lady': (909, 536), 'star': (291, 294), 'snowflake': (198, 200),
    'sun': (887, 900), 'moon': (459, 800), 'nativity': (1236, 1704),
}


def picture(name, width=None, height=None, at='', alt='', kind=''):
    """An <img>. Give a width or a height and the other follows. `at` places it, e.g. 'left:0;top:0'."""
    w, h = ART[name]
    width, height = width or round(w * height / h), height or round(h * width / w)
    kind = f'place {kind}'.strip() if at else kind
    place = (f' class="{kind}"' if kind else '') + (f' style="{at}"' if at else '')
    return f'<img src="../art/{name}.png" alt="{alt}" width="{width}" height="{height}"{place}>'


# The hand-drawn pictures must keep the scale they were drawn at, so their lines all come out the
# same thickness. This is the usual line width in each drawing, measured in its own pixels. The
# waves set the thickness (3.4 px) and the others are sized to it. The waves are drawn wider than
# the page and cropped at both sides: shrinking them to fit would make their lines too thin.
DRAWN_LINE = {'waves': 5, 'sun-king': 9, 'moon-lady': 9, 'star': 9, 'angels': 13}
WAVES_WIDTH = 1872
SCREEN_LINE = DRAWN_LINE['waves'] * WAVES_WIDTH / ART['waves'][0]


def drawn_size(name):
    scale = SCREEN_LINE / DRAWN_LINE[name]
    return round(ART[name][0] * scale), round(ART[name][1] * scale)


def drawn(name, at, alt='', kind='ink'):
    width, height = drawn_size(name)
    return picture(name, width, height, at, alt, kind)


def frame(night=False):
    """The border, heaven with the angels, sun on the left, moon on the right, and the waves.

    The pictures have white grounds. Class "ink" lets whatever lies behind one show through, so the
    sun's and moon's tails can pass close to the border and the angels."""
    heaven_width = 680                      # wide enough that the angels' wings clear the sun and moon
    heaven_height = round(ART['heaven'][1] * heaven_width / ART['heaven'][0])
    angels_left = (WIDTH - drawn_size('angels')[0]) // 2
    parts = [
        picture('border', WIDTH, HEIGHT, 'left:0;top:0'),
        picture('heaven', heaven_width, at=f'left:{(WIDTH - heaven_width) // 2}px;top:72px', alt='The segment of heaven', kind='ink'),
    ]
    if night:                               # the sun has set, so stars take its place
        parts += [drawn('star', f'left:{x}px;top:{y}px') for x, y in ((112, 112), (270, 92), (198, 214))]
    else:
        parts.append(drawn('sun-king', f'left:{MARGIN}px;top:92px', 'The sun'))
    parts += [
        drawn('moon-lady', f'right:{MARGIN}px;top:84px', 'The moon'),
        drawn('angels', f'left:{angels_left}px;top:{72 + heaven_height - 22}px', 'Two angels bearing the Chi-Rho', kind=''),   # their disc hides heaven's rim
        '<div class="cover"></div>',        # the border has no foot: only slivers would show between the waves
        drawn('waves', f'left:{(WIDTH - WAVES_WIDTH) // 2}px;bottom:0', kind=''),
    ]
    return ''.join(parts)


def initial(letter, size):
    return f'<img src="../art/initial-{letter}.png" alt="{letter}" width="{size}" height="{size}">'


# ---------------------------------------------------------------- weather pictures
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


# ---------------------------------------------------------------- fasting marks
# Small enough to read as a quiet note, and different enough in outline to be told apart from a few
# feet away. The feast sign is the one service books use for a great feast: a cross in a circle.
FASTS = {'strict': 'Strict', 'oil': 'Wine and oil', 'fish': 'Fish', 'feast': 'Feast'}
MARKS = {
    'strict': '<path d="M20 3 L37 20 L20 37 L3 20 Z" fill="currentColor"/>',
    'oil': '<path d="M20 3.5 C25 12.5 32 18 32 25.5 A12 12 0 0 1 8 25.5 C8 18 15 12.5 20 3.5 Z" stroke-width="5"/>',
    'fish': '<path d="M3 8 C16 28 40 36 56 20 C40 4 16 12 3 32" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
    'feast': '<circle cx="20" cy="20" r="18" stroke-width="3.6"/><path d="M20 9 V31 M9 20 H31" stroke-width="5.4"/>',
}


def mark(fast, size, at=''):
    """The sign for a day's fast, or nothing on a day without one."""
    if fast == 'none':
        return ''
    wide = 58 if fast == 'fish' else 40
    place = f' class="mark place" style="{at}"' if at else ' class="mark"'
    return (f'<svg{place} width="{round(size * wide / 40)}" height="{size}" viewBox="0 0 {wide} 40" '
            f'role="img" aria-label="{FASTS[fast]}">{MARKS[fast]}</svg>')


# ---------------------------------------------------------------- pieces of a page
text = html.escape


def figures(words):
    """IM Fell's 1 looks like a capital I, so 21 reads as 2I. Figures in that type are set in EB Garamond."""
    return re.sub(r'\d+', r'<span class="figures">\g<0></span>', text(words))


def rubric(words, after=''):
    return f'<div class="rubric"><p class="caps">¶ {words}</p>{after}</div>'


def date(day):
    """The first letter of the weekday is the large initial, so the line beside it starts at the second."""
    feast = day.get('feast')
    first = f'{day["weekday"][1:]}, {day["date"]}' if feast else day['weekday'][1:]
    lines = feast or [day['date']]
    season = f'<p class="season fell">{figures(day["season"])}</p>' if day.get('season') else ''
    return (f'<header class="date{" feast" if feast else ""}">{initial(day["weekday"][0], 246)}<div><p class="rest caps">{figures(first)}</p>'
            + ''.join(f'<h1 class="fell">{figures(line)}</h1>' for line in lines) + season + '</div></header>')


def weather_now(now, sunset):
    wide = ' wide' if len(str(now['temp'])) > 2 else ''
    return (f'<section class="corner now"><div>{weather(now["sky"], 124)}<p class="temp{wide}">{now["temp"]}°</p></div>'
            f'<p class="sky">{now["words"]}</p><p class="more">Low {now["low"]}° · sunset {sunset}</p></section>')


def sun_now(sunrise, sunset):
    return f'<section class="corner sun-now"><p>Sunrise {sunrise}</p><p>Sunset {sunset}</p></section>'


def fast_now(fast, name, gloss):
    return f'<section class="corner fast-now"><div>{mark(fast, 38)}<p class="name">{name}</p></div><p class="gloss">{gloss}</p></section>'


def week(days):
    """Seven days across the page, today boxed. The fasts are marks alone."""
    cells = ''
    for i, d in enumerate(days):
        sky = f'<div class="sky{" wide" if d["high"] > 99 else ""}">{weather(d["sky"], 72)}<p>{d["high"]}°</p></div>' if 'sky' in d else ''
        cells += (f'<li{"" if i else " class=boxed"}><p class="name"><span class="caps">{d["day"]}</span><b>{d["n"]}</b></p>{sky}'
                  f'<div class="fast">{mark(d["fast"], 32)}</div></li>')
    return f'<ul class="week">{cells}</ul>'


def events(days):
    """Today's events first, larger and never cut short. Then one line for each later day that has any."""
    today, later = days[0].get('events', []), [d for d in days[1:] if d.get('events')]
    parts = []
    many = len(today) > 2
    if today:
        parts.append(rubric('Today') + f'<div class="today{" many" if many else ""}"><div>{"".join(f"<p>{text(e)}</p>" for e in today)}</div></div>')
    if later:
        # A full week is set smaller. `room` is how many letters fit on a line, less when it must end in "and 1 more".
        crowded = len(later) + many > 4
        room = 46 if crowded else 40
        lines = ''
        for d in later:
            shown = list(d['events'])
            while len(shown) > 1 and sum(len(e) + 3 for e in shown) > (room if len(shown) == len(d['events']) else room - 8):
                shown.pop()
            hidden = len(d['events']) - len(shown)
            more = f'<span class="more">and {hidden} more</span>' if hidden else ''
            lines += f'<li><span class="caps">{d["day"]} {figures(str(d["n"]))}</span><span class="what">{text(" · ".join(shown))}{more}</span></li>'
        size = ' full' if len(later) == 6 else ' crowded' if crowded else ''
        parts.append(('' if today else rubric('The days ahead')) + f'<ul class="later{size}">{lines}</ul>')
    return f'<section class="events">{"".join(parts)}</section>'


def saints(names):
    return f'<section class="saints">{rubric("Commemorated today")}<div>{"".join(f"<p>{text(n)}</p>" for n in names)}</div></section>'


def note(words, kind=''):
    return f'<p class="note {kind}">{words}</p>'


def title(words, beneath):
    return f'<header class="title"><h1 class="fell">{words}</h1><p class="fell">{figures(beneath)}</p></header>'


# ---------------------------------------------------------------- whole pages
def home(day):
    """The page that is up all day. The date, the week and the saints stay put from one day to the
    next: only the events between them grow and shrink. Without weather, the sun's times take its place."""
    corner = weather_now(day['now'], day['sunset']) if 'now' in day else sun_now(day['sunrise'], day['sunset'])
    foot = f'<p class="greeting fell">{text(day["greeting"])}</p>' if 'greeting' in day else saints(day['saints'])
    return (f'<main class="panel home"><div class="pair">{date(day)}{corner}</div>{week(day["week"])}{events(day["week"])}{foot}</main>'
            + (note(day['note']) if 'note' in day else ''))


BACK = note('back to today in two minutes, or press any button', 'back')


def week_lines(words, beneath, days):
    lines = ''
    for d in days:
        what = f'<p class="event">{text(" · ".join(d["events"]))}</p>' if d.get('events') else ''
        lines += (f'<li><p class="name"><span class="caps">{d["day"]}</span><b>{d["n"]}</b></p><div class="fast">{mark(d["fast"], 32)}</div>'
                  f'<div><p class="saint{" great fell" if d["fast"] == "feast" else ""}">{text(d["saint"])}</p>{what}</div></li>')
    return f'<main class="panel">{title(words, beneath)}<ul class="lines">{lines}</ul></main>{BACK}'


def month(m):
    """One-off family events and a few great saints only: weekly events would fill every row. A day
    has room for one or the other, so an event takes the saint's place."""
    heads = ''.join(f'<p class="caps">{d}</p>' for d in ('Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'))
    blanks, cells = m['first_weekday'], ''           # 0 = the month starts on a Sunday
    weeks = -(-(blanks + m['length']) // 7)
    for i in range(weeks * 7):
        n = i - blanks + 1
        if not 1 <= n <= m['length']:
            cells += f'<div><b class="other">{n + m["length_before"] if n < 1 else n - m["length"]}</b></div>'
            continue
        fast, today = m['fasts'].get(n, 'none'), n == m['today']
        if n in m['events']:
            word = f'<p class="word">{text(m["events"][n]).replace(", ", ",<br>")}</p>'
        else:
            word = f'<p class="word {"great fell" if fast == "feast" else "saint"}">{text(m["saints"].get(n, ""))}</p>'
        beside = (58 if n < 10 else 80) + (10 if today else 0)       # just after the number
        cells += f'<div{" class=boxed" if today else ""}><b>{n}</b>{mark(fast, 30, f"left:{beside}px;top:28px")}{word}</div>'
    return (f'<main class="panel">{title(m["name"], m["beneath"])}<div><div class="month heads">{heads}</div>'
            f'<div class="month days{" six" if weeks > 5 else ""}">{cells}</div></div></main>{BACK}')


def detail(day):
    """The only page that says the fast in words and explains the marks, because someone has to open it."""
    d = day['detail']
    hours = ''.join(f'<div class="hour"><p class="caps">{when}</p><div>{weather(sky, 112)}<b>{temp}°</b></div></div>' for when, sky, temp in d['hours'])
    first, *others = d['saints']
    lines = lambda items, kind='': ''.join(f'<p{kind and f" class={kind}"}>{text(i)}</p>' for i in items)
    key = ''.join(f'<div>{mark(fast, 30)}<p>{words}</p></div>' for fast, words in FASTS.items())
    return (f'<main class="panel"><div class="pair">{date(day)}{fast_now(day["week"][0]["fast"], *d["fast"])}</div>'
            f'<section class="hours"><div>{hours}</div><p>Sunrise {day["sunrise"]} · Sunset {day["sunset"]}</p></section>'
            f'<div class="detail two"><section>{rubric("Today")}{lines(day["week"][0].get("events", []))}</section><section>{rubric("Readings")}{lines(d["readings"])}</section></div>'
            f'<section class="detail">{rubric("Commemorated today")}<p class="saint first">{text(first)}</p><p class="life">{text(d["life"])}</p>{lines(others, "saint")}</section>'
            f'<div class="key">{key}</div></main>{BACK}')


def night(n):
    """What tomorrow brings, its events first. The fast is the mark beside the heading."""
    what = f'<p class="what">{text(" · ".join(n["events"]))}</p>' if n['events'] else ''
    return (f'<main class="panel night"><div><header>{initial("G", 300)}<div><p class="caps">ood night</p><p class="fell">{figures(n["date"])}</p></div></header>'
            f'<section><div>{rubric("Tomorrow", mark(n["fast"], 38))}{what}</div>'
            f'<div class="row">{weather(n["sky"], 122)}<p>{n["words"]}</p></div><p class="saint">{text(n["saint"])}</p></section></div></main>')


def offline(o):
    """Shown when there is no news from home: nothing on it can go out of date."""
    return (f'<main class="panel centred">{picture("star", height=130)}<p class="verse fell">{"<br>".join(o["verse"])}</p>'
            f'<p class="where caps">{figures(o["where"])}</p></main>{note(o["note"])}')


def icon():
    """An icon in the border, with nothing else on the page."""
    return picture('border', WIDTH, HEIGHT, 'left:0;top:0') + picture(
        'nativity', 1236, at='left:84px;top:84px', kind='icon', alt='The Nativity of Christ: the Mother of God resting beside the cave where he lies')


def page(name, body):
    (BUILD / f'{name}.html').write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{name}</title>'
        f'<link rel="stylesheet" href="../screens.css"><body>{body}</body></html>\n')


def main():
    BUILD.mkdir(exist_ok=True)
    for old in BUILD.glob('*.html'):
        old.unlink()
    page('today', frame() + home(sample.TODAY))
    page('feast', frame() + home(sample.FEAST))
    page('busy', frame() + home(sample.BUSY))
    page('no-weather', frame() + home(sample.NO_WEATHER))
    page('week-past', frame() + week_lines('The week past', 'December 14 to 20', sample.WEEK_PAST))
    page('week-to-come', frame() + week_lines('The week to come', 'December 28 to January 3', sample.WEEK_TO_COME))
    page('month', frame() + month(sample.MONTH))
    page('today-detail', frame() + detail(sample.TODAY))
    page('night', frame(night=True) + night(sample.NIGHT))
    page('offline', frame() + offline(sample.OFFLINE))
    page('icon', icon())
    print(f'{len(list(BUILD.glob("*.html")))} pages written to {BUILD}')


if __name__ == '__main__':
    main()
