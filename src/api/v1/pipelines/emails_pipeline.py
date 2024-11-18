import json
import requests
from db_models.campaign_document import CampaignDocument, ProblemMapping
from db_models.email_document import EmailDocument
from db_models.whitelist_document import WhitelistDocument
from pydantic_models.request_respose_models import Email, EmailRequest, EmailResponse, Research
from api.v1.pipelines.helpers import bounce_ban_verification, check_and_mark_is_used_whitelist, create_apollo, extract_enriched_people_information, primary_domain_exlude_check, prospeo_finder
from api.v1.prompts.department_map import DepartmentMap
from api.v1.prompts.select_recipient2 import SelectRecipient2
from api.v1.prompts.target_company_about import TargetCompanyAbout
from api.v1.websearch import gather_online_sources_wrapper1
from src.logging import get_logger
from variables import NEST_API_BASE
from api.v1.apollo import ApolloAPI

logger = get_logger()

async def write_email_pipeline(email_request:EmailRequest):
    # Main function to orchestrate the email writing pipeline
    # 1. Fetch campaign details
    # 2. Create problem mappings if not exist
    # 3. Get organization domains (from whitelist and Apollo)
    # 4. Process organizations and generate emails
    print("==========start processssss==========")
    campaign1 = await CampaignDocument.find_one(CampaignDocument.campaign_id.__eq__(email_request.campaign_id))
    logger.info(campaign1)

    apollo = create_apollo()
    organization_domains = []
    num_organizations = email_request.num_emails

    whitelist_domains = await get_whitelist_domains(campaign1.campaign_id, num_organizations)
    organization_domains.extend([i.primary_domain for i in whitelist_domains])
    
    if len(organization_domains) < num_organizations:
        organization_domains, new_apollo_curr_page = await get_organization_domains_apollo(
            apollo, 
            campaign1, 
            num_organizations, 
            organization_domains
        )
        campaign1.apollo_curr_page = new_apollo_curr_page

    logger.info(len(organization_domains))
    logger.info(organization_domains)
    organization_domain_chunks = [organization_domains[x:x+10] for x in range(0, len(organization_domains), 10)]
    
    roles = [job_title for persona in campaign1.personas for job_title in persona.job_titles]
    seniority = [level for persona in campaign1.personas for level in persona.seniority]

    for i in organization_domain_chunks:
        bulk_organization_enrichment_results = await apollo.bulk_organization_enrichment(i)
        for j in bulk_organization_enrichment_results["organizations"]:
            try:
                estimated_num_employees = int(j["estimated_num_employees"])
                employees_data = await get_employees_from_apollo(apollo, j["id"], estimated_num_employees, roles, seniority)
                if employees_data is None:
                    continue
                
                await process_organization_apollo(campaign1, apollo, j, employees_data, email_request, whitelist_domains)
            except Exception as e:
                logger.info(f"Exception occurred: {e}")
    await campaign1.save()
    campaign_id = campaign1.campaign_id
    organization_id = campaign1.org_id
    save_email_data_url = f"{NEST_API_BASE}/campaigns.ai/finishedProcessing?campaignId={campaign_id}"
    response = requests.get(save_email_data_url)
    logger.info(f"Backend prompted for next campaign: {response.status_code}")
    logger.info(f"Response content: {response.content}")

# async def create_problem_mappings(campaign:CampaignDocument):
#     # Create mappings between pain points, solutions, and proof points
#     # This helps in generating more relevant email content

#     if campaign.problem_mappings is None:
#         solution_map = []
#         proof_point_map = []
        
#         for pp in campaign.pain_points:
#             new_solution_map = SolutionMapping(pain_point=pp, l=campaign.key_features).extract()
#             solution_map.append(new_solution_map.index)
#             logger.info(f"new_solution_map is {new_solution_map}")
#             new_proof_point_map = ProofPointMapping(pain_point=pp, l=campaign.proof_points).extract()
#             proof_point_map.append(new_proof_point_map.index)
#             logger.info(f"new_proof_point_map is {new_proof_point_map}")
#         general_proof_point = GeneralProofPointMapping(l=campaign.proof_points).extract()
#         logger.info(f"general_proof_point is {general_proof_point}")
#         campaign.problem_mappings = ProblemMapping(
#             solution_map=solution_map,
#             proof_point_map=proof_point_map,
#             general_proof_point=general_proof_point.index
#         )
#         await campaign.save()
#     return campaign

