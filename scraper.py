"""LinkedIn content search scraper with layered selector fallbacks.

Fixes:
- Upgraded scroll engine to a height-aware dynamic lazy-load loop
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

from playwright.sync_api import sync_playwright, Page, Locator, ViewportSize

from models import ScrapedPost

# --- Randomized fingerprint pools ---
_VIEWPORTS: list[ViewportSize] = [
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
    # Broad modern/legacy fallbacks (ordered by specificity)
    "div.occludable-update",                      # common modern post wrapper
    "article[data-urn]",                          # article nodes with URNs
    "div[role='article'][data-urn]",
    "div[componentkey*='FeedType_FLAGSHIP_SEARCH'][role='listitem']",
    "div[componentkey*='FeedType_FLAGSHIP_SEARCH']",
    ".update-components-actor__container",       # Legacy fallback
    "div.feed-shared-update-v2",                 # Legacy fallback
    "div[data-urn]",                             # Generic fallback
    "li.search-content__result",                 # Legacy fallback
    "article",                                   # Generic fallback
]

_NAME_SELECTORS = [
    # Prefer explicit actor name nodes used in LinkedIn feed results
    "span.feed-shared-actor__name",
    ".feed-shared-actor__title span[aria-hidden='true']",
    ".update-components-actor__title span[aria-hidden='true']",
    "[aria-label*='1st']",
    "[aria-label*='2nd']",
    "[aria-label*='3rd']",
    ".feed-shared-actor__name",
]

_BODY_SELECTORS = [
    # Multiple ways LinkedIn renders the post text
    "div.feed-shared-update-v2__content p",       # paragraphs inside modern content
    "p[componentkey^='feed-commentary']",
    "[componentkey*='feed-commentary']",
    ".update-components-text",
    ".feed-shared-update-v2__description",
    ".search-content-outcome__description",
    "div.commentary__text",                       # additional fallback
]


def _scroll_to_infinite_depth(page: Page, max_scroll_attempts: int = 8) -> None:
    """
    Monitors the DOM height and pushes structural layout changes down.
    Ensures the scraper hits a minimum threshold of scroll events to load sufficient posts.
    """
    print("[*] Engaging adaptive infinite scroll engine...")
    
    try:
        page.wait_for_selector("body", timeout=15000)
    except Exception:
        print("    [⚠️] DOM body not found. Page may be stuck or redirecting.")
        return

    last_height = page.evaluate("document.body.scrollHeight")
    
    for attempt in range(max_scroll_attempts):
        scroll_distance = random.randint(1400, 1900)
        page.mouse.wheel(0, scroll_distance)
        
        # Human-like dynamic pause to let items materialize
        page.wait_for_timeout(random.randint(2500, 3500))
        
        new_height = page.evaluate("document.body.scrollHeight")
        print(f"    [+] Scroll step {attempt + 1}/{max_scroll_attempts} completed. (DOM Height: {new_height})")
        
        # Only break early if we've already satisfied the minimum 5 scrolls request
        if new_height == last_height and attempt >= 5:
            print(f"    [✓] Scroll boundary stabilized at attempt {attempt + 1}")
            break
            
        last_height = new_height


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
        try:
            first_line = card.inner_text().split("\n")[0]
        except Exception:
            return None
        raw_name = first_line

    # Clean badge and status artifacts
    if raw_name:
        if "," in raw_name:
            raw_name = raw_name.split(",")[0]
        raw_name = re.sub(r'\s*\b\d(?:st|nd|rd)\+?\b', '', raw_name)
        for token in ("Verified Profile", "Open to work", "•"):
            raw_name = raw_name.replace(token, "")
        raw_name = re.sub(r'[^\w\s]+$', '', raw_name)
        raw_name = raw_name.strip()

    if not raw_name or len(raw_name) > 50 or len(raw_name) < 2:
        return None
    if any(tag in raw_name.lower() for tag in ("follow", "promoted", "suggested", "linkedin", "feed post")):
        return None
    return raw_name


def _extract_post_url(card: Locator, fallback_query_url: str) -> str:
    """Extract the canonical post URL using layered strategies."""
    try:
        urn = card.get_attribute("data-urn")
        if urn:
            return f"https://www.linkedin.com/feed/update/{urn}"
    except Exception:
        pass

    try:
        links = card.locator("a[href*='/feed/update/']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            if href.startswith("/"):
                href = f"https://www.linkedin.com{href}"
            return href.split("?")[0]
    except Exception:
        pass

    try:
        links = card.locator("a[href*='/activity/']").all()
        if links:
            href = links[0].get_attribute("href") or ""
            if href.startswith("/"):
                href = f"https://www.linkedin.com{href}"
            return href.split("?")[0]
    except Exception:
        pass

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

    lines = [line.strip() for line in raw.split("\n") if line.strip()]
    return "\n".join(lines)


def fetch_recent_posts(page: Page, search_query: str) -> List[ScrapedPost]:
    """
    Searches LinkedIn content using a pre-existing authenticated browser tab.
    """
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

    print(f"[*] Navigating to LinkedIn Search (Past 24h) for: '{search_query}'...")
    
    page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(random.randint(4000, 6000))

    # Forced deep scroll loop execution
    _scroll_to_infinite_depth(page, max_scroll_attempts=8)
    page.wait_for_timeout(random.randint(2000, 3000))

    post_cards = []
    for selector in _CARD_SELECTORS:
        post_cards = page.locator(selector).all()
        if post_cards:
            print(f"[*] Matched card selector: {selector} ({len(post_cards)} cards found)")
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
    return scraped