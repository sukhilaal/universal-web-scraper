import logging
from app.models import ScrapeResult, ScrapeError
from app.scraper.static import scrape_static
from app.scraper.dynamic import scrape_dynamic

logger = logging.getLogger(__name__)

def is_insufficient(result: ScrapeResult) -> bool:
    """Heuristic to determine if static scrape was insufficient."""
    # 1. No sections found
    if not result.sections:
        return True
    
    # 2. Total text length is small
    total_text_len = sum(len(s.content.text) for s in result.sections)
    if total_text_len < 500:
        return True
        
    # 3. Check for typical JS-loader signs (e.g. key elements missing) - simplified check
    # If title is generic or missing and content is thin
    if not result.meta.title and total_text_len < 1000:
        return True
        
    return False

async def scrape_url(url: str) -> ScrapeResult:
    # 1. Try static
    try:
        logger.info(f"Attempting static scrape for {url}")
        static_result = await scrape_static(url)
        
        if not is_insufficient(static_result):
            logger.info("Static scrape sufficient.")
            return static_result
            
        logger.info("Static scrape insufficient, falling back to dynamic.")
    except Exception as e:
        logger.warning(f"Static scrape failed: {e}. Falling back to dynamic.")

    # 2. Fallback to dynamic
    try:
        return await scrape_dynamic(url)
    except Exception as e:
        # If dynamic also fails, return an error result or re-raise
        # Returning a safe error result
        return ScrapeResult(
            url=url,
            scrapedAt="",
            meta={}, # Pydantic defaults handles empty
            sections=[],
            interactions={},
            errors=[ScrapeError(message=str(e), phase="dynamic_scrape")]
        )
