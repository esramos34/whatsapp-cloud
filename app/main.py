from fastapi import FastAPI
from contextlib import asynccontextmanager
import asyncio
from fastapi.responses import FileResponse
from pathlib import Path
from app.webhook import router as webhook_router
from app.config import settings
from app.timeout_monitor import timeout_monitor
from app.redis_client import redis_client
from app.database import create_tables, get_db, print_pool_status
from app.user_service import UserService
from datetime import datetime
import os
import glob

async def cleanup_redis_on_shutdown():
    """Limpiar Redis y marcar sesiones como expiradas al apagar el servidor"""
    try:
        print("🔄 Iniciando limpieza de Redis al apagar...")
        
        # Obtener todas las claves de sesión en Redis
        user_keys = redis_client.keys("user:*")
        print(f"📊 Encontradas {len(user_keys)} sesiones activas en Redis")
        
        if not user_keys:
            print("ℹ️  No hay sesiones activas para limpiar")
            return
        
        cleaned_count = 0
        for user_key in user_keys:
            try:
                # Extraer número de teléfono de la clave (user:+573001234567)
                phone_number = str(user_key).replace("user:", "")
                
                # Eliminar sesión de Redis
                redis_client.delete_user_session(phone_number)
                print(f"✅ Sesión eliminada para {phone_number}")
                
                cleaned_count += 1
                
            except Exception as e:
                print(f"⚠️  Error limpiando sesión {user_key}: {e}")
                continue
        
        print(f"📊 Resumen de limpieza:")
        print(f"✅ Sesiones eliminadas: {cleaned_count}")
        print(f"✅ Redis limpiado: ✅")
        
    except Exception as e:
        print(f"❌ Error en limpieza de Redis: {e}")
        import traceback
        traceback.print_exc()
        raise

@asynccontextmanager  #asynccontextmanager es una funcion que ejecuta funcion "enter" antes ejecutar bloque de codigo de FAST-API y depues ejecuta otra funcion cuando termina
#o finaliza FAST-API, esta marcado por el yield, cualquier cosa antes yield es la funcion enter y depues de yiel es la funcion end, 
#lifespan es una funcion que se ejecuta cuando se inicia y se cierra la aplicacion
async def lifespan(app: FastAPI):  

    print("🚀 Iniciando WhatsApp Bot...")
    
    # Crear tablas de base de datos
    try:
        create_tables()
        print("✅ Tablas de base de datos creadas/verificadas")
        
        # 📊 Mostrar estado inicial del pool de conexiones
        print("📊 Estado inicial del pool de conexiones:")
        print_pool_status()
        
    except Exception as e:
        print(f"❌ Error creando tablas: {e}")
        raise
    
    # Verificar conexión a Redis
    if redis_client.ping():
        print("✅ Conectado a Redis")
        
        # 🗑️ Limpiar todo Redis al reiniciar
        try:
            user_keys = redis_client.keys("user:*")
            if user_keys:
                print(f"🗑️ Limpiando {len(user_keys)} sesiones de Redis al reiniciar...")
                
                # Eliminar cada sesión
                for key in user_keys:
                    phone_number = str(key).replace("user:", "")
                    redis_client.delete_user_session(phone_number)
                
                print(f"✅ Redis limpiado exitosamente: {len(user_keys)} sesiones eliminadas")
            else:
                print("ℹ️ No hay sesiones en Redis para limpiar")
                
        except Exception as e:
            print(f"❌ Error limpiando Redis al reiniciar: {e}")
    else:
        print("❌ Error: No se puede conectar a Redis")
    
    # Iniciar monitor de timeouts en background
    asyncio.create_task(timeout_monitor.start_monitoring()) #asyncio.create_task agenda una tarea para event loop que maneja
    #corutinas 
    
    yield # yield es una palabra reservada que utiliza python para devolver el control a la funcion que lo llamo, en este caso a la funcion lifespan
    
    # Shutdown
    print("Cerrando WhatsApp Bot...")
    
    # Detener monitor de timeouts
    timeout_monitor.stop_monitoring()
    
    # LIMPIEZA DE REDIS AL APAGAR
    try:
        print("🧹 Limpiando sesiones de Redis al apagar...")
        await cleanup_redis_on_shutdown()
        print("✅ Redis limpiado exitosamente")
    except Exception as e:
        print(f"❌ Error limpiando Redis al apagar: {e}")
        import traceback
        traceback.print_exc()

app = FastAPI(
    title="WhatsApp Bot API - Concurso CONMEBOL",
    lifespan=lifespan
)

app.include_router(webhook_router)

@app.get("/pool-status")
async def get_pool_status():
    """Endpoint para monitorear el estado del pool de conexiones EXPANDIDO"""
    from app.database import get_pool_status, get_pool_health_alert
    status = get_pool_status()
    health_alert = get_pool_health_alert()
    
    return {
        "pool_info": status,
        "health_alert": health_alert,
        "timestamp": datetime.now().isoformat(),
        "description": "Estado del pool EXPANDIDO para campeonato - Capacidad: 225 usuarios simultáneos",
        "recommendations": {
            "normal": "Pool funcionando óptimamente",
            "moderado": "Considerar monitoreo más frecuente",
            "alto_trafico": "Revisar rendimiento y escalabilidad"
        }
    }

