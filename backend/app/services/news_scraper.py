"""News article scraping and content extraction service.

Supports multiple strategies:
1. Direct HTTP fetch (httpx)
2. Naver News-specific API/mobile parsing
3. Proxy-aware fetching with environment variable support
"""

import os
import re
import httpx
from typing import Optional


async def scrape_news_article(url: str) -> dict:
    """Scrape a news article and extract title, content, and metadata.

    Tries multiple strategies to handle different environments.
    """
    # Detect Naver News and use specialized parser
    if "naver.com" in url:
        return await _scrape_naver_news(url)

    return await _scrape_generic(url)


async def _scrape_naver_news(url: str) -> dict:
    """Specialized scraper for Naver News articles."""
    # Extract article/office IDs from URL
    # Patterns: /article/374/0000500315 or ?oid=374&aid=0000500315
    match = re.search(r"/article/(\d+)/(\d+)", url)
    if not match:
        match = re.search(r"oid=(\d+).*?aid=(\d+)", url)
    if not match:
        return await _scrape_generic(url)

    office_id = match.group(1)
    article_id = match.group(2)

    # Strategy 1: Try Naver's mobile page (lighter, easier to parse)
    mobile_url = f"https://n.news.naver.com/mnews/article/{office_id}/{article_id}"

    headers = {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9",
        "Referer": "https://news.naver.com/",
    }

    html = await _fetch_html(mobile_url, headers)
    if not html:
        html = await _fetch_html(url, headers)
    if not html:
        return _empty_result(url)

    # Naver-specific extraction
    title = _extract_naver_title(html)
    content = _extract_naver_content(html)
    description = _extract_meta(html, "description")
    keywords = _extract_meta(html, "keywords")
    og_image = _extract_og(html, "image")

    # Fallback to generic extraction if Naver-specific failed
    if not content or len(content) < 50:
        content = _extract_content(html)
    if not title:
        title = _extract_title(html)

    return {
        "url": url,
        "title": title,
        "content": content,
        "description": description,
        "keywords": keywords,
        "og_image": og_image,
    }


async def _scrape_generic(url: str) -> dict:
    """Generic scraper for any news site."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    html = await _fetch_html(url, headers)
    if not html:
        return _empty_result(url)

    return {
        "url": url,
        "title": _extract_title(html),
        "content": _extract_content(html),
        "description": _extract_meta(html, "description"),
        "keywords": _extract_meta(html, "keywords"),
        "og_image": _extract_og(html, "image"),
    }


async def _fetch_html(url: str, headers: dict) -> Optional[str]:
    """Fetch HTML with proxy support and error handling."""
    # Check for proxy environment variables
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or os.environ.get("https_proxy") or os.environ.get("http_proxy")

    try:
        transport_kwargs = {}
        if proxy:
            transport_kwargs["proxy"] = proxy

        async with httpx.AsyncClient(
            timeout=15.0,
            follow_redirects=True,
            **transport_kwargs,
        ) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text
    except Exception:
        pass

    # Retry without proxy
    if proxy:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.text
        except Exception:
            pass

    return None


def _empty_result(url: str) -> dict:
    return {
        "url": url,
        "title": "",
        "content": "",
        "description": "",
        "keywords": "",
        "og_image": "",
    }


# ========== Naver-specific extractors ==========

def _extract_naver_title(html: str) -> str:
    """Extract title from Naver News HTML."""
    # Naver mobile: <h2 class="media_end_head_headline">
    for pattern in [
        r'<h2[^>]*class="[^"]*media_end_head_headline[^"]*"[^>]*>(.*?)</h2>',
        r'<h2[^>]*id="[^"]*title[^"]*"[^>]*>(.*?)</h2>',
        r'<h3[^>]*id="articleTitle[^"]*"[^>]*>(.*?)</h3>',
    ]:
        match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
        if match:
            return _clean_html(match.group(1)).strip()

    return _extract_og(html, "title") or _extract_title(html)


def _extract_naver_content(html: str) -> str:
    """Extract article body from Naver News HTML."""
    # Naver uses: <article id="dic_area" class="go_trans _article_content">
    # or <div id="articleBodyContents"> or <div class="newsct_article">
    for pattern in [
        r'<article[^>]*id="dic_area"[^>]*>(.*?)</article>',
        r'<div[^>]*id="dic_area"[^>]*>(.*?)</div>',
        r'<div[^>]*class="[^"]*newsct_article[^"]*"[^>]*>(.*?)</div>',
        r'<div[^>]*id="articleBodyContents[^"]*"[^>]*>(.*?)</div>',
        r'<div[^>]*class="[^"]*article_body_contents[^"]*"[^>]*>(.*?)</div>',
    ]:
        match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
        if match:
            raw = match.group(1)
            # Remove Naver-specific elements
            raw = re.sub(r"<span[^>]*class=\"[^\"]*end_photo[^\"]*\"[^>]*>.*?</span>", "", raw, flags=re.DOTALL)
            raw = re.sub(r"<em[^>]*class=\"[^\"]*img_desc[^\"]*\"[^>]*>.*?</em>", "", raw, flags=re.DOTALL)
            text = _clean_html(raw)
            text = re.sub(r"\n{3,}", "\n\n", text)
            text = re.sub(r" {2,}", " ", text)
            if len(text.strip()) > 50:
                return text.strip()

    return ""


# ========== Generic extractors ==========

def _extract_title(html: str) -> str:
    """Extract article title from HTML."""
    og = _extract_og(html, "title")
    if og:
        return og

    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
    if match:
        title = match.group(1).strip()
        title = re.split(r"\s*[-|]\s*", title)[0].strip()
        return _clean_html(title)

    return ""


def _extract_content(html: str) -> str:
    """Extract main article content from HTML."""
    cleaned = re.sub(
        r"<(script|style|nav|header|footer|aside|iframe|form|button|input|select|svg|path|noscript)[^>]*>.*?</\1>",
        " ",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )

    content = ""

    article_match = re.search(r"<article[^>]*>(.*?)</article>", cleaned, re.DOTALL | re.IGNORECASE)
    if article_match:
        content = article_match.group(1)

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

    if not content or len(_clean_html(content)) < 100:
        paragraphs = re.findall(r"<p[^>]*>(.*?)</p>", cleaned, re.DOTALL | re.IGNORECASE)
        meaningful = [p for p in paragraphs if len(_clean_html(p)) > 30]
        if meaningful:
            content = "\n".join(meaningful)

    text = _clean_html(content)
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
    entities = {
        "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"',
        "&#39;": "'", "&nbsp;": " ", "&middot;": "·",
    }
    for entity, char in entities.items():
        text = text.replace(entity, char)
    text = re.sub(r"&#?\w+;", " ", text)
    return text.strip()
