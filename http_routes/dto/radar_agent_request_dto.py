from uuid import UUID

from pydantic import BaseModel, Field


class RadarAgentFileDTO(BaseModel):
    id: UUID
    name: str | None = None


class RadarAgentRequestDTO(BaseModel):
    question: str
    previousResponseId: str | None = None
    files: list[RadarAgentFileDTO] = Field(default_factory=list)
    mcpAuthorization: str
