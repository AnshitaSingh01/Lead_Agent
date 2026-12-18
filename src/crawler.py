import asyncio
from dataclasses import dataclass, field
from urllib.parse import urlparse

from playwright.async_api import Browser, async_playwright

KEYWORDS = ["about", "team", "company", "contact", "pricing"]
MAX_PAGES = 6
TIMEOUT_MS = 30_000


@dataclass
class CrawlResult:
    pages: dict[str, str] = field(default_factory=dict)  # url -> html
    errors: list[str] = field(default_factory=list)


async def fetch_page(browser: Browser, url: str, result: CrawlResult, retries: int = 1) -> list[str]:
    """Page ka HTML save karta hai aur uske links return karta hai."""
    for attempt in range(retries + 1):
        page = None
        try:
            page = await browser.new_page()
            response = await page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            try:
                await page.wait_for_load_state("networkidle", timeout=5_000)
            except Exception:
                pass  # kuch sites kabhi idle nahi hoti

            status = response.status if response else 0
            if status == 404:
                result.errors.append(f"{url}: 404 not found")
                return []
            if status >= 400:
                raise RuntimeError(f"HTTP {status}")
            if "just a moment" in (await page.title()).lower():
                raise RuntimeError("bot protection page")

            links = await page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
            result.pages[page.url] = await page.content()
            return links
        except Exception as e:
            if attempt == retries:
                result.errors.append(f"{url}: {str(e).splitlines()[0] if str(e) else type(e).__name__}")
            else:
                await asyncio.sleep(2)
        finally:
            if page:
                await page.close()
    return []


def pick_links(links: list[str], domain: str) -> list[str]:
    """Same domain ke relevant subpages, har keyword ka ek."""
    chosen: dict[str, str] = {}
    for link in links:
        parsed = urlparse(link)
        host = parsed.netloc.removeprefix("www.")
        path = parsed.path.rstrip("/").lower()
        if host != domain or path.count("/") > 2:
            continue
        for keyword in KEYWORDS:
            if keyword in path and keyword not in chosen:
                chosen[keyword] = f"{parsed.scheme}://{parsed.netloc}{path}"
    # jo keyword nahi mila uske liye common path try karo
    for keyword in KEYWORDS:
        chosen.setdefault(keyword, f"https://{domain}/{keyword}")
    return list(dict.fromkeys(chosen.values()))[: MAX_PAGES - 1]


async def crawl_domain(domain: str) -> CrawlResult:
    result = CrawlResult()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            links = await fetch_page(browser, f"https://{domain}", result)
            if result.pages:
                for url in pick_links(links, domain):
                    await fetch_page(browser, url, result)
            await browser.close()
    except Exception as e:
        result.errors.append(f"{domain}: {e}")
    return result


if __name__ == "__main__":
    for d in ["postman.com", "supabase.com", "vapi.ai"]:
        r = asyncio.run(crawl_domain(d))
        print(f"\n{d}: {len(r.pages)} pages")
        for u, html in r.pages.items():
            print(f"  OK  {u} ({len(html):,} chars)")
        for err in r.errors:
            print(f"  ERR {err}")