import httpx
import time, re, psycopg, sys
from typing import List, Iterator, Dict, Any
from trialmatchagent.config import DATABASE_URL

API = "https://clinicaltrials.gov/api/v2/studies"
UNIT = {"year": 1, "month": 1/12, "week": 1/52, "day": 1/365, "hour": 1/8760, "minute": 1/525600}

def parse_age(s):
    """'18 Years' -> 18.0, '6 Months' -> 0.5, NA -> None"""
    if not s:
        return None
    m = re.match(r"(\d+(?:\.\d+)?)\s*([A-Za-z]+)", s)
    if not m:
        return None
    unit = m[2].lower().rstrip("s")
    return round(float(m[1]) * UNIT.get(unit, 1), 2)

def fetch_pages(condition:str, status="RECRUITING", page_size=200) -> Iterator[List[Dict[str, Any]]]:
    """Fetch pages of results and automate the retrieval next page"""
    params = {"query.cond": condition, "filter.overallStatus": status, "pageSize": page_size}
    with httpx.Client(timeout=60) as client:
        while True:
            response = client.get(API, params=params)
            response.raise_for_status() # Raise HTTPStatus error if occurred
            data = response.json()

            yield data.get('studies', []) # Return a generator
            nextPageToken = data.get('nextPageToken')

            if not nextPageToken:
                break
            params['pageToken'] = nextPageToken
            time.sleep(0.5) # Limit the frequency to call public api


def to_row(study:Dict[str, Any]) -> tuple:
    p = study["protocolSection"]
    ident = p.get("identificationModule", {})
    elig = p.get("eligibilityModule", {})
    return (
        ident["nctId"],
        ident.get("briefTitle", ""),
        "; ".join(p.get("conditionsModule", {}).get("conditions", [])),
        p.get("descriptionModule", {}).get("briefSummary"),
        elig.get("eligibilityCriteria"),
        parse_age(elig.get("minimumAge")),
        parse_age(elig.get("maximumAge")),
        elig.get("sex"),
        p.get("statusModule", {}).get("overallStatus"),
    )

UPSERT = """
INSERT INTO trials (nct_id, title, conditions, summary, criteria, min_age_years, max_age_years, sex, status)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (nct_id) DO UPDATE SET
    title = EXCLUDED.title,
    conditions = EXCLUDED.conditions,
    criteria = EXCLUDED.criteria,
    min_age_years = EXCLUDED.min_age_years, 
    max_age_years = EXCLUDED.max_age_years,
    sex = EXCLUDED.sex, 
    status = EXCLUDED.status, 
    updated_at = now()
"""

def main(conditions:List[str]):
    with psycopg.connect(DATABASE_URL) as conn:
        for condition in conditions:
            total = 0
            for studies in fetch_pages(condition): 
                # One page studies
                rows = [to_row(s) for s in studies]
                with conn.cursor() as cur:
                    cur.executemany(UPSERT, rows)
                conn.commit() # Commit only one page studies once to DB
                total += len(rows)
                print(f"{condition}: {total}")
            print(f"{condition} ingestion done! {total} records in total")

def main_cli():
    main(sys.argv[1:] or ["lung cancer"])

if __name__ == "__main__":
    main_cli()