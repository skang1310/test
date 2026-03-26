"""News article scraping and content extraction service."""

import re
import httpx
from typing import Optional


async def scrape_news_article(url: str) -> dict:
    """Scrape a news article and extract title, content, and metadata."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        html = response.text

    title = _extract_title(html)
    content = _extract_content(html)
    description = _extract_meta(html, "description")
    keywords = _extract_meta(html, "keywords")
    og_image = _extract_og(html, "image")

    return {
        "url": url,
        "title": title,
        "content": content,
        "description": description,
        "keywords": keywords,
        "og_image": og_image,
    }


def _extract_title(html: str) -> str:
    """Extract article title from HTML."""
    # Try og:title first
    og = _extract_og(html, "title")
    if og:
        return og

    # Try <title> tag
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
    if match:
        title = match.group(1).strip()
        # Clean common suffixes like " - 뉴스사이트"
        title = re.split(r"\s*[-|]\s*", title)[0].strip()
        return _clean_html(title)

    return ""


def _extract_content(html: str) -> str:
    """Extract main article content from HTML."""
    # Remove script, style, nav, header, footer, aside tags
    cleaned = re.sub(
        r"<(script|style|nav|header|footer|aside|iframe|form|button|input|select|svg|path|noscript)[^>]*>.*?</\1>",
        " ",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Try common article content selectors via pattern matching
    content = ""

    # Pattern 1: <article> tag
    article_match = re.search(r"<article[^>]*>(.*?)</article>", cleaned, re.DOTALL | re.IGNORECASE)
    if article_match:
        content = article_match.group(1)

    # Pattern 2: Common news article class patterns
    if not content or len(_clean_html(content)) < 100:
        for pattern in [
            r'<div[^>]*class="[^"]*(?:article[_-]?(?:body|content|text)|news[_-]?(?:body|content|text)|story[_-]?(?:body|content)|content[_-]?body|post[_-]?content)[^"]*"[^>]*>(.*?)</div>',
            r'<div[^>]*id="[^"]*(?:article[_-]?(?:body|content)|news[_-]?(?:body|content)|content)[^"]*"[^>]*>(.*?)</div>',
            r'<div[^>]*class="[^"]*(?:entry-content|article__body|newsct_article|artice_body)[^"]*"[^>]*>(.*?)</div>',
        ]:
            match = re.search(pattern, cleaned, re.DOTALL | re.IGNORECASE)
            if match and len(_clean_html(match.group(1))) > 100:
                content = match.group(1)
                break

    # Pattern 3: Find the largest cluster of <p> tags
    if not content or len(_clean_html(content)) < 100:
        paragraphs = re.findall(r"<p[^>]*>(.*?)</p>", cleaned, re.DOTALL | re.IGNORECASE)
        meaningful = [p for p in paragraphs if len(_clean_html(p)) > 30]
        if meaningful:
            content = "\n".join(meaningful)

    # Clean HTML tags and normalize whitespace
    text = _clean_html(content)
    # Remove excessive whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)

    return text.strip()


def _extract_meta(html: str, name: str) -> str:
    """Extract meta tag content."""
    for attr in ["name", "property"]:
        pattern = rf'<meta\s+{attr}=["\'](?:og:)?{name}["\']\s+content=["\'](.*?)["\']'
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            return _clean_html(match.group(1))
        # Reversed attribute order
        pattern2 = rf'<meta\s+content=["\'](.*?)["\']\s+{attr}=["\'](?:og:)?{name}["\']'
        match2 = re.search(pattern2, html, re.IGNORECASE)
        if match2:
            return _clean_html(match2.group(1))
    return ""


def _extract_og(html: str, prop: str) -> str:
    """Extract Open Graph property."""
    for pattern in [
        rf'<meta\s+property=["\']og:{prop}["\']\s+content=["\'](.*?)["\']',
        rf'<meta\s+content=["\'](.*?)["\']\s+property=["\']og:{prop}["\']',
    ]:
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return ""


def _clean_html(text: str) -> str:
    """Remove HTML tags and decode entities."""
    text = re.sub(r"<[^>]+>", " ", text)
    # Decode common HTML entities
    entities = {
        "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"',
        "&#39;": "'", "&nbsp;": " ", "&middot;": "·",
    }
    for entity, char in entities.items():
        text = text.replace(entity, char)
    # Remove remaining numeric entities
    text = re.sub(r"&#?\w+;", " ", text)
    return text.strip()


def summarize_for_shorts(title: str, content: str, max_chars: int = 500) -> str:
    """Create a condensed summary suitable for Shorts script generation."""
    # Take first N characters of content as context
    truncated = content[:2000] if len(content) > 2000 else content

    # Split into sentences
    sentences = re.split(r"[.!?。]\s*", truncated)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    # Build summary within max_chars
    summary_parts = []
    current_len = 0
    for sentence in sentences[:10]:
        if current_len + len(sentence) > max_chars:
            break
        summary_parts.append(sentence)
        current_len += len(sentence)

    return f"제목: {title}\n\n내용: " + ". ".join(summary_parts) if summary_parts else title
