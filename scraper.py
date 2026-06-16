"""LinkedIn content search scraper with layered selector fallbacks.

Fixes:
- Multi-tier CSS selector chains with graceful degradation
- Randomized viewport, user-agent, and timing fingerprints
- Proper resource cleanup via try/finally
- Returns typed ScrapedPost dataclass instances
- Configurable scroll depth and page load delays
"""

from __future__ import annotations

import os
import random
import re
import time
import urllib.parse
from typing import List

from playwright.sync_api import sync_playwright, Page, Locator

from models import ScrapedPost

# --- Randomized fingerprint pools ---
_VIEWPORTS = [
    {"width": 1440, "height": 900},
    {"width": 1366, "height": 768},
    {"width": 1536, "height": 864},
    {"width": 1280, "height": 800},
    {"width": 1920, "height": 1080},
]

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
]

# --- Multi-tier CSS selector chains (degrade gracefully) ---
_CARD_SELECTORS = [
    "div[componentkey*='FeedType_FLAGSHIP_SEARCH'][role='listitem']",
    "div[componentkey*='FeedType_FLAGSHIP_SEARCH']",
    ".update-components-actor__container",       # Legacy fallback
    "div.feed-shared-update-v2",                 # Legacy fallback
    "div[data-urn]",                             # Legacy fallback
    "li.search-content__result",                 # Legacy fallback
    "article",                                    # Legacy fallback
]

_NAME_SELECTORS = [
    "[aria-label*='1st']",
    "[aria-label*='2nd']",
    "[aria-label*='3rd']",
    ".update-components-actor__title span[aria-hidden='true']",
    ".feed-shared-actor__title span[aria-hidden='true']",
    ".feed-shared-actor__name",
]

_BODY_SELECTORS = [
    "p[componentkey^='feed-commentary']",
    "[componentkey*='feed-commentary']",
    ".update-components-text",
    ".feed-shared-update-v2__description",
    ".search-content-outcome__description",
]


def _human_scroll(page: Page) -> None:
    """Simulate organic scroll behavior with randomized cadence."""
    scroll_px = random.randint(300, 900)
    pause_sec = random.uniform(1.0, 4.0)
    page.mouse.wheel(0, scroll_px)
    time.sleep(pause_sec)


def _random_micro_pause() -> None:
    """Inject a short random delay to break timing regularity."""
    time.sleep(random.uniform(0.3, 1.2))


def _try_locators(parent: Locator | Page, selectors: list[str]) -> Locator | None:
    """Try multiple CSS selectors and return the first that matches."""
    for sel in selectors:
        loc = parent.locator(sel).first
        try:
            if loc.count() > 0:
                return loc
        except Exception:
            continue
    return None


def _extract_name(card: Locator) -> str | None:
    """Extract recruiter name from a card using multi-tier selectors."""
    name_loc = _try_locators(card, _NAME_SELECTORS)
    if name_loc:
        try:
            aria_label = name_loc.get_attribute("aria-label")
            if aria_label:
                raw_name = aria_label
            else:
                raw_name = name_loc.inner_text().strip()
        except Exception:
            raw_name = name_loc.inner_text().strip()
    else:
        # Fallback: first line of the card text
        try:
            first_line = card.inner_text().split("\n")[0]
        except Exception:
            return None
        raw_name = first_line

    # Clean badge and status artifacts
    if raw_name:
        if "," in raw_name:
            raw_name = raw_name.split(",")[0]
        # Remove connection degrees like 1st, 2nd, 3rd, 3rd+
        raw_name = re.sub(r'\s*\b\d(?:st|nd|rd)\+?\b', '', raw_name)
        # Strip remaining typical words/artifacts
        for token in ("Verified Profile", "Open to work", "•"):
            raw_name = raw_name.replace(token, "")
        # Strip any trailing plus signs or non-word chars except spaces
        raw_name = re.sub(r'[^\w\s]+$', '', raw_name)
        raw_name = raw_name.strip()

    # Reject garbage names
    if not raw_name or len(raw_name) > 50 or len(raw_name) < 2:
        return None
    if any(tag in raw_name.lower() for tag in ("follow", "promoted", "suggested", "linkedin", "feed post")):
        return None
    return raw_name


