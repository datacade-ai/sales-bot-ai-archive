from typing import Type
from pydantic import BaseModel,Field, computed_field

from mirascope.openai import OpenAIExtractor,OpenAICallParams


class Index(BaseModel):
    index: int = Field(description="The index")

class SolutionMapping(OpenAIExtractor[Index]):
    extract_schema: Type[Index] = Index
    prompt_template = """
Given a problem, some solutions, pick the solutions that is the most relevant to the problem. Reply only with the index of the solution
The Problem: {pain_point}

Potential solutions:
{indexed_list}

"""

    pain_point: str
    l: list[str]


    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)


class ProofPointMapping(OpenAIExtractor[Index]):
    extract_schema: Type[Index] = Index
    prompt_template = """
Given a problem, some proof points, pick the proof point that is the most relevant to the problem.
A proof point is defined as the evidence that a product solves the problem.
Reply only with the index of the proof points.
The Problem: {pain_point}

Potential solutions:
{indexed_list}

"""

    pain_point: str
    l: list[str]


    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)

class GeneralProofPointMapping(OpenAIExtractor[Index]):
    extract_schema: Type[Index] = Index
    prompt_template = """

A proof point is defined as the evidence that a product solves the problem.
Choose the proof point that is the most general in terms of successes. 
Reply only with the index of the proof points.

Potential proof points:
{indexed_list}

"""

    l: list[str]


    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)

