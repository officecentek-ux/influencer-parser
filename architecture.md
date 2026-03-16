
from playwright.async_api import async_playwright

async def scrape_channels(keywords, limit):

    channels = []
    collected = set()

    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        for keyword in keywords:

            url = f"https://www.youtube.com/results?search_query={keyword}"

            await page.goto(url)
            await page.wait_for_timeout(4000)

            videos = await page.query_selector_all("ytd-video-renderer")

            for video in videos:

                channel = await video.query_selector("ytd-channel-name a")

                if not channel:
                    continue

                name = await channel.inner_text()
                link = await channel.get_attribute("href")

                if not link:
                    continue

                link = "https://youtube.com" + link

                if link in collected:
                    continue

                collected.add(link)

                channels.append({
                    "channel_name": name,
                    "channel_url": link,
                    "keyword": keyword
                })

                if len(channels) >= limit:
                    break

            if len(channels) >= limit:
                break

        await browser.close()

    return channels