def _extract_post_url(card: Locator, fallback_query_url: str) -> str:
    """Extract the canonical post URL using layered strategies."""
    # Strategy A: data-urn attribute
    try:
        urn = card.get_attribute("data-urn")
        if urn:
            return f"https://www.linkedin.com/feed/update/{urn}"
    except Exception:
        pass

    # Strategy B: direct feed update link
    try:
        links = card.locator("a[href*='/feed/update/']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            if href.startswith("/"):
                href = f"https://www.linkedin.com{href}"
            return href.split("?")[0]
    except Exception:
        pass

    # Strategy C: activity link
    try:
        links = card.locator("a[href*='/activity/']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            if href.startswith("/"):
                href = f"https://www.linkedin.com{href}"
            return href.split("?")[0]
    except Exception:
        pass

    # Strategy D: any link containing highlightedUpdateUrn (common in group posts)
    try:
        links = card.locator("a[href*='highlightedUpdateUrn=']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            match = re.search(r'highlightedUpdateUrn=([^&]+)', href)
            if match:
                urn = urllib.parse.unquote(match.group(1))
                return f"https://www.linkedin.com/feed/update/{urn}"
    except Exception:
        pass

    # Strategy E: recruiter profile link as a high-quality fallback
    try:
        links = card.locator("a[href*='/in/']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            if href:
                if href.startswith("/"):
                    href = f"https://www.linkedin.com{href}"
                return href.split("?")[0]
    except Exception:
        pass

    return fallback_query_url


def _extract_body(card: Locator) -> str:
    """Extract post body text using multi-tier selectors."""
    body_loc = _try_locators(card, _BODY_SELECTORS)
    if body_loc:
        try:
            raw = body_loc.inner_text()
        except Exception:
            raw = card.inner_text()
    else:
        raw = card.inner_text()

    # Clean blank lines
    lines = [line.strip() for line in raw.split("\n") if line.strip()]
    return "\n".join(lines)


def fetch_recent_posts(search_query: str) -> List[ScrapedPost]:
    """
    Launch headful Chromium, search LinkedIn content, and return
    structured ScrapedPost instances.
    """
    auth_path = "auth_state.json"
    if not os.path.exists(auth_path):
        raise FileNotFoundError(
            f"Missing {auth_path}. Run auth_generator.py first!"
        )

    encoded_query = urllib.parse.quote(search_query)
    target_url = (
        f"https://www.linkedin.com/search/results/content/"
        f"?datePosted=%22past-24h%22"
        f"&keywords={encoded_query}"
        f"&origin=FACETED_SEARCH"
        f'&sortBy=%22date_posted%22'
    )
    fallback_url = f"https://www.linkedin.com/search/results/content/?keywords={encoded_query}"

    scraped: list[ScrapedPost] = []
    seen_urls: set[str] = set()

    viewport = random.choice(_VIEWPORTS)
    user_agent = random.choice(_USER_AGENTS)

    browser = None
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context(
                storage_state=auth_path,
                viewport=viewport,
                user_agent=user_agent,
                locale="en-US",
                timezone_id="America/New_York",
            )
            # Mask Playwright's navigator.webdriver flag
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            """)

            page = context.new_page()

            print(f"[*] Navigating to LinkedIn Search (Past 24h) for: '{search_query}'...")
            print(f"    Viewport: {viewport['width']}x{viewport['height']} | UA rotated")
            page.goto(target_url, wait_until="domcontentloaded", timeout=30000)

            # Human-like initial load wait
            page.wait_for_timeout(random.randint(4000, 7000))

            # Scroll to load dynamic content
            num_scrolls = random.randint(2, 4)
            for _ in range(num_scrolls):
                _human_scroll(page)
            page.wait_for_timeout(random.randint(2000, 4000))

            # Resolve card containers via tiered selectors
            post_cards = []
            for selector in _CARD_SELECTORS:
                post_cards = page.locator(selector).all()
                if post_cards:
                    print(f"[*] Matched card selector: {selector} ({len(post_cards)} cards)")
                    break

            if not post_cards:
                print("[⚠️] No post cards found with any selector tier.")
                return scraped

            for card in post_cards:
                try:
                    _random_micro_pause()

                    name = _extract_name(card)
                    if name is None:
                        continue

                    post_url = _extract_post_url(card, fallback_url)
                    canonical_url = post_url.split("?")[0]

                    if canonical_url in seen_urls:
                        continue

                    body = _extract_body(card)
                    if len(body) < 100:
                        continue

                    try:
                        post = ScrapedPost(
                            recruiter_name=name,
                            post_url=canonical_url,
                            raw_snippet=body,
                        )
                    except ValueError:
                        continue

                    seen_urls.add(canonical_url)
                    scraped.append(post)

                except Exception:
                    continue

            print(f"[✓] Captured {len(scraped)} verified post payloads.")

        finally:
            if browser:
                browser.close()

    return scraped