from typing import Type
from pydantic import BaseModel,Field

from mirascope.v0.openai import OpenAIExtractor,OpenAICallParams
from mirascope.v0.anthropic import AnthropicCall, AnthropicCallParams


class Subject(BaseModel):
    goal: str = Field(description="The goal of the statement is to make sure the recipient is interest in talking further")
    direct_statement: str = Field(description="direct statement")

class WriteSubjectLine(AnthropicCall):
    prompt_template = """
The problem: {pain_point}
Recipient Name: {recipient_employee_first_name}

Your goal is to write a statement which will be directed at a recipient according to the following guidelines:

- The statement will be between 2 to 6 words in length.

- You need to get to the crux of the problem you've been given. 

- You will generate the statement based on either the crux of the problem, the biggest consequence that can stem from the problem or the main bad actor responsible for the problem.

- The statement should be constructed in a way most likely to get a response out of the recipient in the simplest terms, without sounding offensive.

- You may use language from the problem you've been given, although it is recommended that you don't use the exact language from the pain point and apply your own mind.

- The statement should be direct and should use very simple vocabulary.

- The statement should be very easy to read and should not create any cognitive load while reading.

- You MAY use "you are", "your", or "you're" to make it directed at the other person. Or you may just identify the problem in some words.

- Never use emojis and try to use little to no punctuation in the statement.

- DO NOT try to sell or even sound salesy in the statement. 

- Your statement may be posed in the form of a question.


Here are some good example responses:

1- "high ransomware risk "

2- "You're overpaying for staff transport"

3- "losing revenue"

4- "wide open to data-breaches"

5 - "Invoice recon a nightmare?"

6 - " Wide open to hackers"


Here are some bad example responses:

1- "Affordable solution needed"

2 - "solve transport"

3 - "cheap rates available"

4 - "Cyber defense budget crunch"




Important: Your response should only contain the statement and nothing else!"""


    recipient_employee_first_name:str
    pain_point:str

    
    call_params = AnthropicCallParams(model="REDACTED", temperature=0.8)