@app.get("/participar")
async def participar_concurso():
    """Endpoint para QR que redirige a WhatsApp con mensaje 'participar'"""
    from fastapi.responses import RedirectResponse
    
    # Número de WhatsApp del bot (sin el +)
    whatsapp_number = "15551880667"  # Tu número de pruebas
    
    # Mensaje predefinido que se enviará
    mensaje = "¡Quiero participar por un viaje a la final!"
    
    # URL de WhatsApp con mensaje predefinido
    whatsapp_url = f"https://wa.me/{whatsapp_number}?text={mensaje}" 
    
    # Redirigir directamente a WhatsApp
    return RedirectResponse(url=whatsapp_url, status_code=303)

@app.get("/qr-info")
async def mostrar_info_qr():
    """Endpoint para mostrar información sobre el QR y cómo funciona"""
    return {
        "mensaje": "Escanea el QR para participar en el concurso Amstel x CONMEBOL Libertadores",
        "url_participar": f"http://localhost:8000/participar",
        "whatsapp_number": "15551570832",
        "funcionamiento": {
            "paso_1": "Usuario escanea QR",
            "paso_2": "Se abre WhatsApp con mensaje 'participar'",
            "paso_3": "Usuario envía el mensaje",
            "paso_4": "Bot inicia proceso de registro"
        }
    }

@app.get("/terminos-condiciones")
async def servir_terminos_condiciones():
    """Endpoint para servir el archivo PDF de términos y condiciones"""

    
    # Buscar archivos PDF de diferentes maneras
    pdf_files = []
    
    # Método 1: Buscar por patrón
    pdf_files.extend(glob.glob("*.pdf"))
    # Método 2: Buscar por nombre específico
    specific_names = [
        "TÉRMINOS Y CONDICIONES Amstel.pdf"
    ]
    
    for name in specific_names:
        if os.path.exists(name):
            pdf_files.append(name)
    
    # Método 3: Buscar por contenido del nombre
    for file in os.listdir("."):
        if file.lower().endswith('.pdf') and 'terminos' in file.lower():
            pdf_files.append(file)
    
    # Si no encontramos archivos, devolver error con información de debug
    if not pdf_files:
        return {
            "error": "Archivo de términos y condiciones no encontrado",
            "archivos_en_directorio": [f for f in os.listdir(".") if f.endswith('.pdf')],
            "directorio_actual": os.getcwd(),
            "debug_info": "No se encontraron archivos PDF con 'terminos' en el nombre"
        }
    
    # Usar el primer archivo encontrado
    pdf_path = pdf_files[0]
    
    # Verificar que el archivo existe y es accesible
    if not os.path.exists(pdf_path):
        return {
            "error": f"Archivo encontrado pero no accesible: {pdf_path}",
            "archivos_disponibles": pdf_files
        }
    
    # Servir el archivo PDF
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename="Terminos_y_Condiciones_Amstel.pdf"
    )

@app.get("/terminos-condiciones-info")
async def info_terminos_condiciones():
    """Endpoint para mostrar información sobre los términos y condiciones"""
    return {
        "titulo": "Términos y Condiciones - Concurso Amstel x CONMEBOL Libertadores",
        "descripcion": "Documento oficial con los términos y condiciones del concurso",
        "url_directa": "/terminos-condiciones",
        "url_completa": "http://localhost:8000/terminos-condiciones",
        "formato": "PDF",
        "tamaño": "54KB",
        "instrucciones": {
            "paso_1": "Hacer clic en el enlace de términos y condiciones",
            "paso_2": "El PDF se abrirá en el navegador o se descargará",
            "paso_3": "Leer y aceptar los términos para continuar con el registro"
        }
    }

@app.get("/politica-privacidad")
async def servir_politica_privacidad():
    """Endpoint para servir la política de privacidad"""
    from pathlib import Path
    
    # Ruta al archivo HTML de política de privacidad
    html_path = Path("politica_privacidad.html")
    
    # Verificar si el archivo existe
    if not html_path.exists():
        return {"error": "Archivo de política de privacidad no encontrado"}
    
    # Servir el archivo HTML
    from fastapi.responses import HTMLResponse
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    return HTMLResponse(content=html_content, status_code=200)

@app.get("/politica-privacidad-info")
async def info_politica_privacidad():
    """Endpoint para mostrar información sobre la política de privacidad"""
    return {
        "titulo": "Política de Privacidad - Concurso Amstel x CONMEBOL Libertadores",
        "descripcion": "Documento oficial con la política de privacidad del concurso",
        "url_directa": "/politica-privacidad",
        "url_completa": "http://localhost:8000/politica-privacidad",
        "formato": "HTML",
        "secciones": [
            "Quién es quién (Controlador/Encargado/Subencargado)",
            "Datos que tratamos",
            "Finalidad exclusiva",
            "Base legal",
            "Menores de edad",
            "Plazo de conservación",
            "Destinatarios",
            "Seguridad",
            "Sus derechos",
            "Uso de imágenes",
            "Cambios a esta política",
            "Información de contacto"
        ],
        "contacto_principal": "eramos@reinec.com",
        "ultima_actualizacion": "29 de agosto de 2025"
    }

