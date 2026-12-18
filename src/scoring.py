from src.models import CompanyResult


def confidence(r: CompanyResult) -> float:
    checks = [
        (r.company_overview, 0.2),
        (r.target_audience, 0.2),
        (r.contact_emails, 0.2),
        (r.leadership, 0.2),
        (any(p.linkedin_url for p in r.leadership), 0.1),
        (len(r.pages_crawled) >= 3, 0.1),
    ]
    return round(sum(weight for found, weight in checks if found), 2)