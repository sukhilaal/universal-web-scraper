from fastapi.testclient import TestClient
from app.main import app
from app.models import ScrapeRequest
from unittest.mock import patch, AsyncMock

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Universal Website Scraper" in response.text

def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@patch("app.scraper.core.scrape_url")
def test_scrape_endpoint(mock_scrape):
    # Setup mock
    mock_result = {
        "url": "https://example.com",
        "scrapedAt": "2023-10-01T12:00:00Z",
        "meta": {"title": "Test"},
        "sections": [],
        "interactions": {"clicks": [], "scrolls": 0, "pages": []},
        "errors": []
    }
    mock_scrape.return_value = mock_result

    # Test
    payload = {"url": "https://example.com"}
    response = client.post("/scrape", json=payload)
    
    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    assert data["result"]["url"] == "https://example.com"
    assert data["result"]["meta"]["title"] == "Test"