async def get_whitelist_domains(campaign_id, num_organizations):
    # Fetch whitelisted domains for the campaign

    wl = await WhitelistDocument.find(
        WhitelistDocument.campaign_id == campaign_id,
        WhitelistDocument.isUsed == False
    ).limit(num_organizations).to_list()
    
    return wl

async def get_organization_domains_apollo(apollo:ApolloAPI, campaign:CampaignDocument, num_organizations, existing_domains):
    # Fetch additional organization domains from Apollo if needed

    organization_domains = existing_domains.copy()
    increment_page = 0

    while len(organization_domains) < num_organizations:
        search_results = await apollo.organization_search(
            campaign.num_employees_range,
            campaign.keywords,
            campaign.locations,
            campaign.apollo_curr_page + increment_page
        )

        for org in search_results["organizations"]:
            if org["primary_domain"] and await primary_domain_exlude_check(org["primary_domain"], campaign.org_id):
                organization_domains.append(org["primary_domain"])
                if len(organization_domains) == num_organizations:
                    break

        if len(organization_domains) == num_organizations:
            break

        increment_page += 1
        if search_results["pagination"]["page"] >= search_results["pagination"]["total_pages"]:
            break

    return organization_domains, campaign.apollo_curr_page + increment_page

async def get_employees_from_apollo(apollo:ApolloAPI, org_id, estimated_num_employees, roles, seniority):
    # Fetch employee data from Apollo based on organization size and roles

        try:
            if estimated_num_employees > 100 and estimated_num_employees < 3000:
                return await apollo.get_employees([org_id], roles)
            elif estimated_num_employees > 3000:
                return await apollo.get_employees([org_id], roles, seniority)
            else:
                return await apollo.get_employees([org_id])
        except Exception as e:
            logger.info(f"Error in getting employees data: {e}")
            return None



async def process_organization_apollo(campaign, apollo:ApolloAPI, j, employees_data, email_request, wl):
    try:
        logger.info(f"Starting process_organization_apollo with j: {j['name']}")
        
        my_list = get_employee_list(employees_data)
        if not my_list:
            logger.info("No employees in the list")
            return

        chosen_employees = select_employees(campaign, my_list)
        if not chosen_employees:
            logger.info("No employees chosen")
            return

        employee_ids = get_employee_ids(employees_data, chosen_employees)
        employee_enriched_data:list[dict] = await apollo.bulk_people_enrichment(employee_ids)
        employee_enriched_data = employee_enriched_data["matches"]
        print(f"Employees chosen: {len(employee_enriched_data)}")
        inverted_chosen_employees = {v: k for k, v in chosen_employees.items()}
        
        for x in employee_enriched_data:
            try:
                logger.info(f"Processing employee: {x.get('name', 'Unknown')}")
                persona_id = inverted_chosen_employees[x.get("name")]
                x["persona_id"] = persona_id
                await process_employee(x, j, campaign, chosen_employees, email_request, wl)
            except Exception as e:
                logger.error(f"Exception in processing employee: {e}")
                logger.error(f"Employee data: {x}")
                logger.info(e)
    except Exception as e:
        logger.error(f"Exception in process_organization_apollo: {e}")
        logger.error(f"j: {j}")
        logger.error(f"employees_data: {employees_data}")
        logger.info(e)

def get_employee_list(employees_data):
    return [f"Name: {x['name']} Title: {x['title']}" 
            for x in employees_data["people"] 
            if all(x.get(field) for field in ["name", "title", "email"])]

