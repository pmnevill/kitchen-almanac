# Kitchen almanac

A handmade e-ink page for the kitchen. It shows the church day with its fasts and feasts, the weather, the week ahead and the saints commemorated, in the manner of a printed almanac and the engravings of Mount Athos.

**Status:** proof of concept. The screens are drawn and can be tried on an iPad. They show sample facts for December 21, 2026; nothing is live yet.

![The day page](docs/pages/today.png)

## Try it on an iPad

Open <https://pmnevill.github.io/kitchen-almanac/> and turn the iPad on its side. To see it without Safari's bars, tap Share, then Add to Home Screen.

| Do this | See this |
|---|---|
| Swipe left | The week to come |
| Swipe right | The week past |
| Swipe down | The month |
| Swipe up | Today in detail |
| Swipe the opposite way, or wait two minutes | Back to today |
| Tap | Options: feast, busy week, no weather, night, offline |

On most iPads the page is close to the real screen's size, which makes it a fair test of what can be read from across the room. An iPad mini shows it much smaller.

## How it fits together

1. `sample.py` holds the facts: dates, fasts, saints, weather, events.
2. `screens.py` lays them out as web pages, using `screens.css` for every size and gap, `art/` for the pictures and `fonts/` for the type.
3. `render.js` photographs those pages in a browser and saves each as a 1872 × 1404 picture in 16 grays, which is what the panel shows.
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
- **Nothing out of date is ever shown.** With no fresh weather, today's fast takes its place. With no news at all, the page becomes a psalm verse with no date on it.
- **Drawn lines keep their scale.** The sun, moon, angels, star and waves were drawn at different sizes. `screens.py` sizes each one so all their lines come out 3.4 px thick. Don't resize them one at a time.
- **Small pictures are inked heavier.** Lines thinner than about 2 px turn to gray mush on e-ink, so the turnip, fish and clouds have bolder small versions.
- **Calm first.** One line for each day in the event list, no picture on days without a fast, and only one-off events on the month.

The panel is the [reTerminal E1003](https://www.seeedstudio.com/reTerminal-E1003-p-6731.html) ($159.90 in December 2026): 10.3 inches, about 227 pixels to the inch. At that density 52 px type is about 16 point.

## Keep private things out

This repo is public. Real events, the calendar address, keys and the home's location must never be committed. The events in `sample.py` are made up. When the live version is built, those come from a `.env` file, which git ignores.

## Credits

The border, heaven, angels, sun and moon discs, star and waves are Paul's own drawings, © Paul; please ask before reusing them. Everything else is public domain or openly licensed: see [`art/SOURCES.md`](art/SOURCES.md) and the licences in `fonts/`.
