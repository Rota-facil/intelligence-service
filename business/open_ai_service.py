from openai import OpenAI
from http_routes.dto.route_data_request_dto import RouteContentRequestDTO
import os

OPEN_AI_API_KEY = os.environ.get("OPEN_AI_API_KEY", 'your_api_key')
client = OpenAI(
    api_key=OPEN_AI_API_KEY
)


class OpenAIService:
    def generate_route_interpretation(self, route_content: RouteContentRequestDTO):
        return client.responses.create(
            model="gpt-5.4-mini",
            input=f"""
            Você é a inteligência analítica do sistema Rota Fácil.

            Analise TODOS os dados históricos da rota em conjunto. O objetivo principal não é
            narrar as viagens individualmente: é encontrar padrões operacionais que se repetem
            e indicar o que tende a acontecer novamente no futuro.

            Sua análise deve:
            - contar ocorrências e calcular percentuais usando o total de viagens analisadas
            - procurar recorrência em atrasos, pontualidade, cancelamentos, motivos e
              instituições atendidas
            - considerar padrão somente quando houver evidência em pelo menos 2 viagens;
              com uma única ocorrência, informe que não há recorrência suficiente
            - separar fatos observados de previsão
            - indicar uma tendência futura objetiva e seu nível de confiança: baixa, média ou alta
            - considerar como parada esperada de cada viagem somente as instituições em
              "requestedInstitutionsPassed", que representam instituições com alunos
              naquela viagem
            - usar "routeInstitutions" apenas como contexto das instituições cadastradas
              na rota, nunca como obrigação de parada em todas as viagens
            - comparar "requestedInstitutionsPassed" com "actualInstitutionsPassed"
              somente quando a viagem não estiver CANCELLED
            - explicar que uma instituição cadastrada na rota, mas sem alunos solicitando
              atendimento naquela viagem, não representa uma parada perdida
            - para viagens CANCELLED, considerar "cancellationReason" na análise e não
              classificar instituições como não visitadas

            Formato obrigatório da resposta, em Markdown:
            ## Padrão recorrente
            Uma frase objetiva descrevendo o padrão identificado. Se não houver evidência
            suficiente, escreva claramente que não foi identificado padrão recorrente confiável.

            ## Evidências
            - 2 ou 3 bullets com contagens, percentuais, status ou motivos que sustentam o padrão.

            ## Tendência futura
            Uma frase dizendo o comportamento mais provável de se repetir nas próximas viagens,
            incluindo o nível de confiança.

            ## Atenção operacional
            Uma frase curta com a ação ou ponto de monitoramento mais relevante.

            Regras de concisão:
            - máximo de 120 palavras
            - não descreva cada viagem separadamente
            - não invente dados inexistentes
            - não explique funcionalidades do sistema
            - fale como uma IA interna do Rota Fácil
            - priorize um único padrão principal, evitando uma lista extensa de observações

            Dados:
            {route_content.model_dump_json(indent=2)}
            """
        ).output_text
