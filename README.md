# Kitchen almanac

A handmade e-ink page for the kitchen. It shows the church day with its fasts and feasts, the weather, the week ahead and the saints commemorated, in the manner of a printed almanac and the engravings of Mount Athos.

**Status:** the almanac runs, as one Docker container, and shows on an iPad or any browser. The e-ink screen comes later and will fetch the same pictures.

<img src="docs/pages/today.png" alt="The day page" width="480">

## Run your own

You need a computer that is always on and has [Docker](https://docs.docker.com/engine/install/): an ordinary PC or a 64-bit Raspberry Pi will do. No accounts or keys are needed.

```sh
git clone https://github.com/pmnevill/kitchen-almanac && cd kitchen-almanac
cp .env.example .env          # then fill in your time zone, your place and your calendar's address
docker compose up -d
```

Open `http://<that computer's address>:8480` on the iPad. The first page takes about half a minute.

| Setting | What it is |
|---|---|
| `TZ` | Your time zone, such as `America/Chicago` |
| `ALMANAC_LATITUDE`, `ALMANAC_LONGITUDE` | Your place, for the weather, sunrise and sunset |
| `ALMANAC_CALENDARS` | Private `.ics` addresses of your family calendars, with a space between them. Optional. `.env.example` says where Google and iCloud keep them |
| `ALMANAC_PARISH_CALENDARS` | The same for a parish calendar. Its events come after the family's, and its notes about fasting are left out. Optional |
| `ALMANAC_CHURCH` | `new` (the default), `old` (Julian) or `greek` |
| `ALMANAC_UNITS` | `fahrenheit` (the default) or `celsius` |
| `ALMANAC_MORNING`, `ALMANAC_NIGHT`, `ALMANAC_ICON` | When the day's page, Good night and the icon come up: `5:00`, `20:00` and `22:00` |
| `ALMANAC_POCKET` | `yes` also draws a page for a pocket reader (below). Off unless asked for |

- **To keep an event off the kitchen wall,** mark it Private in Google Calendar (under Visibility). Apple's Calendar has no such mark, so put it in a calendar the almanac isn't given.
- **To see if all is well,** run `docker compose exec kitchen-almanac /opt/almanac/bin/python almanac.py health`, or watch the container's health in whatever you use for that. It turns unhealthy when the weather or a calendar has not been fetched for six hours, and says why. The page itself stays quiet about it.
- **To update,** run `docker compose pull && docker compose up -d`.
- **Keep it at home.** The page has no password, so anyone on your network can read your week. Don't open the port to the internet.

On the iPad: tap Share, then Add to Home Screen, to be rid of Safari's bars. To keep it lit, set Settings > Display & Brightness > Auto-Lock to Never.

## In a pocket

An [Xteink X3](https://www.xteink.com/products/xteink-x3) reader running [CrossPoint](https://github.com/crosspoint-reader/crosspoint-reader) 2.0.0 or later can show the day's page while it sleeps. It keeps its books and needs no firmware of our own, only a [plugin](https://github.com/crosspoint-reader/crosspoint-reader/blob/master/docs/plugin-events.md) that is two small text files.

1. Set `ALMANAC_POCKET=yes` and start the almanac again. `http://<that computer's address>:8480/pocket.bmp` should show the page.
2. In `pocket-plugin/almanac/config.json`, put that computer's address, without `/pocket.bmp`. Use its number, such as `192.168.1.10`, not a name.
3. Copy the `almanac` folder into a folder named `plugins` on the reader's card.
4. On the reader, in Settings: turn on Plugins and save your Wi-Fi (Connectivity), and set Sleep Screen to Custom (Display).

It fetches the page as it goes to sleep, and only then: nothing wakes it at midnight. So from `ALMANAC_NIGHT` on it is given tomorrow's page, which is right by morning. Left alone for longer than a day, or away from home, it goes on showing the last page it fetched, with that page's date. The fasts are marks here too, but plans are in plain words, so think before lending it.

## Try the demonstration

This one needs no server. It shows sample facts for December 21, 2026.

Open <https://pmnevill.github.io/kitchen-almanac/> and hold the iPad upright. To see it without Safari's bars, tap Share, then Add to Home Screen.

| Do this | See this |
|---|---|
| Swipe left | The week to come |
| Swipe right | The week past |
| Swipe down | The month |
| Swipe up | Today in detail |
| Swipe the opposite way, or wait two minutes | Back to today |
| Tap | Options: feast, busy week, no weather, night, icon, offline |

On most iPads the page is close to the real screen's size, which makes it a fair test of how far away it can be read. An iPad mini shows it smaller.

Swiping is only for this trial. The real one will have three buttons.

## How it fits together

1. `almanac.py` runs all day. Each minute it sees what is due, fetches it, keeps it in the data folder, draws the pages that would look different, and serves them.
2. `church.py`, `weather.py`, `family.py` and `sun.py` each read one kind of news and put it in the page's own words.
3. `facts.py` gathers those into what each screen needs. `sample.py` holds the same shapes, made up, for the demonstration.
4. `screens.py` lays them out as web pages, using `screens.css` for every size and gap, `art/` for the pictures and `fonts/` for the type. `fit.js` shrinks names and plans that are too long.
   `pocket.py` and `pocket.css` do the same for the pocket page, from the same facts.
5. `render.js` photographs those pages in a browser and saves each as a 1404 × 1872 picture in 16 grays, which is what the panel shows.
6. `docs/index.html` is the iPad page, for the live almanac and the demonstration alike. GitHub Pages serves `docs/` from the `main` branch. `docs/pages/` and `docs/now.json` are made by `npm run build`; don't edit them by hand.

| Address | What it answers |
|---|---|
| `/` | The iPad page |
| `/screen.png` | The picture that is up now. This is all an e-ink display needs; it answers 304 when nothing has changed |
| `/pocket.bmp` | The pocket page, 528 × 792 in four grays; 503 when there is nothing true to show |
| `/now.json` | Which page is up, all the others, and when it stops being true |
| `/health` | 200, or 503 with the reasons |

Where the news comes from:

| News | From | Fetched | Left off the page when older than |
|---|---|---|---|
| Fasts, feasts, saints, readings | [orthocal.info](https://orthocal.info) | Weekly, three months ahead | The months fetched run out |
| Weather | [Open-Meteo](https://open-meteo.com) (CC BY 4.0, free for non-commercial use) | Hourly | 12 hours |
| Plans | Your calendars | Every 10 minutes | 24 hours |
| Sunrise, sunset | Worked out in `sun.py` | Never | Never |

To work on it (needs Python 3.12 or later and Node 22.2 or later):

```sh
pip install -r requirements.txt && npm install && npx playwright install chromium    # once
npm run build                                     # draw and photograph the demonstration
npm test                                          # the facts, pages with far too much on them, and a simulated iPad
```

## Why it is built this way

- **Pictures, not a live web page.** The display only has to fetch and show a picture. If the network or server is down, it keeps the last one.
- **Everything is in this repo, fonts included.** A build doesn't depend on a font service still being there in ten years.
- **Nothing out of date is ever shown.** With no fresh weather, sunrise and sunset take its place, since they are worked out from the date alone. With no news at all, the page becomes a psalm verse with no date on it.
- **It draws only when something changes.** Every change makes an e-ink screen flash.
- **The weather is judged by the daytime.** Forecast services name a day after its worst hour, so drizzle at 3 a.m. would draw rain on a fine day.
- **Great feasts and month saints are named by hand,** in `church.py`, because the source's names are too long for a heading. Change them there.
- **Drawn lines keep their scale.** The angels, star and waves were drawn at different sizes. `screens.py` sizes each one so all their lines come out 3.4 px thick. Don't resize them one at a time.
- **Upright, like an icon.** The frame can hold a real icon one day, and the screen can show one.
- **The fasts are marks, not words.** A kitchen has guests, and how a family fasts is its own business. Every page that comes up by itself shows a small mark at most, and the line under the date counts toward the feast instead of naming the fast. Only the detailed day, which someone has to open, says it in words and explains the marks.
- **Things stay put.** The date, the week and the saints don't move from one day to the next. Only the events between them grow and shrink.
- **Today comes first.** Today's events are larger than the rest and are never cut short. Later days get one line each.
- **Figures change typeface.** IM Fell's 1 looks like a capital I, so "21" read as "2I". `screens.py` sets every figure in EB Garamond.
- **Lines are at least 2 px thick.** Thinner ones turn to gray mush on e-ink.
- **Calm first.** No mark on days without a fast, and only one-off events on the month.

The screen is a 10.3-inch e-ink panel, 1872 × 1404 pixels turned upright, with 16 grays. That is about 227 pixels to the inch, so 50 px type is about 16 point. Letters can be read comfortably, in feet, up to about a tenth of their height in pixels: the temperature from about 9 feet, today's events from about 3.

## Keep private things out

This repo is public. Real events, the calendar address, keys and the home's location must never be committed. The events in `sample.py` and the tests are made up. The real ones come from a `.env` file, which git ignores. The almanac never writes a calendar's address in its log or its health check.

## Credits

The border, heaven, angels, star and waves are Paul's own drawings, © Paul; please ask before reusing them. Everything else is public domain or openly licensed: see [`art/SOURCES.md`](art/SOURCES.md) and the licences in `fonts/`.
