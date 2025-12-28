import httpx
from app.models import ScrapeRequest, ScrapeResult, InteractionData
from app.scraper.parser import parse_html
from datetime import datetime

async def scrape_static(url: str) -> ScrapeResult:
    async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
        response = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })
        response.raise_for_status()
        html = response.text
        
        # Parse
        meta, sections = parse_html(html, str(url))
        
        return ScrapeResult(
            url=str(url),
            scrapedAt=datetime.utcnow().isoformat(),
            meta=meta,
            sections=sections,
            interactions=InteractionData(), # No interactions in static
            errors=[]
        )
