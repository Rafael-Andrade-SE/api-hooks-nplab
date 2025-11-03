import html
import re

def limpar_html(valor: str | dict | None) -> str:
    """Remove tags HTML e converte entidades HTML, mesmo se vier como dict."""
    if not valor:
        return ""
    if isinstance(valor, dict):
        valor = valor.get("newValue") or valor.get("oldValue") or ""
    
    if not isinstance(valor, str):
        valor = str(valor)
    
    valor = re.sub(r"<(p|li)[^>]*>", "\n", valor, flags=re.IGNORECASE)
    texto_sem_tags = re.sub(r"<[^>]+>", " ", valor)
    texto_limpo = re.sub(r"(\s*\n\s*)+", "\n", texto_sem_tags).strip()
    
    return html.unescape(texto_limpo)


def extract_robust_field(fields: dict, field_name: str) -> str:
    """
    Extrai um campo que pode ser string, dict ('newValue') ou None.
    Usado para System.CreatedBy, System.CreatedDate, System.AssignedTo.
    """
    raw_value = fields.get(field_name)
    
    if isinstance(raw_value, str):
        return raw_value.strip()
    
    if isinstance(raw_value, dict):
        # Pega o 'newValue' ou 'oldValue'
        value = raw_value.get("newValue") or raw_value.get("oldValue")
        return value.strip() if value else ""
    
    # Se for None ou outro tipo, retorna string vazia
    return ""