# The whole almanac in one container: gathers the news, draws the pages, serves them on port 8480.
#
# The pages are photographed by Chromium. Microsoft's Playwright image has it, but also two other browsers and
# 3 GB, so only Chromium's windowless build, Node and the Playwright library are taken from it. Its version must
# match package.json's.
FROM mcr.microsoft.com/playwright:v1.63.0-noble AS browser
WORKDIR /app
COPY package.json ./
RUN PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install --no-audit --no-fund
RUN mkdir /only && cp -r /ms-playwright/chromium_headless_shell-* /only/ && cp "$(command -v node)" /node

FROM ubuntu:24.04
LABEL org.opencontainers.image.source=https://github.com/pmnevill/kitchen-almanac
WORKDIR /app
COPY --from=browser /node /usr/local/bin/node
COPY --from=browser /app/node_modules node_modules
COPY requirements.txt ./
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3-venv tzdata ca-certificates \
 && node node_modules/playwright/cli.js install-deps chromium-headless-shell \
 && python3 -m venv /opt/almanac && /opt/almanac/bin/pip install --no-cache-dir -r requirements.txt \
 && rm -rf /var/lib/apt/lists/*
COPY --from=browser /only /ms-playwright
COPY *.py *.js *.css ./
COPY art art
COPY fonts fonts
COPY docs/index.html docs/icon.png docs/
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright ALMANAC_DATA=/data HOME=/tmp PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN mkdir /data && chown 1000:1000 /data
VOLUME /data
USER 1000:1000
EXPOSE 8480
# Unhealthy when the forecast or a calendar has not been fetched for six hours, or the pages can't be drawn.
HEALTHCHECK --interval=5m --timeout=15s --start-period=5m --retries=2 CMD ["/opt/almanac/bin/python", "almanac.py", "health"]
CMD ["/opt/almanac/bin/python", "almanac.py"]
