import pandas as pd
import tldextract
from collections import defaultdict
from bs4 import BeautifulSoup
import requests
import json
import re
from urllib.parse import urlparse, urljoin

data = pd.read_csv("data.csv", index_col=0)
print(data.head())
s = defaultdict(int)
data.fillna({"Job listings page URL": "//"}, inplace=True)
urls = data.iloc[:, 5]
for url in urls:
    s[tldextract.extract(url).domain] += 1

for x in s:
    print(x, s[x])


class Scraper:
    def scrape(self, url):
        domain = tldextract.extract(url).domain
        if domain == "workable":
            return self._scrape_workable(url)
        elif domain == "lever":
            return self._scrape_lever(url)
        elif domain == "greenhouse":
            return self._scrape_greenhouse(url)
        elif domain == "myworkdayjobs":
            return self._scrape_workday(url)
        elif domain == "ashbyhq":
            return self._scrape_ashbyhq(url)
        elif domain == "breezy":
            return self._scrape_breezy(url)
        elif domain == "teamtailor":
            return self._scrape_teamtailor(url)
        elif domain == "smartrecruiters":
            return self._scrape_smartrecruiters(url)
        elif domain == "applytojob":
            return self._scrape_applytojob(url)
        return []

    def _scrape_workable(self, workable_url):
        company = urlparse(workable_url).path.strip("/").split("/")[0]
        url = f"https://apply.workable.com/api/v3/accounts/{company}/jobs"
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:145.0) Gecko/20100101 Firefox/145.0",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en",
            "Content-Type": "application/json",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "Referer": workable_url,
            "Origin": "https://apply.workable.com",
        }

        payload = {
            "query": "",
            "department": [],
            "workplace": [],
            "worktype": [],
        }

        response = requests.post(url, headers=headers, json=payload, timeout=15)

        response.raise_for_status()
        jobs = response.json()
        results = []
        if jobs["total"] > 0:
            for job in jobs["results"]:
                results.append(
                    (workable_url + f"j/{job['shortcode']}" + "/", job["title"])
                )
        return results

    def _scrape_lever(self, url):
        resp = requests.get(url)
        soup = BeautifulSoup(resp.content, "html.parser")
        a = soup.find_all("a", class_="posting-title")
        results = []
        for x in a:
            results.append((x["href"], x.contents[0].text))
        return results

    def _scrape_greenhouse(self, url):
        results = []
        x = requests.get(url)
        y = BeautifulSoup(x.content, "html.parser")
        for a in y.find_all("td"):
            results.append((a.contents[0]["href"], a.text))  # type: ignore
        return results

    def _scrape_workday(self, url, max_jobs=3):
        session = requests.Session()
        session.headers.update(
            {"User-Agent": "Mozilla/5.0", "Accept": "text/html,application/xhtml+xml"}
        )
        r = session.get(url, timeout=20)
        r.raise_for_status()

        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        tenant = parsed.netloc.split(".")[0]
        site_id = parsed.path.strip("/").split("/")[0]

        api_url = f"{base}/wday/cxs/{tenant}/{site_id}/jobs"

        headers = {
            "Accept": "application/json",
            "Accept-Language": "en-US",
            "Content-Type": "application/json",
            "Referer": url,
            "Origin": base,
        }

        payload = {
            "appliedFacets": {},
            "limit": max_jobs,
            "offset": 0,
            "searchText": "",
        }

        r = session.post(api_url, headers=headers, json=payload, timeout=20)
        r.raise_for_status()

        data = r.json()

        results = []
        for job in data.get("jobPostings", [])[:max_jobs]:
            results.append((job.get("title", ""), base + job.get("externalPath", "")))

        return results

    def _scrape_ashbyhq(self, url, max_jobs=3):
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        r.raise_for_status()

        html = r.text
        match = re.search(r"window\.__appData\s*=\s*({.*?})\s*;\s*\n", html, re.DOTALL)

        if not match:
            raise RuntimeError("Could not find Ashby __appData")

        app_data = json.loads(match.group(1))

        job_postings = app_data.get("jobBoard", {}).get("jobPostings", [])

        results = []
        for job in job_postings[:max_jobs]:
            results.append((job.get("title", ""), f"{url.rstrip('/')}/{job.get('id')}"))
        return results

    def _scrape_breezy(self, url):
        q = requests.get(url)
        p = BeautifulSoup(q.content, "html.parser")
        h = p.find_all("li", class_="position-details")
        results = []
        for l in h:
            results.append((url + l.a["href"], l.h2.text))  # type: ignore
        return results

    def _scrape_teamtailor(self, url):
        q = requests.get(url)
        p = BeautifulSoup(q.content, "html.parser")
        ul = p.find_all("ul")
        ul = ul[1]
        h = ul.find_all("li")
        results = []
        for l in h:
            results.append((l.a["href"], l.text.strip().split("\n")[0]))  # type: ignore
        return results

    def _scrape_smartrecruiters(self, url):
        q = requests.get(url)
        p = BeautifulSoup(q.content, "html.parser")
        ul = p.find("ul", class_="opening-jobs")
        h = ul.find_all("li")  # type: ignore
        results = []
        for l in h:
            results.append((l.a["href"], l.text))  # type: ignore
        return results

    def _scrape_applytojob(self, url):
        q = requests.get(url)
        soup = BeautifulSoup(q.content, "html.parser")
        results = []
        for a in soup.select("h4.list-group-item-heading a"):
            title = a.get_text(strip=True)
            job_url = urljoin(url, a["href"])  # type:ignore
            results.append((job_url, title))
        return results


scraper = Scraper()

JOB_COLUMNS = [
    ("job post1 URL", "job post1 title"),
    ("job post2 URL", "job post2 title"),
    ("job post3 URL", "job post3 title"),
]

for idx, row in data.iterrows():
    careers_url = row["Job listings page URL"]

    if pd.isna(careers_url) or not careers_url or careers_url == "//":
        continue

    try:
        jobs = scraper.scrape(careers_url)
    except Exception as e:
        print(f"[WARN] Failed scraping row {idx}: {e}")
        continue

    for i, (url_col, title_col) in enumerate(JOB_COLUMNS):
        if i < len(jobs):
            data.at[idx, url_col] = jobs[i][0]  # type: ignore
            data.at[idx, title_col] = jobs[i][1]  # type: ignore
        else:
            data.at[idx, url_col] = ""  # type: ignore
            data.at[idx, title_col] = ""  # type: ignore

data["Job listings page URL"] = data["Job listings page URL"].replace("//", "")

job_url_cols = ["job post1 URL", "job post2 URL", "job post3 URL"]

job_title_cols = ["job post1 title", "job post2 title", "job post3 title"]

num_job_urls = data[job_url_cols].apply(lambda c: c.notna() & (c != "")).sum().sum()
num_job_titles = data[job_title_cols].apply(lambda c: c.notna() & (c != "")).sum().sum()

print(f"Job URLs added: {num_job_urls}")
print(f"Job titles added: {num_job_titles}")

data.to_csv("final.csv", index=False)