def select_employees(campaign, employee_list):
    # Select employees based on campaign personas and job titles

    if not employee_list:
        return {}

    chosen_employees = {}
    employees_s = '\n'.join(employee_list)

    for persona in campaign.personas:
        if not employees_s:
            break

        try:
            dm = DepartmentMap(departments=persona.job_titles, employees_s=employees_s).extract()
            remaining_employees = [emp for emp in employee_list if emp.split("Name: ")[1].split(" Title:")[0] not in dm.employee_list]
            employees_s = '\n'.join(remaining_employees)
        except Exception as e:
            logger.info(f"Department map exception occurred: {e}")
            continue

        if remaining_employees:
            re = SelectRecipient2(job_titles=persona.job_titles, seniority=persona.seniority, employees_s=employees_s).extract()
            if re.employee_found:
                chosen_employees[persona.id] = re.employee_name

    return chosen_employees

def get_employee_ids(employees_data, chosen_employees):
    return [x["id"] for x in employees_data["people"] 
            if x.get("name") and x.get("title") and x["name"] in chosen_employees.values()]

async def process_employee(x, j, campaign, chosen_employees, email_request, wl):
    try:
        logger.info(f"Starting process_employee with j: {j['name']}")
        
        info = extract_enriched_people_information(x)
        logger.info(f"info extracted {info}")
        info["online_sources"] = await gather_online_sources_wrapper1(info, max_length=10000, num=3)
        logger.info(f"info after online sources {info['online_sources'][-30:]}")
        
        if not isinstance(j, dict):
            logger.error(f"j is not a dictionary: {type(j)}")
            return
        if "primary_domain" not in j:
            logger.error(f"primary_domain not in j. Keys in j: {j.keys()}")
            return

        logger.info(f"Verifying email for domain: {j['primary_domain']}")
        email = await verify_email(info, j["primary_domain"])
        if not email:
            logger.info("No valid email found")
            return

        x["email"] = email
        email_response = await create_email_response(campaign, email_request, info, j, x)

        logger.info(f"About to save email data. j['primary_domain']: {j['primary_domain']}, type: {type(j['primary_domain'])}")
        logger.info(f"email_response is {email_response.research}")
        await save_email_data(email_response, wl, j["primary_domain"])
    except AttributeError as e:
        logger.error(f"AttributeError in process_employee: {e}")
        logger.error(f"j: {j}")
        logger.error(f"x: {x}")
    except Exception as e:
        logger.error(f"Exception in process_employee: {e}")
        import traceback
        error_location = traceback.extract_tb(e.__traceback__)
        for tb in error_location:
            logger.error(f"Error occurred at {tb.filename}, line {tb.lineno}")
        logger.error(f"j: {j}")
        logger.error(f"x: {x}")
        logger.info(e)

async def verify_email(info, domain):
    # Verify email using Prospeo and additional validation

    prospeo, prospeo_email = await get_prospeo_email(info, domain)

    if prospeo == 'VALID':
        return prospeo_email

    if info["recipient_employee_email"]:
        if await is_valid_email(info["recipient_employee_email"]):
            return info["recipient_employee_email"]
        elif prospeo == 'CATCH_ALL' and info["recipient_employee_email"] != prospeo_email:
            if await is_valid_email(prospeo_email):
                return prospeo_email
    
    return None

async def get_prospeo_email(info, domain):
    if info["recipient_employee_first_name"] and info["recipient_employee_last_name"]:
        prospeo, prospeo_email = await prospeo_finder(
            domain=domain,
            first_name=info["recipient_employee_first_name"],
            last_name=info["recipient_employee_last_name"]
        )
    else:
        prospeo, prospeo_email = await prospeo_finder(
            domain=domain,
            name=info["recipient_employee_name"]
        )
    logger.info(f"prospeo is {prospeo} for {prospeo_email}")
    return prospeo, prospeo_email

