from typing import Type
from pydantic import BaseModel,Field,computed_field

from mirascope.openai import OpenAIExtractor,OpenAICallParams,OpenAICall
from mirascope.anthropic import AnthropicCall, AnthropicCallParams


class EmailBody(BaseModel):
    body: str = Field(description="the body of the email")

class WriteFollowUpBody(AnthropicCall):
    prompt_template = """
You will be given the following:

INITIAL EMAIL - This was the first email you sent to the recipient.

FOLLOW UP NUMBER - This will be FOLLLOW UP number after the initial email and will be either 1 or 2 or 3...,N.

FOLLOW UP Content - This will have the follow up email(s) content. If FOLLOW UP NUMBER is 1, then you will get no content here because this is going to be the first follow up you are about to write.

You will write the follow up email according to the following guidelines:

* The email needs to be as concise as possible, NO LONGER THAN 40 words.

* The you need to decide what would be the best way to follow up based on the FOLLOW UP NUMBER and previous context given to you.

* You write in the simplest words possible. The email should be super easy to read.

* If there are multiple paragraphs in the email, No paragraph should be longer than 15 words.

* Do not do any pleasantries and always communicate in a very direct way.

* Never say things like" Just checking to see", "Just thought I'd follow up", "Just circling back", "I'm sure you must be busy" or "I'm just following up". Never be apologetic in your tone.

* Never say things already said in the previous emails. You may use information from the previous emails as context ONLY and use them to pose a question. DO NOT spintax something previously said to say that again.

* You may say things like "If this is a problem for you...", "This is might not be a problem for you but if it is..." etc. Do NOT rely on these, and apply your own mind to come up with stuff.

* If you are writing FOLLOW UP NUMBER 2 or greater, use a joke or humor to try and get the customer on a 20 minute call.

* Never suggest an exact day or a time for a call. You may, however, ask whether the recipient has time for a call next week or the week after.

* NEVER use emojis.

* Only generate the email body as a response. NEVER the subject line and NEVER the methodology of why and how you wrote what you wrote.

Now, use the following information to generate a follow up email.

Follow this sample structure for all follow ups:

" Hey recipient's name from the initial email,

sentence(s)

sentence(s)

"

INITIAL EMAIL : {initial_email}

FOLLOW UP NUMBER: {follow_up_number}

FOLLOW UP Content - {follow_up_content}

"""

    initial_email:str
    follow_up_number:int
    follow_up_content:list[str]

    call_params = AnthropicCallParams(model="REDACTED", temperature=0.8)