from typing import Type
from pydantic import BaseModel,Field, computed_field

from mirascope.core import openai, Messages


class Index(BaseModel):
    index: int = Field(description="The index")

class SolutionMapping():

    def __init__(self, pain_point: str, l: list[str]):
        self.pain_point = pain_point
        self.l = l
    
    @openai.call(model="gpt-4o",response_model=Index)
    def extract(self) -> Index:
        prompt = self.prompt_template.format(pain_point=self.pain_point, indexed_list=self.indexed_list)
        return {
            "messages":[Messages.User(content=prompt)],
            "call_params" : {"temperature":0}
        }
    
    prompt_template = """
Given a problem, some solutions, pick the solutions that is the most relevant to the problem. Reply only with the index of the solution
The Problem: {pain_point}

Potential solutions:
{indexed_list}
"""
    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s

class ProofPointMapping():

    def __init__(self, pain_point: str, l: list[str]):
        self.pain_point = pain_point
        self.l = l

    @openai.call(model="gpt-4o",response_model=Index)
    def extract(self) -> Index:
        prompt = self.prompt_template.format(pain_point=self.pain_point, indexed_list=self.indexed_list)
        return {
            "messages":[Messages.User(content=prompt)],
            "call_params" : {"temperature":0}
        }

    prompt_template = """
Given a problem, some proof points, pick the proof point that is the most relevant to the problem.
A proof point is defined as the evidence that a product solves the problem.
Reply only with the index of the proof points.
The Problem: {pain_point}

Potential proof points:
{indexed_list}

"""
    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s


class GeneralProofPointMapping():

    def __init__(self, l: list[str]):
        self.l = l

    @openai.call(model="gpt-4o",response_model=Index)
    def extract(self) -> Index:
        prompt = self.prompt_template.format(indexed_list=self.indexed_list)
        return {
            "messages":[Messages.User(content=prompt)],
            "call_params" : {"temperature":0}
        }

    prompt_template = """
A proof point is defined as the evidence that a product solves the problem.
Choose the proof point that is the most general in terms of successes. 
Reply only with the index of the proof points.

Potential proof points:
{indexed_list}

"""


    @computed_field
    def indexed_list(self) -> str:
        s = ''
        for i in range(0,len(self.l)):
            s+= str(i) + ' ' + self.l[i] +' \n'
        return s


