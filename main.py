from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import json
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Importa nossos componentes
from config import settings
# Importa as NOVAS funções que acabámos de criar
import ado_service
from payload_parser import parse_workitem_api_response

app = FastAPI()
scheduler = AsyncIOScheduler() # O nosso agendador

# ---------------------------------------------------------------
# FUNÇÃO DE VALIDAÇÃO (Agora 100% implementada)
# ---------------------------------------------------------------
async def run_validation_job(work_item_id: int):
    """
    Esta é a função que o scheduler vai chamar após o delay.
    É aqui que o trabalho "pesado" (API, LLM) acontece.
    """
    print(f"\n✅ [JOB INICIADO] - {datetime.now()}")
    print(f"⚙️ Processando validação para o Work Item ID: {work_item_id}")
    
    try:
        # 1. Buscar dados "frescos" do ADO:
        dados_frescos = await ado_service.buscar_workitem_por_id(work_item_id)
        if not dados_frescos:
            print(f"❌ Falha ao buscar dados do ID {work_item_id}. Job cancelado.")
            return

        # 2. Parsear os dados:
        validated_item = await parse_workitem_api_response(dados_frescos)
        
        # 3. Buscar comentários (separadamente)
        validated_item.recent_comments = await ado_service.obter_comentarios(work_item_id)

        print(f"--- JSON Limpo Gerado para ID {work_item_id} ---")
        print(validated_item.model_dump_json(indent=2))
        
        # 4. (FUTURO) Chamar o LLM para validar:
        #    print("Enviando para validação do LLM...")
        #    resposta_llm = await llm.validar(validated_item)
        #    print(f"Resposta do LLM: {resposta_llm}")

        # 5. (FUTURO) Postar comentário de volta no ADO:
        #    await ado_service.postar_comentario_llm(work_item_id, "Sua história foi validada com sucesso!")

        print(f"✅ [JOB CONCLUÍDO] para ID: {work_item_id}\n")

    except Exception as e:
        print(f"🔥 [JOB FALHOU] Erro no job {work_item_id}: {e}")
    

# ---------------------------------------------------------------
# EVENTOS DE STARTUP/SHUTDOWN DO FASTAPI
# ---------------------------------------------------------------
@app.on_event("startup")
def startup_event():
    scheduler.start()
    print("Scheduler iniciado...")

@app.on_event("shutdown")
def shutdown_event():
    scheduler.shutdown()
    print("Scheduler desligado.")

# ---------------------------------------------------------------
# ENDPOINT 1: O Webhook (Rápido / "Burro")
# ---------------------------------------------------------------
@app.post("/webhook")
async def receber_webhook(request: Request):
    """
    Recebe o webhook, extrai o ID e agenda a validação.
    """
    try:
        data = await request.json()
    except json.JSONDecodeError:
        print("⚠️ Payload não é um JSON válido.")
        raise HTTPException(status_code=400, detail="Payload não é um JSON válido.")
        
    event_type = data.get("eventType")
    resource = data.get("resource", {})

    if event_type not in ["workitem.created", "workitem.updated"]:
        return JSONResponse(
            {"status": "ignored", "reason": f"Event type '{event_type}' not processed."}
        )

    work_item_id = (
        resource.get("workItemId") 
        or resource.get("id") 
        or resource.get("revision", {}).get("id") 
        or 0
    )
    
    if not work_item_id:
        print("⚠️ Nenhum ID de Work Item encontrado no payload")
        raise HTTPException(status_code=400, detail="Nenhum ID de Work Item encontrado no payload")

    # -------------------------------------------------
    # LÓGICA DE AGENDAMENTO (DEBOUNCING)
    # -------------------------------------------------
    try:
        job_id = f"validate-story-{work_item_id}"
        delay_em_segundos = settings.VALIDATION_DELAY_SECONDS
        run_time = datetime.now() + timedelta(seconds=delay_em_segundos)

        scheduler.add_job(
            run_validation_job,
            'date',
            run_date=run_time,
            args=[work_item_id],
            id=job_id,
            replace_existing=True # O "Debouncing"
        )
        
        print(f"🕒 Tarefa '{job_id}' agendada para: {run_time.strftime('%Y-%m-%d %H:%M:%S')}")
        return JSONResponse({"status": "agendado", "id": work_item_id})

    except Exception as e:
        print(f"🔥 Erro fatal no agendamento: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao agendar tarefa: {e}")

