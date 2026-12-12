"""Research tools: Tavily web search and the arXiv API. Each returns a list of {title, url, snippet}."""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET

import httpx


def web_search(query: str, max_results: int = 5) -> list[dict]:
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return []
    r = httpx.post("https://api.tavily.com/search", timeout=30,
                   json={"api_key": key, "query": query, "max_results": max_results})
    r.raise_for_status()
    return [{"title": x["title"], "url": x["url"], "snippet": x.get("content", "")[:800]}
            for x in r.json().get("results", [])]


def arxiv_search(query: str, max_results: int = 3) -> list[dict]:
    r = httpx.get("http://export.arxiv.org/api/query", timeout=30,
                  params={"search_query": f"all:{query}", "max_results": max_results})
    r.raise_for_status()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(r.text).findall("a:entry", ns):
        out.append({"title": e.findtext("a:title", "", ns).strip(),
                    "url": e.findtext("a:id", "", ns).strip(),
                    "snippet": e.findtext("a:summary", "", ns).strip()[:800]})
    return out


TOOLS = {"web": web_search, "arxiv": arxiv_search}
