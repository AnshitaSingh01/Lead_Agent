import asyncio

from src.cleaner import build_context, extract_emails, extract_linkedin
from src.crawler import crawl_domain

for domain in ["postman.com", "supabase.com", "vapi.ai"]:
    result = asyncio.run(crawl_domain(domain))
    html = " ".join(result.pages.values())
    print(f"\n{domain}: raw {len(html):,} -> clean {len(build_context(result.pages)):,} chars")
    print("Emails:", extract_emails(html))
    print("LinkedIn:", extract_linkedin(html))
    print("Errors:", result.errors)