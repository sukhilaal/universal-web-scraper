import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from app.models import ScrapeRequest, ScrapeResponse
from datetime import datetime

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/scrape", response_model=ScrapeResponse)
async def scrape(request: ScrapeRequest):
    try:
        from app.scraper.core import scrape_url
        result = await scrape_url(str(request.url))
        return {"result": result}
    except Exception as e:
        # Fallback error handling
        # In a real scenario we might want to capture this in the 'errors' field of a partial result
        # But for now let's just return 500 or validation error
        raise HTTPException(status_code=500, detail=str(e))
