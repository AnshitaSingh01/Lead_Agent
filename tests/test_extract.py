import asyncio

from dotenv import load_dotenv

from src.cleaner import build_context, extract_linkedin
from src.crawler import crawl_domain
from src.extractor import extract


async def main() -> None:
    load_dotenv()
    pages = (await crawl_domain("postman.com")).pages
    html = " ".join(pages.values())
    data, usage = await extract(build_context(pages), extract_linkedin(html))
    print(data.model_dump_json(indent=2))
    print(usage)


asyncio.run(main())