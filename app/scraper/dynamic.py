from playwright.async_api import async_playwright
from app.models import ScrapeResult, InteractionData
from app.scraper.parser import parse_html
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

async def scrape_dynamic(url: str, headless: bool = True) -> ScrapeResult:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        # Enable some noise filtering via simple request blocking or injection if needed
        # context.route(...) could be used to block analytics/ads
        
        page = await context.new_page()
        
        interactions_data = InteractionData(clicks=[], scrolls=0, pages=[])
        visited_pages_content = []

        try:
            # --- 1. Navigation ---
            logger.info(f"Navigating to {url}")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            interactions_data.pages.append(url)
            
            # --- 2. Noise Filtering ---
            await filter_noise(page)

            # --- 3. Interaction Loop (Scroll/Click/Paginate) ---
            # Strategy:
            # We want depth >= 3. This can be 3 scrolls OR 3 pages.
            # We will prioritize scrolling/clicking "load more" on the current page to expanding the DOM.
            # If that fails to produce content change, we look for pagination.

            max_depth = 3
            current_depth = 0
            
            while current_depth < max_depth:
                start_height = await page.evaluate("document.body.scrollHeight")
                
                # A. Try Clicking "Load More" or Tabs
                # Heuristic selectors for load more
                clicked = await try_click_load_more(page)
                if clicked:
                    interactions_data.clicks.append(clicked)
                    await page.wait_for_load_state("networkidle")
                
                # B. Try Scroll
                # Scroll to bottom
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                interactions_data.scrolls += 1
                await page.wait_for_timeout(2000) # Wait for potential loading
                
                new_height = await page.evaluate("document.body.scrollHeight")
                
                if new_height > start_height or clicked:
                    # Content expanded, stay on this page
                    current_depth += 1
                    logger.info(f"Page expanded. Depth: {current_depth}")
                else:
                    # C. Try Pagination (Next Page)
                    # If we couldn't expand, look for a next link
                    next_url = await get_next_page_url(page)
                    if next_url and next_url not in interactions_data.pages:
                        logger.info(f"Navigating to next page: {next_url}")
                        
                        # Snapshot current before leaving? 
                        # Ideally we want to aggregate. But replacing the page object is cleaner for Playwright.
                        # Let's save the current parsed sections before navigating?
                        # No, simpler: Navigate, and we will just collect sections from the FINAL state of the LAST page 
                        # OR we collect from all?
                        # Requirement: "Return section-aware JSON".
                        # If I visit 3 pages, I should probably return sections from all 3 combined, 
                        # or just the accumulated DOM if it's SPA.
                        # If it's multi-page standard navigation, we must Snapshot NOW.
                        
                        html = await page.content()
                        visited_pages_content.append((html, page.url))
                        
                        await page.goto(next_url, wait_until="networkidle")
                        interactions_data.pages.append(next_url)
                        await filter_noise(page)
                        current_depth += 1
                    else:
                        # No more actions possible
                        break

            # --- 4. Final Snapshot & Parse ---
            html = await page.content()
            visited_pages_content.append((html, page.url))
            
            # Aggregate sections
            # We might have duplicates if we strictly appended. 
            # If we stayed on the same page (infinite scroll), 'visited_pages_content' has 1 entry (the final state).
            # If we navigated (pagination), it has multiple.
            
            all_sections = []
            final_meta = None
            
            for i, (p_html, p_url) in enumerate(visited_pages_content):
                meta, sections = parse_html(p_html, p_url)
                if i == 0:
                    final_meta = meta
                
                # Make section IDs unique across pages
                for s in sections:
                    s.id = f"p{i}-{s.id}"
                    all_sections.append(s)

            return ScrapeResult(
                url=url,
                scrapedAt=datetime.utcnow().isoformat(),
                meta=final_meta,
                sections=all_sections,
                interactions=interactions_data,
                errors=[]
            )
            
        except Exception as e:
            logger.error(f"Playwright error: {e}")
            raise
            
        finally:
            await browser.close()

async def filter_noise(page):
    """Hide cookies, popups, etc."""
    # Common selectors for cookie banners and modal overlays
    selectors = [
        "#onetrust-banner-sdk", 
        ".fc-consent-root", 
        "[id*='cookie']", 
        "[class*='cookie']",
        "[id*='newsletter']",
        "[class*='popup']",
        "[class*='modal']"
    ]
    # We won't block execution if these aren't found, just try to hide
    css = ", ".join(selectors) + " { display: none !important; }"
    try:
        await page.add_style_tag(content=css)
    except:
        pass

async def try_click_load_more(page) -> str:
    """Try to click a load more button. Returns selector if clicked."""
    # Heuristic selectors
    candidates = [
        "button[class*='load-more']", 
        "button[class*='show-more']",
        "a[class*='load-more']",
        "text=/^Load more$/i",
        "text=/^Show more$/i"
    ]
    
    for sel in candidates:
        try:
            if await page.is_visible(sel, timeout=500):
                await page.click(sel, timeout=1000)
                return sel
        except:
            continue
    return ""

async def get_next_page_url(page) -> str:
    """Find next page URL."""
    # 1. <link rel="next">
    try:
        el = await page.query_selector("link[rel='next']")
        if el:
            href = await el.get_attribute("href")
            if href:
                return href
    except:
        pass
        
    # 2. <a> with "Next" text or certain classes
    candidates = [
        "a[rel='next']",
        "a:text-is('Next')",
        "a:text-is('Next Page')",
        "a[class*='pagination-next']"
    ]
    for sel in candidates:
        try:
            el = await page.query_selector(sel)
            if el:
                href = await el.get_attribute("href")
                if href:
                    # Ensure absolute
                    return href # Playwright usually returns resolved? No, create global parsing logic if needed
                    # Wait, get_attribute('href') returns raw. property 'href' returns absolute.
                    # We can evaluate to get absolute.
                    return await page.evaluate("(element) => element.href", el)
        except:
            continue
    return ""
