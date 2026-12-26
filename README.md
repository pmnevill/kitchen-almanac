# Kitchen almanac

A handmade e-ink page for the kitchen. It shows the church day with its fasts and feasts, the weather, the week ahead and the saints commemorated, in the manner of a printed almanac and the engravings of Mount Athos.

**Status:** proof of concept. The screens are drawn upright and can be tried on an iPad. They show sample facts for December 21, 2026; nothing is live yet.

<img src="docs/pages/today.png" alt="The day page" width="480">

## Try it on an iPad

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

1. `sample.py` holds the facts: dates, fasts, saints, weather, events.
2. `screens.py` lays them out as web pages, using `screens.css` for every size and gap, `art/` for the pictures and `fonts/` for the type.
3. `render.js` photographs those pages in a browser and saves each as a 1404 × 1872 picture in 16 grays, which is what the panel shows.
4. `docs/` is the iPad page. GitHub Pages serves it from the `main` branch. `docs/pages/` is made by step 3; don't edit it by hand.

To rebuild after a change (needs Python 3.12 or later and Node 22.2 or later):

```sh
npm install && npx playwright install chromium    # once
npm run build                                     # draw and photograph every screen
npm test                                          # try the swipes in a simulated iPad
```

## Why it is built this way

- **Pictures, not a live web page.** The display only has to fetch and show a picture. If the network or server is down, it keeps the last one.
- **Everything is in this repo, fonts included.** A build doesn't depend on a font service still being there in ten years.
- **Nothing out of date is ever shown.** With no fresh weather, sunrise and sunset take its place, since they are worked out from the date alone. With no news at all, the page becomes a psalm verse with no date on it.
- **Drawn lines keep their scale.** The sun, moon, angels, star and waves were drawn at different sizes. `screens.py` sizes each one so all their lines come out 3.4 px thick. Don't resize them one at a time.
- **Upright, like an icon.** The frame can hold a real icon one day, and the screen can show one.
- **The fasts are marks, not words.** A kitchen has guests, and how a family fasts is its own business. Every page that comes up by itself shows a small mark at most, and the line under the date counts toward the feast instead of naming the fast. Only the detailed day, which someone has to open, says it in words and explains the marks.
- **Things stay put.** The date, the week and the saints don't move from one day to the next. Only the events between them grow and shrink.
- **Today comes first.** Today's events are larger than the rest and are never cut short. Later days get one line each.
- **Figures change typeface.** IM Fell's 1 looks like a capital I, so "21" read as "2I". `screens.py` sets every figure in EB Garamond.
- **Lines are at least 2 px thick.** Thinner ones turn to gray mush on e-ink.
- **Calm first.** No mark on days without a fast, and only one-off events on the month.

The screen is a 10.3-inch e-ink panel, 1872 × 1404 pixels turned upright, with 16 grays. That is about 227 pixels to the inch, so 50 px type is about 16 point. Letters can be read comfortably, in feet, up to about a tenth of their height in pixels: the temperature from about 9 feet, today's events from about 3.

## Keep private things out

This repo is public. Real events, the calendar address, keys and the home's location must never be committed. The events in `sample.py` are made up. When the live version is built, those come from a `.env` file, which git ignores.

## Credits

The border, heaven, angels, sun and moon discs, star and waves are Paul's own drawings, © Paul; please ask before reusing them. Everything else is public domain or openly licensed: see [`art/SOURCES.md`](art/SOURCES.md) and the licences in `fonts/`.
