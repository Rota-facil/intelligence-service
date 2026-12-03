from pydantic import BaseModel


class RadarAgentResponseDTO(BaseModel):
    id: str
    answer: str
