from fastapi import APIRouter, Depends

from http_routes.dto.create_route_heat_map_request_dto import RouteHeatMapRequestDTO
from http_routes.dto.point_request_dto import PointRequestDto
from http_routes.dto.route_data_request_dto import RouteContentRequestDTO
from business.heat_maps_service import HeatMapService
from business.open_ai_service import OpenAIService
from business.radar_agent_service import RadarAgentService
from http_routes.dto.radar_agent_request_dto import RadarAgentRequestDTO
from http_routes.dto.radar_agent_response_dto import RadarAgentResponseDTO
from http_routes.security import validate_internal_api_key
router = APIRouter(prefix="/intelligence")


heat_map_service = HeatMapService()
open_ai_service = OpenAIService()
radar_agent_service = RadarAgentService()

@router.get("/")
async def heath_check():
    return "intelligence-service is running"

@router.post("/route/heat-map")
async def generate_heat_map(route_heat_map: RouteHeatMapRequestDTO):
    pre_signed_url = heat_map_service.make_heat_map(route_heat_map)
    return {'preSignedUrlHeatMap': pre_signed_url}

@router.post("/route/interpretation")
async def generate_route_interpretation(route_content: RouteContentRequestDTO):
    route_interpretation = open_ai_service.generate_route_interpretation(route_content)
    return {
        'routeInterpretation': route_interpretation
    }


@router.post(
    "/agent/radar",
    response_model=RadarAgentResponseDTO,
    dependencies=[Depends(validate_internal_api_key)],
)
def answer_radar_agent(request: RadarAgentRequestDTO):
    return radar_agent_service.answer(request)
