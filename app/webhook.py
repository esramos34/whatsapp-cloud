# app/webhook.py
from fastapi import APIRouter, Request, HTTPException, Query
from fastapi.responses import PlainTextResponse
from app.config import settings
from app.flow_handler import FlowHandler
from app.redis_client import redis_client
import hmac
import asyncio

router = APIRouter()

@router.get("/webhook")
async def verify(
    mode: str | None = Query(None, alias="hub.mode"),
    challenge: str | None = Query(None, alias="hub.challenge"),
    verify_token_in: str | None = Query(None, alias="hub.verify_token"),
):
    # Logs de diagnóstico (se verán en consola)
    print(
        "[WEBHOOK VERIFY] mode=", mode,
        " challenge=", challenge,
        " provided_token=", (verify_token_in or ""),
        " expected_token=", settings.VERIFY_TOKEN
    )

    # Normaliza valores
    mode_ok = (mode or "").lower() == "subscribe"
    provided = (verify_token_in or "").strip()
    expected = (settings.VERIFY_TOKEN or "").strip()

    # Comparación segura (evita problemas de espacios, etc.)
    if mode_ok and challenge and hmac.compare_digest(provided, expected):
        return PlainTextResponse(challenge)  # devolver EXACTO el challenge

    raise HTTPException(status_code=403, detail="Forbidden")

@router.post("/webhook")  # usado cuando un usuario te manda un mensaje
async def receive(request: Request):
    body = await request.json()
    
    # Verificar conexión a Redis
    if not redis_client.ping():
        print("Error: No se puede conectar a Redis")
        return {"status": "error", "message": "Redis no disponible"}
    
    try:
        # Procesar mensajes de WhatsApp
        if body.get("object") == "whatsapp_business_account":
            entries = body.get("entry", [])
            
            for entry in entries:
                changes = entry.get("changes", [])
                
                for change in changes:
                    if change.get("field") == "messages":
                        value = change.get("value", {})
                        messages = value.get("messages", [])
                        
                        for message in messages:
                            phone_number = message.get("from")
                            message_id = message.get("id")
                            message_type = message.get("type")
                            
                            if not phone_number:
                                continue
                            
                            # Obtener contenido del mensaje
                            message_text = ""
                            media_id = None
                            
                            if message_type == "text":
                                message_text = message.get("text", {}).get("body", "")
                            elif message_type == "interactive":
                                button_reply = message.get("interactive", {}).get("button_reply", {})
                                message_text = button_reply.get("title", "")
                            elif message_type == "image":
                                message_text = "imagen_enviada"
                                media_id = message.get("image", {}).get("id")
                            elif message_type in ["video", "audio", "document"]:
                                message_text = f"{message_type}_enviado"
                                media_id = message.get(message_type, {}).get("id")
                            
                            # Log simple del mensaje
                            print(f"[DEBUG] 📱 {phone_number}: '{message_text}' ({message_type})")
                            
                            # Procesar mensaje asíncronamente
                            asyncio.create_task(
                                process_message_async(phone_number, message_text, message_type, media_id)
                            )
        
        return {"status": "ok"}
        
    except Exception as e:
        print(f"Error procesando webhook: {e}")
        return {"status": "error", "message": str(e)}

async def process_message_async(phone_number: str, message_text: str, message_type: str, media_id: str = None):
    """Procesar mensaje de forma asíncrona"""
    try:
        print(f"[DEBUG] Procesando mensaje para {phone_number}: '{message_text}' (tipo: {message_type})")
        FlowHandler().process_message(phone_number, message_text, message_type, media_id)
        print(f"[DEBUG] Mensaje procesado exitosamente para {phone_number}")
    except Exception as e:
        print(f"Error procesando mensaje para {phone_number}: {e}")
        import traceback
        traceback.print_exc()

@router.get("/health")
async def health_check():
    """Endpoint para verificar el estado del servicio"""
    redis_status = redis_client.ping()
    return {
        "status": "ok",
        "redis_connected": redis_status,
        "service": "whatsapp-bot"
    }
