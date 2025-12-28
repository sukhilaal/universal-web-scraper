# Design Notes

## Static vs JS Fallback

- **Strategy**: 
    1. Attempt to fetch URL with `httpx`.
    2. Check response content length and presence of critical tags (e.g., `main`, `article`, or substantial `div` content). 
    3. If content seems sparse (total text length < 500 chars) or if the title is missing, switch to Playwright (`scrape_dynamic`).
    4. This hybrid approach ensures speed for static sites (Wikipedia) and correctness for SPAs (Vercel).

## Wait Strategy for JS

- [x] Network idle
- [x] Fixed sleep
- [ ] Wait for selectors
- **Details**: 
    - We use `page.goto(url, wait_until="networkidle", timeout=30000)` for the initial load.
    - For interactions (clicks/scrolls), we wait for `networkidle` again if possible, or fall back to a short fixed sleep (`2000ms`) to allow animations/rendering to settle.

## Click & Scroll Strategy

- **Click flows implemented**: 
    - We look for common "Load More", "Show More" buttons using generalized CSS selectors and text matching (e.g., `button[class*='load-more']`, `text=/^Load more$/i`).
    - We basically treat these as "Expanders".
- **Scroll / pagination approach**:
    - We attempt to scroll to the bottom of the page 3 times.
    - If scrolling or clicking expands the content (height increases), we stay on the page.
    - If not, we attempt to find a "Next" page link (`rel='next'`, `text='Next'`, etc.) and navigate to it.
    - We aggregate sections from all visited states/pages.
- **Stop conditions**: 
    - Max depth of 3 (where depth increases on scroll expansion OR page navigation).

## Section Grouping & Labels

- **How you group DOM into sections**:
    - Primary strategy: `<section>`, `<article>`, `<header>`, `<footer>`, `<nav>`.
    - Fallback: Checks for `main > section/article`.
    - If semantic tags are sparse, we scan for headers (`h1`-`h6`) in the future (currently using landmarks).
- **How you derive section `type` and `label`**:
    - **Type**: Mapped from tag name (e.g., `nav` -> `nav`, `section` -> `section`).
    - **Label**: Extracted from the first child Header (`h1`-`h6`). If missing, truncate the first 5 words of text.

## Noise Filtering & Truncation

- **What you filter out**: 
    - We inject CSS to hide known cookie banners and popups (`#onetrust-banner-sdk`, `.fc-consent-root`, etc.) before interaction.
- **How you truncate `rawHtml` and set `truncated`**:
    - `rawHtml` is sliced to 1000 characters.
    - `truncated` flag is set to true if the original length exceeded 1000.
