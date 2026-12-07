from pydantic import BaseModel
from typing import Optional
from http_routes.dto.route_data_trip_status_request_dto import RouteDataTripStatusRequestDTO

class RouteDataTripHistoryRequestDTO(BaseModel):
    requestedInstitutionsPassed: list[str]
    actualInstitutionsPassed: list[str]
    status: list[RouteDataTripStatusRequestDTO]
    tripStatus: str
    cancellationReason: Optional[str] = None
