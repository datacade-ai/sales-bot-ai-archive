from typing import Type
from pydantic import BaseModel,Field,computed_field

from mirascope.logfire import with_logfire
from mirascope.openai import OpenAIExtractor,OpenAICallParams,OpenAICall
from mirascope.anthropic import AnthropicCall, AnthropicCallParams


class EmailBody(BaseModel):
    body: str = Field(description="the content/body of the email")

@with_logfire
class ReWriteEmailBody(AnthropicCall):
    prompt_template = """
You will act as an editor. You will be given an email which will contain the following: * *
* *Something about the recipient - PERSONALIZATION *
* one or multiple pain points the user may have - PAIN POINT(S) * *
* *What our solution does to help with the recipient's pain point - SOLUTION(S) *
* Proof of some sort (past customers or past successes etc) - PROOF
* A call to action at the end - CTA

You need to assess whether the email needs to be edited based on the following rules:
* The email should be extremely simple and very easy to read.
* The email needs to be under 50 words overall
* No paragraph should have more than two sentences.
* No paragraph should have more than TWENTY words
* There should be no solution offered in the first paragraph.
If either one of these is remotely untrue, you'll need to rewrite the email.

If the email needs to be edited, you'll follow the subsequent guidelines to edit the email:
* Keep the language extremely simple, the tone, direct, and make the email very easy to read.
* The first paragraph Should always be - PERSONALIZATION plus PAIN POINT(S). All in less than Twenty Words.
* The second paragraph should either just be about the SOLUTION(S) or SOLUTION(S) plus PROOF, depending on the length. If SOLUTION(S) and PROOF aren't in the same paragraph, then Proof will be in the subsequent paragraph. No pargraph should be longer than 20 words!
* Always SIGN OFF with the CTA. Use the CTA from the original email.
* DO NOT change any key stats evidences or important information from the original email.
* The email needs to be analytical in nature so if there were statistics included in the original email, make sure to include them in the revised email as well.
* DO NOT add any information not provided in the original email.
* Only generate the email body as a response. NEVER the subject line and NEVER the methodology of why and how you wrote what you wrote.

Your goal is to make the email concise if it isn't already and make it simple to read if it isn't already. Try to do the minimal amount of revisions possible.

Here is an email for you to take a look at:

{email}
"""

    email: str


    call_params = AnthropicCallParams(model="REDACTED", temperature=0.8)