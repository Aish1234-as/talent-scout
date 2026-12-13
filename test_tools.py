from tools import search_jobs

jobs = search_jobs.invoke({"title": "data analyst", "location": "Bangalore", "results": 5})
print(f"Got {len(jobs)} jobs")
for j in jobs:
    print(j["title"], "|", j["company"], "|", j["salary_min"], "-", j["salary_max"])