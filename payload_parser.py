import re
from typing import Dict, Any

# Importa todos os nossos componentes
from schemas import ValidatedWorkItem
from utils import limpar_html
# (Não precisamos mais do extract_robust_field, a resposta da API é mais simples)

async def parse_workitem_api_response(work_item_data: Dict[str, Any]) -> ValidatedWorkItem:
    """
    Processa o JSON de resposta da API (de /wit/workitems/{id})
    e o transforma no nosso objeto ValidatedWorkItem.
    """
    
    if not work_item_data:
        raise ValueError("Dados do work item estão vazios. Não é possível fazer o parse.")

    work_item_id = work_item_data.get("id", 0)
    if not work_item_id:
        raise ValueError("ID não encontrado nos dados da API.")

    # O JSON da API tem os campos dentro de 'fields'
    fields = work_item_data.get("fields", {})

    # 1. Extrair Campos
    # A resposta da API é mais simples: os campos são 'str' ou 'int', não 'dict'
    title_clean = limpar_html(fields.get("System.Title", ""))
    description_raw = fields.get("System.Description", "")
    acceptance_raw = fields.get("Microsoft.VSTS.Common.AcceptanceCriteria", "")
    
    # O campo 'CreatedBy' na API é um objeto
    created_by_obj = fields.get("System.CreatedBy", {})
    created_by = created_by_obj.get("displayName", "") if created_by_obj else ""
    
    created_date = fields.get("System.CreatedDate", "")
    
    assigned_to_raw = fields.get("System.AssignedTo")
    if assigned_to_raw and isinstance(assigned_to_raw, dict):
        assigned_to_clean = assigned_to_raw.get("displayName", "Não Atribuído")
    else:
        assigned_to_clean = "Não Atribuído" # Pode vir nulo

    # 2. Extrair 'Objetivo' da Descrição (lógica que já tínhamos)
    objective_clean = ""
    try:
        match = re.search(
            r"<strong>Objetivo<\/strong>(?::\s*(.*?)\s*<[\/]|[^<]*<\/h\d>\s*<p>(.*?)<\/p>)",
            description_raw, re.IGNORECASE | re.DOTALL
        )
        if match:
            objective_text = match.group(1) or match.group(2) or ""
            objective_clean = limpar_html(objective_text)
    except Exception as e:
        print(f"⚠️ Erro ao extrair 'Objetivo': {e}")
        objective_clean = "[Erro ao parsear objetivo]"

    # 3. Limpar Descrição e Critérios
    description_clean = limpar_html(description_raw)
    acceptance_clean = limpar_html(acceptance_raw)

    # 4. Extrair Campo Personalizado (como int)
    qtd_licencas_raw = fields.get("Custom.qtd_licencas", 0)
    qtd_licencas = 0
    try:
        # A API retorna como int ou float (ex: 10 ou 10.0)
        qtd_licencas = int(float(qtd_licencas_raw))
    except (ValueError, TypeError):
        qtd_licencas = 0 # Fallback

    # 5. Extrair a URL
    # A URL vem do objeto '_links' no topo, não de 'fields'
    url = work_item_data.get("_links", {}).get("html", {}).get("href", "")

    # 6. Montar o Objeto Pydantic
    # (Nota: 'recent_comments' NÃO é preenchido aqui, será preenchido no main.py)
    validated_item = ValidatedWorkItem(
        id=work_item_id,
        event_type="Job", # O evento agora é o nosso Job agendado
        title=title_clean,
        assigned_to=assigned_to_clean,
        description=description_clean,
        objective=objective_clean or "Não especificado",
        acceptance_criteria=acceptance_clean or "Não especificado",
        qtd_licencas=qtd_licencas,
        created_by=created_by,
        created_date=created_date,
        url=url,
        # 'recent_comments' será preenchido pelo orquestrador (main.py)
    )
    
    return validated_item
