# app/timeout_monitor.py
import asyncio
from datetime import datetime, timedelta
from app.redis_client import redis_client

from app.config import settings

class TimeoutMonitor:  #TimeoutMonitor es una clase que se encarga de monitorear los timeouts de los usuarios
    def __init__(self):
        self.is_running = False   #is_running es una variable que se encarga de verificar si el monitor de timeouts está corriendo
    
    async def start_monitoring(self):
        """Iniciar monitoreo de timeouts y limpieza de Redis"""  #start_monitoring es una función que se encarga de iniciar el monitor de timeouts
        if self.is_running:
            return  #si el monitor de timeouts está corriendo, se retorna
            
        self.is_running = True  #si el monitor de timeouts no está corriendo, se inicia
        print("Iniciando monitor de timeouts...")  #se imprime un mensaje en la consola
        
        # 🗑️ Limpiar todo Redis al iniciar el monitor
        try:
            user_keys = redis_client.keys("user:*")
            if user_keys:
                print(f"🗑️ Limpiando {len(user_keys)} sesiones de Redis al iniciar monitor...")
                for key in user_keys:
                    phone_number = str(key).replace("user:", "")
                    redis_client.delete_user_session(phone_number)
                print(f"✅ Redis limpiado al iniciar monitor")
            else:
                print("ℹ️ No hay sesiones en Redis para limpiar al iniciar monitor")
        except Exception as e:
            print(f"❌ Error limpiando Redis al iniciar monitor: {e}")
        
        while self.is_running:  #mientras el monitor de timeouts esté corriendo
            try:
                # Limpiar sesiones expiradas cada 10 segundos
                await self.clean_expired_sessions()  #se limpia las sesiones expiradas
                await asyncio.sleep(30)  #se espera 30 segundos
            except Exception as e:
                print(f"Error en monitor de timeouts: {e}")  #se imprime un mensaje en la consola
                await asyncio.sleep(30)  #se espera 30 segundos
    
    async def clean_expired_sessions(self): #clean_expired_sessions es una función que se encarga de limpiar las sesiones expiradas
        """Usar Redis para detectar usuarios activos y verificar expiración SIN consultar BD"""
        print("🔍 Ejecutando limpieza de sesiones expiradas usando Redis...")  #se imprime un mensaje en la consola
        try:
            # Obtener usuarios activos desde Redis (más eficiente)
            session_keys = redis_client.keys("user:*")  #se obtienen las claves de sesión
            
            deleted_count = 0  #se inicializa el contador de sesiones eliminadas
            expired_count = 0  #se inicializa el contador de sesiones expiradas
            proactive_messages = 0  #se inicializa el contador de mensajes proactivos
            
            print(f"📊 Verificando {len(session_keys)} usuarios activos en Redis...")  #se imprime un mensaje en la consola
            
            # Verificar cada usuario activo en Redis
            for session_key in session_keys:
                try:
                    # Extraer número de teléfono
                    phone_number = str(session_key).replace("user:", "")
                    
                    # Verificar expiración usando Redis (más eficiente)
                    if self._is_redis_session_expired(phone_number, settings.USER_TIMEOUT_MINUTES):
                        print(f"⚠️  Usuario expirado detectado: {phone_number}")
                        
                        # 1. ENVIAR mensaje proactivo PRIMERO
                        await self.handle_expired_user_redis(phone_number)  #se envia un mensaje proactivo al usuario que su sesion expiró
                        proactive_messages += 1
                        
                        # 2. Eliminar sesión cuando caduca
                        self._delete_expired_user_session(phone_number)
                        expired_count += 1
                        
                        print(f"🗑️ Sesión eliminada de Redis: {phone_number}")
                        
                except Exception as e:
                    print(f"Error procesando usuario {session_key}: {e}")
            
            if proactive_messages > 0:
                print(f"📤 Mensajes proactivos enviados: {proactive_messages}")
            if deleted_count > 0:
                print(f"🗑️ Redis: {deleted_count} sesiones eliminadas")
            elif len(session_keys) == 0:
                print("ℹ️  No hay usuarios activos en Redis")
                
        except Exception as e:
            print(f"Error en limpieza de sesiones: {e}")
            import traceback
            traceback.print_exc()
    
    def _is_redis_session_expired(self, phone_number: str, timeout_minutes: float = 1.0) -> bool:
        """Verificar si la sesión expiró usando Redis (más eficiente que BD)"""
        try:
            from datetime import datetime, timedelta
            
            # Clave para obtener timestamp de última actividad
            session_key = f"user:{phone_number}"
            
            # Obtener campo last_activity desde la sesión
            last_activity_str = redis_client.hget(session_key, "last_activity")
            
            if not last_activity_str:
                print(f"[DEBUG] ⏰ Redis: No hay registro de actividad para {phone_number}, considerando como NO expirado")
                return False
            
            # Convertir string a datetime (Redis ya devuelve string, no bytes)
            last_activity = datetime.fromisoformat(last_activity_str)
            now = datetime.now()
            
            # Calcular diferencia de tiempo
            time_diff = now - last_activity
            timeout_delta = timedelta(minutes=timeout_minutes)
            
            # Verificar si expiró
            is_expired = time_diff > timeout_delta
            
            print(f"[DEBUG] ⏰ Redis: Usuario {phone_number}")
            print(f"[DEBUG]   Última actividad: {last_activity}")
            print(f"[DEBUG]   Ahora: {now}")
            print(f"[DEBUG]   Diferencia: {time_diff}")
            print(f"[DEBUG]   Límite: {timeout_delta}")
            print(f"[DEBUG]   ¿Expirado?: {is_expired}")
            
            return is_expired
            
        except Exception as e:
            print(f"Error verificando expiración en Redis para {phone_number}: {e}")
            return False
    
    def _delete_expired_user_session(self, phone_number: str) -> None:
        """Eliminar sesión cuando caduca (NO marcar como caducada)"""
        try:
            from app.redis_client import redis_client
            
            # ✅ AHORA: Eliminar completamente la sesión
            redis_client.delete_user_session(phone_number)
            
            print(f"🗑️ Redis: Sesión eliminada para usuario {phone_number} (caducó)")
            
        except Exception as e:
            print(f"Error eliminando sesión para {phone_number}: {e}")
    
    async def handle_expired_user_redis(self, phone_number: str):
        """Manejar usuario expirado usando solo Redis (sin BD)"""
        try:
            from app.whatsapp_client import whatsapp_client
            
            # Enviar mensaje automático de expiración
            print(f"📝 Usuario {phone_number} expirado - enviando mensaje automático")
            whatsapp_client.send_message(
                phone_number,
                "Este chat terminará por falta de actividad, vuélveme a escribir para enviar tus fotos viviendo las emociones de la CONMEBOL Libertadores con Amstel 🍻⚽️📷"
            )
                
        except Exception as e:
            print(f"Error manejando usuario expirado {phone_number}: {e}")
    
    def stop_monitoring(self):
        """Detener monitoreo de timeouts"""
        self.is_running = False
        print("Deteniendo monitor de timeouts...")

# Instancia global
timeout_monitor = TimeoutMonitor()