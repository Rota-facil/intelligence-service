import os

from openai import OpenAI

from http_routes.dto.radar_agent_request_dto import RadarAgentRequestDTO


class RadarAgentService:
    def __init__(self) -> None:
        self.client = OpenAI(api_key=os.environ.get("OPEN_AI_API_KEY", "your_api_key"))
        self.model = os.environ.get("RADAR_OPEN_AI_MODEL", "gpt-5.4-mini")
        self.tunnel_id = os.environ.get("CONTROL_PLANE_TUNNEL_ID", "")

    def answer(self, request: RadarAgentRequestDTO) -> dict[str, str]:
        prompt = self._build_prompt(request)
        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            store=True,
            previous_response_id=request.previousResponseId,
            tools=[
                {
                    "type": "mcp",
                    "server_label": "rota_facil",
                    "tunnel_id": self.tunnel_id,
                    "authorization": request.mcpAuthorization,
                    "require_approval": "never",
                }
            ],
        )
        return {"id": response.id, "answer": response.output_text or ""}

    def _build_prompt(self, request: RadarAgentRequestDTO) -> str:
        files = ""
        if request.files:
            files = (
                "\nindex + identificadores de arquivos enviados que devem ser enviados "
                "separadamente para cada feramenta solicitada:\n"
                + "".join(
                    f"{index} {file.name or ''}id: {file.id}\n"
                    for index, file in enumerate(request.files)
                )
            )

        return (
            "requisito: você é um agente que se chama Radar, esse é o seu nome. "
            "Utilize respostas formatas em markdown\ninput:"
            + request.question
            + files
        )
