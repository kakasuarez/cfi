import pandas as pd
from perplexity import Perplexity
from dotenv import load_dotenv
import json

file = "Growth For Impact Data Assignment.xlsx"
data = pd.read_excel(file, sheet_name="Data")
# print(data.columns)
names = data.iloc[1:, 0]
# print(names)
# names.to_csv("names.csv", header=False)

# print(names)
load_dotenv()
# Initialize the client (uses PERPLEXITY_API_KEY environment variable)
client = Perplexity()
# final = []
i = 3
for company_name in names.iloc[2:]:
    # print(company_name)
    prompt = f"""
    You are an automated research agent.
    Your task is to identify whether the company below has job listings hosted on any external Applicant Tracking System (ATS).

    Company: {company_name}

    Search specifically across the following domains:
    - jobs.lever.co
    - boards.greenhouse.io
    - workable.com
    - teamtailor.com
    - smartrecruiters.com
    - myworkdayjobs.com
    - bamboohr.com
    - zohorecruit.com
    - recruitee.com
    - careerplug.com
    - workable.com
    - jazzhr.com
    - taleo.net

    For each domain:
    1. Determine if this company has a jobs or careers page hosted there.
    2. Return the exact, real URL only if it exists and is accessible publicly.
    3. Do not guess or fabricate URLs.
    4. If unclear, return an empty string.

    Return results in this JSON format only, without any backticks for code snippets:

    {{
    "Website URL": "",
    "Linkedin URL": "",
    "Careers Page URL": "",
    "Job listings page URL": ""
	}}
    Rules:
    - Only include URLs that you can verify exist.
    - If nothing is found for a domain, use an empty string.
    - If multiple ATS URLs exist, pick the most active or the main listing page.
    - Output only the JSON. No explanation text.
    """

    completion = client.chat.completions.create(
        model="sonar-pro", messages=[{"role": "user", "content": prompt}]
    )

    # Print the AI's response
    reply = completion.choices[0].message.content
    print(reply)
    try:
        reply_json = json.loads(reply)  # type:ignore
        data.loc[
            i,
            [
                "Website URL",
                "Linkedin URL",
                "Careers Page URL",
                "Job listings page URL",
            ],
        ] = [
            reply_json["Website URL"],
            reply_json["Linkedin URL"],
            reply_json["Careers Page URL"],
            reply_json["Job listings page URL"],
        ]
    except Exception as e:
        print("Some error occurred while converting to JSON:", e)
    finally:
        i += 1
# with open("data.json", "w") as f:
#     json.dump(final, f)
data.to_csv("data.csv")
