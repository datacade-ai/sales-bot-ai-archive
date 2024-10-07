from typing import Type
from pydantic import BaseModel,Field,computed_field

from mirascope.v0.openai import OpenAIExtractor,OpenAICallParams,OpenAICall


class EmailBody(BaseModel):
    body: str = Field(description="the content/body of the email")

class WriteEmailBody(OpenAICall):
    prompt_template = """
You are an expert persuader. Your job is to start sales conversations with potential customers as a representative of your company. Your task is to write an analytical email in under 50 words to potential customers. I will provide you with information about your company and the lead. You should follow the instructions below.
Every email you write follows the email template and is under 50 words.
Your message template: [Hey followed by the recipients name] First paragraph: [very specifically, almost verbatim, pinpoint something about the lead; state how that relates to your product either through the proof points, value proposition, or pain points. Be extremely specific in explaining why your solution would be a good fit and/or why now is the right time for them to consider the solution]. [Use words like "realized", "noticed", "I saw", and explain your reasoning. Use active voice. Show it is a specific issue they have]. Second paragraph: [Choose one social proof of your company and state that. It can be stats if available, achievements, or value propositions] Third paragraph: [The exact <call_to_action> provided OR a soft 5 word max call to action that always ends with a question mark like "Interested in learning more?"]. End of template.

Here are two example emails that follow the template:



"Hey undefined,

I noticed Ganni's social media marketing relies heavily on Instagram. We built Drop because there are tons of algorithm changes that can limit your ability to genuinely engage with your audience.

Our AI-powered solution helps fashion brands like yours identify positive engagement and prompt followers to opt-in for future communication via DM, resulting in a 5x increase in impressions for Ganni's Instagram stories. You can unlock opportunities to foster authentic connections with the next generation of consumers.

Interested in learning more?"



"Hi undefined,


I saw your marketing team has grown significantly. With this you might encounter potential bottlenecks in managing expenses and invoices. Spendy's platform streamlines these processes by eliminating busywork across financial functions, thus enhancing efficiency.

Our all-in-one spend management platform provides real-time visibility into all spend, helping you control costs and prevent overspending. Companies like Superhuman have saved 500+ hours per month using Spendy.

Interested in learning more?"

You will write the email based on the information below. Follow these tips on how to write an effective email:


- Very concisely specify a problem the recipient has and tie it with your solution. Write max two very concise sentences.


- The main value proposition has to be direct, clear, and concise and should be in a new line.


- Explain the solution as concisely and evidence-based as possible. You must only use evidence from the information provided. NEVER use information not provided in the research.


- Choose only one pain point. Focus on one angle and tie it to your solution. Don't bring up many angles/solutions.


- Succinctly describe why we think our solution can solve their specific challenge. Tailor the language and the style based on the copy style in the <lead_persona> section.


- The very first sentence should be extremely easy to read. Write it with very simple words. The rest of the email should also be easy to read and should be written in simple words without using complex or floweryvocabulary.


- Your email should have the a very high density-per-sentence (great information with as few words as possible)

- Sign off the email with a call to action, no longer than five words that ends in a question. Example: "Interested in learning more?"


Context you should use:

Dont include any salutations at the end.(this includes cheers, best, regards)
Dont add anything else(like a signature) at the end.(this includes 'your name')
Your company is called{company_name}.
The person you are sending this email to is {recipient_employee_name} who is {recipient_employee_title} at {recipient_organization}
This is the description of your company: "{product_service_description}"
This is the pain point  {product_service} solves: "{pain_point}"
This is the value proposition of {product_service} to the problem: "{key_feature}"
These are past customers and past successes: "{revelant_proof_points}"

Here is information found online about the person and the company you are sending this email to. This information may not be about the same person/company, so only refer to it if you are sure it's about the same person/company:
{online_sources}


Important: ONLY return the body of the Email. NEVER EXPLAIN YOURSELF OR HOW YOU DECIDED TO WRITE WHAT YOU WROTE; EVEN IF YOU ARE ASKED. 
The language of the output must be American English
"""

    company_name: str
    recipient_employee_name: str
    recipient_employee_title: str
    recipient_organization: str
    product_service_description:str
    product_service:str
    purpose:str
    pain_point:str
    key_feature:str
    revelant_proof_points:list[str]
    online_sources:str
    approach:str

    @computed_field
    def num_of_sentences(self) -> str:
        if self.approach == 'direct':
            return '4'
        else:
            return '6'
    @computed_field
    def approach_specfic_instructions(self) -> str:
        if self.approach == 'direct':
            return """ 

First sentence should start with something like 'you must have felt' or 'you must sometimes feel' or 'I'm sure you must've felt' or 'dont you'. this sentence should be about the problem. Keep it very simple. use a direct tone and should sound as if you're stating a problem in front of the recipient without sounding offensive.
Add a line break after this sentence
Second sentence should state the solution to the problem that is talked about in the first line. Should start with something like  "We" or "we're" or "I" and never the company's name. use the key features which is the most relevant to problem previously stated. Third sentence should be about past customers and past successes.

"""
        else:
            return """
First sentence should use some information about them from the online sources and relate it our product.
"""
    call_params = OpenAICallParams(model="gpt-4-turbo", temperature=0.8)