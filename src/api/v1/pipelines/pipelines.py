from models import ChangeLeadRequest, OrganizationEmailRequest, RewriteEmailRequest
from websearch import gather_online_sources_wrapper
from .helpers import create_db_connection,create_apollo, extract_enriched_people_information, zerobounce_validation
from prompts.select_departments import DepartmentSelect
from prompts.select_roles import RoleSelect
from prompts.select_recipient import SelectRecipient
from prompts.write_subject import WriteSubjectLine
from prompts.write_email import WriteEmailBody





                
async def rewrite_email_pipeline(rewrite_email_request:RewriteEmailRequest):
    db = create_db_connection()
    email = await db["emails"].find_one({"email_id": rewrite_email_request.email_id})
    campaign1 = await db["campaigns"].find_one({"campaign_id": email["campaign_id"]})
    apollo= create_apollo()

    employee_enriched_data = apollo.bulk_people_enrichment(emails=[email["recipient_employee_email"]])

    info = extract_enriched_people_information(employee_enriched_data["matches"][0])

    info["online_sources"] = gather_online_sources_wrapper(info,max_length=10000,num=3)

    subject_line = WriteSubjectLine(**(campaign1|info)).extract()
    print(subject_line)
    
    email = WriteEmailBody(subject_line=subject_line.direct_statement,
                                **(campaign1|info)).extract()
    print(email)


    
async def  lead_change_pipeline(change_lead_request : ChangeLeadRequest):
    db = create_db_connection()
    apollo= create_apollo()
    campaign1 = await db["campaigns"].find_one({"campaign_id": change_lead_request.campaign_id})
    bulk_organization_enrichment_results = apollo.bulk_organization_enrichment([change_lead_request.recipient_organization_primary_domain])
    j = bulk_organization_enrichment_results["organizations"][0]
    levels=["founder","vp","vice president","c-suite","director","manager","head"]
    estimated_num_employees = int(j["estimated_num_employees"])
    if estimated_num_employees >= 100:
        d = DepartmentSelect(**campaign1).extract()
        print(d)
        r = RoleSelect(departments=d.departments,**campaign1).extract()
        print(r)
        r_2 = r.role_search_keywords_list
        r_2.append("chief")
        r_2.append("founder")
        if estimated_num_employees > 3000:
            employees_data = apollo.get_employees([j["id"]],r_2,levels)
        else:
            employees_data = apollo.get_employees([j["id"]],r_2)
    else:
            employees_data = apollo.get_employees([j["id"]])

    exclude_list = change_lead_request.recipient_names     ############################## changed
    print(exclude_list)

    my_list=[]
    print(len(employees_data["people"]))
    for x in employees_data["people"]:
        if ("name" in x) and ("title" in x) and x["name"] and x["title"] and x["name"] not in exclude_list: ################## changed
            print("Name: "+x["name"]+' '+ "Title: "+ x["title"])
            s="Name: "+x["name"]+' '+ "Title: "+ x["title"]
            my_list.append(s)
    employees_s = ' \n'.join(my_list)
    print(estimated_num_employees)
    re = SelectRecipient(employees_s=employees_s,
                            estimated_num_employees=estimated_num_employees,
                            **campaign1).extract()
    
    print(re)

    chosen_employees=[]
    chosen_employees.append(re.champion)
    chosen_employees.append(re.economic_buyer)
    employee_ids=[]
    for x in employees_data["people"]:
        if ("name" in x) and ("title" in x) and x["name"] and x["title"]:
            s=x["name"]
            if s in chosen_employees:
                employee_ids.append(x["id"])

    employee_enriched_data = apollo.bulk_people_enrichment(employee_ids)
    for x in employee_enriched_data["matches"]:

        info = extract_enriched_people_information(x)


        info["online_sources"] = gather_online_sources_wrapper(info,max_length=10000,num=3)


        subject_line = WriteSubjectLine(**(campaign1|info)).extract()

        print(subject_line)
        email = WriteEmailBody(subject_line=subject_line.direct_statement,
                                        **(campaign1|info)).extract()
        print(email)

async def organization_write_email_pipeline(organization_email_request : OrganizationEmailRequest):
    db = create_db_connection()
    apollo= create_apollo()
    campaign1 = await db["campaigns"].find_one({"campaign_id": organization_email_request.campaign_id})
    bulk_organization_enrichment_results = apollo.bulk_organization_enrichment([organization_email_request.recipient_organization_primary_domain])
    j = bulk_organization_enrichment_results["organizations"][0]
    levels=["founder","vp","vice president","c-suite","director","manager","head"]
    estimated_num_employees = int(j["estimated_num_employees"])
    if estimated_num_employees >= 100:
        d = DepartmentSelect(**campaign1).extract()
        print(d)
        r = RoleSelect(departments=d.departments,**campaign1).extract()
        print(r)
        r_2 = r.role_search_keywords_list
        r_2.append("chief")
        r_2.append("founder")
        if estimated_num_employees > 3000:
            employees_data = apollo.get_employees([j["id"]],r_2,levels)
        else:
            employees_data = apollo.get_employees([j["id"]],r_2)
    else:
            employees_data = apollo.get_employees([j["id"]])


    my_list=[]
    print(len(employees_data["people"]))
    for x in employees_data["people"]:
        if ("name" in x) and ("title" in x) and x["name"] and x["title"] and x["name"]:
            print("Name: "+x["name"]+' '+ "Title: "+ x["title"])
            s="Name: "+x["name"]+' '+ "Title: "+ x["title"]
            my_list.append(s)
    employees_s = ' \n'.join(my_list)
    print(estimated_num_employees)
    re = SelectRecipient(employees_s=employees_s,
                            estimated_num_employees=estimated_num_employees,
                            **campaign1).extract()
    
    print(re)

    chosen_employees=[]
    chosen_employees.append(re.champion)
    chosen_employees.append(re.economic_buyer)
    employee_ids=[]
    for x in employees_data["people"]:
        if ("name" in x) and ("title" in x) and x["name"] and x["title"]:
            s=x["name"]
            if s in chosen_employees:
                employee_ids.append(x["id"])

    employee_enriched_data = apollo.bulk_people_enrichment(employee_ids)
    for x in employee_enriched_data["matches"]:

        info = extract_enriched_people_information(x)


        info["online_sources"] = gather_online_sources_wrapper(info,max_length=10000,num=3)


        subject_line = WriteSubjectLine(**(campaign1|info)).extract()

        print(subject_line)
        email = WriteEmailBody(subject_line=subject_line.direct_statement,
                                        **(campaign1|info)).extract()
        print(email)