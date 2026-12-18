# Autonomous Lead Enrichment Agent

Takes company domains and returns structured company intelligence as JSON.

## Setup (Python 3.10+)
```bash
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```
Copy `.env.example` to `.env` and add your keys. The Tavily key is optional.

## Run
```bash
python main.py                          # 3 default domains
python main.py example.com another.com  # custom domains
```
Results are saved to `output.json`.

## Pipeline

 

1. **Crawl:** Playwright loads the homepage and up to 5 subpages.
2. **Clean:** scripts, SVGs, nav and footer are removed, then converted to markdown (max 16k chars).
3. **Extract:** emails and LinkedIn URLs via regex; overview, ICP and leadership via Groq (`openai/gpt-oss-120b`) with strict JSON Schema. Website-derived leaders are kept only if named on an about/team/company page.
4. **Enrich:** web search fills in missing founders and LinkedIn URLs.
5. **Score:** confidence is computed in code from which fields were found.

## Resilience
Per-page timeouts and one retry, 404 and bot-page handling, rate-limit retries, and per-domain error isolation.

## Limitations
- Websites can serve different content between runs, so results may vary.
- Guessed subpaths can return 404; these are logged in `errors`.
- Leadership filtering depends on the employer reported by the LLM, so verify before outreach.
- LinkedIn matching is name-based and can match the wrong person.
- Token cost excludes search API usage.


