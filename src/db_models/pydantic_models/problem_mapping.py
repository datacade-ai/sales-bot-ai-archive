from pydantic import BaseModel

class ProblemMapping(BaseModel):
    solution_map: list[int]
    proof_point_map: list[int]
    general_proof_point: int