async def is_valid_email(email):
    # This function can be expanded to include multiple email verification services

    bounceban_score, bounceban_result = await bounce_ban_verification(email)
    logger.info(f"bounceban is {bounceban_result} with score {bounceban_score} for {email}")
    if bounceban_result == 'deliverable' and bounceban_score >= 97:
        return True
    else:
        return False
    # zerobounce = await zerobounce_validation(email)
    # if zerobounce == 'valid':
    #     logfire.info(f"zerobounce is valid for {email}")
    #     return True
    # elif zerobounce == 'catch_all':
    #     logfire.info(f"zerobounce is catch_all for {email}")
    #     bounceban = await bounce_ban_verification(email)
    #     if bounceban >= 98:
    #         logfire.info(f"bounceban is {bounceban} for {email}")
    #         return True
    #     else:
    #         logfire.info(f"bounceban is {bounceban} for {email}")
    #         return False
    # else:
    #     logfire.info(f"zerobounce is {zerobounce} for {email}")
    #     return False

def get_proof_point_indexes(campaign, pain_point_index):
    proof_point_indexes = [campaign.problem_mappings.proof_point_map[pain_point_index]]
    if campaign.problem_mappings.general_proof_point not in proof_point_indexes:
        proof_point_indexes.append(campaign.problem_mappings.general_proof_point)
    return proof_point_indexes

async def create_email_response(campaign, email_request, info, j,x):
    # Create EmailResponse object with generated email content and metadata
    research = await get_about(info)

    return EmailResponse(
        organization_id=campaign.org_id,
        campaign_id=email_request.campaign_id,
        research=research,
        recipient_employee_apollo=x,
        recipient_organization_apollo=j
    )

async def get_next_email_id():
    email_id = await EmailDocument.find().max(EmailDocument.email_id)
    return email_id + 1 if email_id is not None else 1

async def get_about(info):
    try:
        about = TargetCompanyAbout(
            recipient_employee_name=info["recipient_employee_name"],
            recipient_employee_title=info["recipient_employee_title"],
            recipient_organization=info["recipient_organization"],
            online_sources=info["online_sources"]
        ).extract()
        print(f"<>about is {about.model_dump_json()}")
        r1 = Research(heading="About the company", body=about.about_the_company)
        r2 = Research(heading="About the employee", body=about.about_the_employee)
        print(f"[r1, r2] is {r1} \n {r2}")
        return [r1, r2]
    except Exception as e:
        logger.error(f"Error in get_about: {e}")
        return [Research(heading="About the company", body="No information available")]

async def save_email_data(email_response:EmailResponse, wl, primary_domain):
    try:
        logger.info(f"Starting save_email_data with primary_domain: {primary_domain}")
        
        # Log the types of the arguments
        logger.info(f"Types - email_response: {type(email_response)}, wl: {type(wl)}, primary_domain: {type(primary_domain)}")
        print(f"User with persona {email_response.recipient_employee_apollo.get('persona_id')} sent to backend")
        save_email_data_url = f"{NEST_API_BASE}/campaigns.ai"
        headers = {"Content-Type": "application/json"}
        
        logger.info("About to make POST request")
        response = requests.post(save_email_data_url, data=email_response.model_dump_json(), headers=headers)
        logger.info(f"POST request completed. Response status: {response.status_code}")
        if json.loads(response.content)['message'] == 'Data saved successfully':
            logger.info("About to call check_and_mark_is_used_whitelist")
            await check_and_mark_is_used_whitelist(wl, primary_domain)
            logger.info("check_and_mark_is_used_whitelist completed")
            
            logger.info("About to create EmailDocument")
            email_document = EmailDocument(
                email_id=await get_next_email_id(),
                campaign_id=email_response.campaign_id,
                org_id=email_response.organization_id,
                primary_domain=primary_domain,
                recipient_employee_email=email_response.recipient_employee_apollo["email"]
            )

            logger.info("About to insert EmailDocument")
            await email_document.insert()
            
            logger.info("Email sent and saved")
        else:
            logger.error(f"Failed to save email data. Response: {response.content}")
    except AttributeError as e:
        logger.error(f"AttributeError in save_email_data: {e}")
        logger.error(f"email_response: {email_response}")
        logger.error(f"wl: {wl}")
        logger.error(f"primary_domain: {primary_domain}")
    except Exception as e:
        logger.error(f"Exception in save_email_data: {e}")
        logger.error(f"email_response: {email_response}")
        logger.error(f"wl: {wl}")
        logger.error(f"primary_domain: {primary_domain}")
        logger.info(e)
