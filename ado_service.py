import httpx
import base64
from typing import List, Dict, Any

# Importa as nossas configurações e utilitários
from config import settings
from utils import limpar_html

# Cliente HTTP Async reutilizável (melhor performance)
# Vamos inicializá-lo no main.py e passá-lo para cá,
# mas por enquanto vamos criar um novo a cada chamada.
# (Isto será melhorado depois)

def _get_auth_headers() -> Dict[str, str]:
    """Cria o cabeçalho de autenticação Basic."""
    auth_header = base64.b64encode(f":{settings.ADO_PAT}".encode()).decode()
    return {
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth_header}",
    }

async def buscar_workitem_por_id(work_item_id: int) -> Dict[str, Any]:
    """
    Busca o estado MAIS RECENTE de um work item por ID.
    Isto é o que a função "lenta" (job) vai chamar.
    """
    # Queremos TODOS os campos que definimos no nosso schema
    fields = [
        "System.Title",
        "System.AssignedTo",
        "System.Description",
        "Microsoft.VSTS.Common.AcceptanceCriteria",
        "Custom.qtd_licencas", # O nome correto que encontrámos
        "System.CreatedBy",
        "System.CreatedDate"
    ]
    fields_str = ",".join(fields)
    
    # Este URL busca um item por ID e expande os links (para obtermos o 'url.href')
    url = f"https://dev.azure.com/{settings.ADO_ORG}/{settings.ADO_PROJECT}/_apis/wit/workitems/{work_item_id}?$expand=links&fields={fields_str}&api-version=7.0"
    
    headers = _get_auth_headers()
    
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=headers)
            
            if resp.status_code == 200:
                return resp.json() # Retorna o JSON completo do work item
            else:
                print(f"⚠️ Erro ao buscar Work Item {work_item_id}: {resp.status_code} - {resp.text}")
                return {} # Retorna dict vazio em caso de erro
    except Exception as e:
        print(f"🔥 Exceção em buscar_workitem_por_id: {e}")
        return {}


async def obter_comentarios(work_item_id: int) -> List[str]:
    """Obtém comentários existentes e retorna uma lista de textos limpos."""
    url = f"https://dev.azure.com/{settings.ADO_ORG}/{settings.ADO_PROJECT}/_apis/wit/workItems/{work_item_id}/comments?api-version=7.0-preview"
    headers = _get_auth_headers()

    lista_comentarios = []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                comentarios_raw = data.get("comments", [])
                for c in comentarios_raw:
                    texto = c.get("text")
                    if texto:
                        # Vamos assumir que comentários futuros do LLM começam com "🤖"
                        # e não os queremos no payload
                        if not texto.strip().startswith("🤖"):
                            lista_comentarios.append(limpar_html(texto))
            return lista_comentarios
    except Exception as e:
        print(f"⚠️ Erro ao buscar comentários: {e}")
        return []

async def postar_comentario_llm(work_item_id: int, comentario: str):
    """Posta um novo comentário (do LLM) num Work Item."""
    
    url = f"https://dev.azure.com/{settings.ADO_ORG}/{settings.ADO_PROJECT}/_apis/wit/workItems/{work_item_id}/comments?api-version=7.0-preview"
    headers = _get_auth_headers()
    
    # Adicionamos um emoji de robô para o identificar
    body = {"text": f"🤖 **Análise da IA:**\n\n{comentario}"}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, headers=headers, json=body)
            if resp.status_code >= 200 and resp.status_code < 300:
                print(f"✅ Comentário do LLM postado no ID: {work_item_id}")
            else:
                print(f"⚠️ Erro ao postar comentário: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"🔥 Exceção em postar_comentario_llm: {e}")
