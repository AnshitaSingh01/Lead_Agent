import asyncio
import re

from src.cleaner import extract_emails
from src.crawler import crawl_domain


async def main() -> None:
    pages = (await crawl_domain("postman.com")).pages
    for url, html in pages.items():
        print(url)
        print("  extracted:", extract_emails(html))
        print("  '@postman' count:", html.count("@postman"), "| cfemail:", "cfemail" in html)
        for m in list(re.finditer("@postman", html))[:2]:
            print("  ->", repr(html[max(0, m.start() - 40): m.end() + 10]))


asyncio.run(main())