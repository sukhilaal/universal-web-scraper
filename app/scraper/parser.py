from bs4 import BeautifulSoup, Tag
from typing import List, Optional
from urllib.parse import urljoin
from app.models import Section, SectionContent, Meta, Link, Image
import uuid

def clean_text(text: str) -> str:
    return " ".join(text.split())

def extract_meta(soup: BeautifulSoup, url: str) -> Meta:
    title = soup.title.string if soup.title else ""
    if not title:
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", "")
    
    description = ""
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc:
        description = meta_desc.get("content", "")
    if not description:
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            description = og_desc.get("content", "")

    language = "en"
    html_tag = soup.find("html")
    if html_tag and html_tag.get("lang"):
        language = html_tag.get("lang")

    canonical = url
    link_canon = soup.find("link", rel="canonical")
    if link_canon:
        canonical = link_canon.get("href", "")
        # Ensure absolute URL
        if not canonical.startswith("http"):
             canonical = urljoin(url, canonical)
            
    return Meta(
        title=title.strip(),
        description=description.strip(),
        language=language,
        canonical=canonical
    )

def extract_content(element: Tag, url: str) -> SectionContent:
    # Text
    text = clean_text(element.get_text(" ", strip=True))
    
    # Headings
    headings = [clean_text(h.get_text()) for h in element.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]

    # Links
    links = []
    for a in element.find_all("a", href=True):
        href = a.get("href")
        absolute_href = urljoin(url, href)
        link_text = clean_text(a.get_text())
        if link_text:
            links.append(Link(text=link_text, href=absolute_href))
    
    # Images
    images = []
    for img in element.find_all("img", src=True):
        src = img.get("src")
        absolute_src = urljoin(url, src)
        alt = img.get("alt", "")
        images.append(Image(src=absolute_src, alt=alt))

    # Lists
    lists = []
    for ul in element.find_all(["ul", "ol"]):
        items = [clean_text(li.get_text()) for li in ul.find_all("li")]
        if items:
            lists.append(items)
            
    # Tables - simplistic extraction
    tables = []
    for tbl in element.find_all("table"):
        rows = []
        for tr in tbl.find_all("tr"):
            cells = [clean_text(td.get_text()) for td in tr.find_all(["td", "th"])]
            if cells:
                rows.append(cells)
        if rows:
            tables.append(rows)

    return SectionContent(
        headings=headings,
        text=text,
        links=links,
        images=images,
        lists=lists,
        tables=tables
    )

def parse_html(html: str, url: str) -> tuple[Meta, List[Section]]:
    soup = BeautifulSoup(html, "html.parser")
    meta = extract_meta(soup, url)
    
    sections: List[Section] = []
    
    # Strategy: Identify semantic landmarks
    landmarks = [
        ("header", "header"),
        ("nav", "nav"),
        ("main", "section"), # treat main as a container of sections usually, but could be a section itself
        ("footer", "footer"),
        ("aside", "unknown")
    ]
    
    # 1. Try to find semantic tags directly
    # If we find a <main>, we usually want to decompose its children if they are sections
    main_tag = soup.find("main")
    if main_tag:
        # Check for direct children articles or sections
        children_sections = main_tag.find_all(["section", "article"], recursive=False)
        if children_sections:
            for i, child in enumerate(children_sections):
                 sections.append(create_section(child, f"section-{i}", "section", url))
        else:
            # Main is just one big blob
            sections.append(create_section(main_tag, "main-content", "section", url))
            
        # Add Header/Nav/Footer if they exist outside main
        for tag_name, sec_type in [("header", "hero"), ("nav", "nav"), ("footer", "footer")]:
            tag = soup.find(tag_name) # simplified: find first
            if tag: 
                 sections.append(create_section(tag, f"{tag_name}-0", sec_type, url))

    else:
        # Fallback: Find all top-level semantic tags or large divs
        # For now, let's just grab explicit tags if main is missing
        found_any = False
        for tag_name, sec_type in landmarks:
             for i, tag in enumerate(soup.find_all(tag_name)):
                 sections.append(create_section(tag, f"{tag_name}-{i}", sec_type, url))
                 found_any = True
        
        if not found_any:
            # Fallback 2: Everything is one body section (or maybe basic body split?)
            # Just grab body
            if soup.body:
                sections.append(create_section(soup.body, "body-content", "unknown", url))
    
    # Sort or cleanup might be needed, but list append order is decent.
    return meta, sections

def create_section(element: Tag, sec_id: str, sec_type: str, url: str) -> Section:
    content = extract_content(element, url)
    
    # Derive Label
    label = sec_type.capitalize()
    if content.headings:
        label = content.headings[0]
    elif content.text:
        words = content.text.split()
        label = " ".join(words[:5]) + ("..." if len(words) > 5 else "")
    
    raw_html = str(element)[:1000]
    truncated = len(str(element)) > 1000
    
    return Section(
        id=sec_id + "-" + uuid.uuid4().hex[:4],
        type=sec_type,
        label=label,
        sourceUrl=url,
        content=content,
        rawHtml=raw_html,
        truncated=truncated
    )
