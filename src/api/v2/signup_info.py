import aiohttp
import json
from .request_response.signup_info import SignupInfoRequest
import os

async def get_user_by_email(email:SignupInfoRequest):
    url = "https://example.invalid"
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": os.environ.get("APOLLO_API_KEY")
    }

    data = {
        "email":email.email
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url,headers=headers,data=json.dumps(data)) as response:
            person = await response.json()
    
    person_info = {
    "first_name":person.get("person", {}).get("name",None),
    "linkedin_url":person.get("person", {}).get("linkedin_url",None),
    "designation":person.get("person", {}).get("title",None),
    "phone":person.get("person", {}).get("phone_numbers",[{}])[0].get("sanitized_number",None),
    "photo_url":person.get("person", {}).get("photo_url",None)
    }

    organization_info = {
        "name": person.get("person", {}).get("organization", {}).get("name",None),
        "domain": person.get("person", {}).get("organization", {}).get("primary_domain",None),
        "country": person.get("person", {}).get("organization", {}).get("country",None),
        "zip_code": person.get("person", {}).get("organization", {}).get("postal_code",None),
        "description": person.get("person", {}).get("organization", {}).get("short_description",None),
        "linkedin": person.get("person", {}).get("organization", {}).get("linkedin_url",None),
        "company_size": person.get("person", {}).get("organization", {}).get("estimated_num_employees",None),
        "revenue": person.get("person", {}).get("organization", {}).get("annual_revenue",None),
        "logo_url": person.get("person", {}).get("organization", {}).get("logo_url",None)
    }

    return {"person_info":person_info, "organization_info":organization_info}