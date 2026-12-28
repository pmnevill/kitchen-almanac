#!/usr/bin/env python3
"""The almanac for a pocket: one page for an Xteink X3 reader, which shows it while it sleeps.

    python3 pocket.py [folder]        writes sample pages as html, to look at

It has the same facts and pieces as the kitchen page, but fewer of them: this page is 2 inches wide. The date,
the week's marks and today's plans matter most in a pocket; the week's weather and later plans are left at home.
The reader fetches it with the plugin in pocket-plugin/, whose README tells how.
"""
import sys
from pathlib import Path

import screens
from screens import figures, picture, text

WIDTH, HEIGHT = 528, 792
LINES, LETTERS = 2, 35                  # room for plans: so many lines, and about so many letters on each


def frame():
    """As on the kitchen page. border-pocket.png is the same border with whole repeats taken out of the middle
    and less shrinking, so that its leaves can still be made out."""
    middle = lambda width: f'left:{(WIDTH - width) // 2}px;'
    return (f'<img class="place" src="art/border-pocket.png" alt="" width="{WIDTH}" height="{HEIGHT}" style="left:0;top:0">'
            + picture('heaven', 290, at=middle(290) + 'top:35px', kind='ink') + picture('angels', 300, at=middle(300) + 'top:82px')
            + '<div class="cover"></div>' + picture('waves', 880, at=middle(880) + 'bottom:-12px'))


def date(day):
    feast = day.get('feast')
    first = f'{day["weekday"][1:]}, {day["date"]}' if feast else day['weekday'][1:]
    season = f'<p class="season fell" data-fit=".7">{figures(day["season"])}</p>' if day.get('season') else ''
    return (f'<header class="date{" feast" if feast else ""}">{screens.initial(day["weekday"][0], 118)}<div><p class="rest caps" data-fit=".7">{figures(first)}</p>'
            + ''.join(f'<h1 class="fell" data-fit=".6">{figures(line)}</h1>' for line in feast or [day['date']]) + season + '</div></header>')


def sky(day):
    if 'now' not in day:
        return f'<section class="sky-now sun"><p>Sunrise {day["sunrise"]} · Sunset {day["sunset"]}</p></section>'
    now, degrees = day['now'], screens.degrees
    return (f'<section class="sky-now">{screens.weather(now["sky"], 62)}<p class="temp">{degrees(now["temp"])}</p>'
            f'<div class="words"><p>{now["words"]}</p><p>Low {degrees(now["low"])} · sunset {day["sunset"]}</p></div></section>')


def strip(days):
    return '<ul class="strip">' + ''.join(
        f'<li{"" if i else " class=boxed"}><span class="caps">{d["day"]}</span><b>{d["n"]}</b><div class="fast">{screens.mark(d["fast"], 20)}</div></li>'
        for i, d in enumerate(days)) + '</ul>'


def in_lines(events):
    """The day's plans on at most LINES lines. What there is no room for is counted, never dropped in silence."""
    lines, shown = [], 0
    for event in events:
        if lines and len(lines[-1]) + 3 + len(event) <= LETTERS:
            lines[-1] += ' · ' + event
        elif len(lines) < LINES:
            lines.append(event)
        else:
            break
        shown += 1
    return lines, len(events) - shown


def plans(days):
    """Today's, then the next day that has any if there is still a line."""
    lines, more = in_lines(days[0].get('events', []))
    later = [d for d in days[1:] if d.get('events')][:LINES - len(lines)]
    if not lines and not later:
        return '<section class="plans"></section>'
    heading = screens.rubric('Today' if lines else 'The days ahead', f'<p>and {more} more</p>' if more else '')
    said = ''.join(f'<p class="first" data-fit=".7">{text(line)}</p>' for line in lines)
    for d in later:
        said += (f'<p class="next"><span class="caps">{d["day"]} {figures(str(d["n"]))}</span>'
                 f'<span class="what" data-fit=".7">{text(" · ".join(d["events"]))}</span></p>')
    return f'<section class="plans">{heading}{said}</section>'


def page(day):
    """`day` is what facts.Facts.home() gives. render.js reads data-size, and makes a picture in the reader's four grays."""
    foot = (f'<p class="greeting fell" data-fit=".6">{text(day["greeting"])}</p>' if 'greeting' in day else
            '<section class="names">' + ''.join(f'<p data-fit=".7">{text(name)}</p>' for name in day.get('saints', [])[:2]) + '</section>')
    note = screens.note(day['note']) if 'note' in day else ''
    return (f'<!doctype html><html lang="en" data-size="{WIDTH}x{HEIGHT}"><meta charset="utf-8"><base href="{screens.HERE.as_uri()}/">'
            f'<link rel="stylesheet" href="screens.css"><link rel="stylesheet" href="pocket.css"><body class="pocket">{frame()}'
            f'<main class="panel">{date(day)}{sky(day)}{strip(day["week"])}{plans(day["week"])}{foot}{note}</main><script src="fit.js"></script></body></html>\n')


if __name__ == '__main__':
    import sample
    out = Path(sys.argv[1] if len(sys.argv) > 1 else screens.BUILD)
    out.mkdir(parents=True, exist_ok=True)
    for name, day in (('day', sample.TODAY), ('feast', sample.FEAST), ('busy', sample.BUSY), ('no-weather', sample.NO_WEATHER)):
        (out / f'pocket-{name}.html').write_text(page(day))
