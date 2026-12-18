import asyncio
import json
import sys

from dotenv import load_dotenv
from urllib.parse import urlparse

from src.cleaner import build_context,clean_html, extract_emails, extract_linkedin
from src.crawler import crawl_domain
from src.extractor import _match_linkedin, extract
from src.models import CompanyResult , TeamMember
from src.scoring import confidence
from src.search import search

DEFAULT_DOMAINS = ["postman.com", "supabase.com", "vapi.ai"]

def only_employees(people: list[TeamMember], domain: str) -> list[TeamMember]:
    company = domain.split(".")[0]
    return [p for p in people if company in p.employer.lower()]
def on_team_pages(people: list[TeamMember], pages: dict[str, str]) -> list[TeamMember]:
    text = " ".join(
        clean_html(html)
        for url, html in pages.items()
        if urlparse(url).path.strip("/").split("/")[0] in ("about", "team", "company")
    ).lower()
    return [p for p in people if p.name.lower() in text]
async def enrich_with_search(domain: str, result: CompanyResult) -> None:
    """Bonus: missing founders aur LinkedIn URLs search se dhoondho."""
    company = domain.split(".")[0]

    has_founder = any(k in p.role.lower() for p in result.leadership for k in ("founder", "ceo"))
    if not has_founder:
        hits = await search(f"{company} {domain} founders CEO LinkedIn")
        if hits:
            text = "\n".join(f"{h['title']} | {h['url']} | {h['content'][:400]}" for h in hits)
            extra, usage = await extract(
                f"## SEARCH RESULTS about {domain}\n{text}", {h["url"] for h in hits}
            )
            known = {p.name.lower() for p in result.leadership}
            result.leadership += [
                p for p in only_employees(extra.leadership, domain) if p.name.lower() not in known
            ]
            result.token_usage.input_tokens += usage.input_tokens
            result.token_usage.output_tokens += usage.output_tokens
            result.token_usage.estimated_cost_usd += usage.estimated_cost_usd

    for person in [p for p in result.leadership if not p.linkedin_url][:3]:
        hits = await search(f"{person.name} {company} LinkedIn")
        urls = {h["url"] for h in hits if company in f"{h['title']} {h['content']}".lower()}
        person.linkedin_url = _match_linkedin(person.name, urls)


async def process(domain: str) -> CompanyResult:
    result = CompanyResult(domain=domain, status="failed")
    try:
        crawl = await crawl_domain(domain)
        result.errors = crawl.errors
        result.pages_crawled = list(crawl.pages)
        if not crawl.pages:
            return result

        result.status = "partial"
        html = " ".join(crawl.pages.values())
       
        result.contact_emails = sorted(extract_emails(html))

        data, result.token_usage = await extract(build_context(crawl.pages), extract_linkedin(html))
        result.company_overview = data.company_overview
        result.target_audience = data.target_audience
        result.leadership = on_team_pages(only_employees(data.leadership, domain), crawl.pages)
        result.status = "success"

        await enrich_with_search(domain, result)
    except Exception as e:
        result.errors.append(f"{type(e).__name__}: {e}")

    result.data_confidence_score = confidence(result)
    return result


async def main() -> None:
    load_dotenv()
    results = []
    for domain in sys.argv[1:] or DEFAULT_DOMAINS:
        print(f"Processing {domain}...")
        r = await process(domain)
        print(f"  {r.status} | score {r.data_confidence_score} | ${r.token_usage.estimated_cost_usd:.6f}")
        for err in r.errors:
            print(f"    - {err}")
        results.append(r.model_dump())

    with open("output.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("Saved output.json")


if __name__ == "__main__":
    asyncio.run(main())