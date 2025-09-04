# app/redis_client.py
# Este archivo contiene la clase para manejar la conexión y operaciones con Redis
# Redis es una base de datos en memoria que se usa para cache y sesiones temporales

# Importamos la biblioteca de Redis para Python
import redis
# Importamos json para manejar datos en formato JSON
import json
# Importamos tipos de Python para mejor documentación del código
from typing import Dict, Any, Optional
# Importamos clases para manejar fechas y tiempos
from datetime import datetime, timedelta
# Importamos la configuración de nuestra aplicación
from app.config import settings

# Definimos una clase llamada RedisClient que maneja todas las operaciones con Redis
class RedisClient:
    # El método __init__ se ejecuta cuando creamos una nueva instancia de la clase
    def __init__(self):
        # Creamos una conexión a Redis usando los parámetros de configuración
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,        # Dirección IP o nombre del servidor Redis
            port=settings.REDIS_PORT,        # Puerto donde Redis está escuchando (por defecto 6379)
            db=settings.REDIS_DB,           # Número de base de datos Redis (0-15)
            password=settings.REDIS_PASSWORD, # Contraseña de Redis (si está configurada)
            decode_responses=True            # Convierte automáticamente bytes a strings
        )
    
    # Método para verificar si Redis está funcionando (health check)
    def ping(self) -> bool:
        """Verificar conexión a Redis"""
        try:
            # Enviamos un comando PING a Redis, si responde PONG, está funcionando
            return self.redis.ping()
        except:
            # Si hay algún error, retornamos False
            return False
    
    # Método para buscar claves que coincidan con un patrón (ej: "user:*")
    def keys(self, pattern: str):
        """Obtener claves que coincidan con el patrón"""
        # Retorna una lista de claves que coinciden con el patrón
        return self.redis.keys(pattern)
    
    # Método para eliminar una o más claves de Redis
    def delete(self, *keys):
        """Eliminar una o más claves"""
        # *keys significa que podemos pasar múltiples argumentos
        # Ejemplo: delete("key1", "key2", "key3")
        return self.redis.delete(*keys)
    
    # Método para establecer múltiples campos en un hash de una vez
    def hset(self, name: str, mapping: dict):
        """Establecer hash completo"""
        # Un hash en Redis es como un diccionario con clave-valor
        # Ejemplo: hset("user:123", {"name": "Juan", "age": "25"})
        return self.redis.hset(name, mapping=mapping)
    
    # Método para establecer un solo campo en un hash
    def hset_field(self, name: str, key: str, value: str):
        """Establecer un campo específico en un hash"""
        # Ejemplo: hset_field("user:123", "name", "Juan")
        return self.redis.hset(name, key, value)
    
    # Método para establecer cuándo expira una clave (TTL - Time To Live)
    def expire(self, name: str, time: int):
        """Establecer expiración"""
        # time se mide en segundos
        # Ejemplo: expire("session:123", 3600) - expira en 1 hora
        return self.redis.expire(name, time)
    
    # Método para establecer un valor simple con expiración opcional
    def set(self, name: str, value: str, ex: int = None):
        """Establecer valor con expiración opcional"""
        # ex = None significa que no expira
        # ex = 3600 significa que expira en 1 hora
        return self.redis.set(name, value, ex=ex)
    
    # Método para obtener el valor de un campo específico en un hash
    def hget(self, name: str, key: str):
        """Obtener valor de un campo en un hash"""
        # Ejemplo: hget("user:123", "name") retorna "Juan"
        return self.redis.hget(name, key)
    
    # Método para verificar si una clave existe en Redis
    def exists(self, name: str):
        """Verificar si existe una clave"""
        # Retorna True si existe, False si no existe
        return self.redis.exists(name)
    
    # ===== NUEVOS MÉTODOS PARA MANEJO DE ESTADO DEL USUARIO =====
    
    def create_user_session(self, phone_number: str, state: str, ttl: int = 3600):
        """Crear sesión de usuario con estado y TTL"""
        # Creamos un hash con la información del usuario
        session_data = {
            "state": state,                    # Estado actual del flujo
            "last_activity": str(datetime.now()),  # Última actividad
            "session_expired": str(False),     # Por defecto, sesión activa (convertido a string)
            "created_at": str(datetime.now())      # Cuándo se creó la sesión
        }
        
        # Guardamos en Redis con TTL
        self.hset(f"user:{phone_number}", session_data)
        self.expire(f"user:{phone_number}", ttl)
        
        print(f"[Redis] ✅ Sesión creada para {phone_number} con estado '{state}' (TTL: {ttl}s)")
    
    def get_user_state(self, phone_number: str) -> Optional[str]:
        """Obtener estado actual del usuario desde Redis"""
        try:
            state = self.hget(f"user:{phone_number}", "state")
            return state
        except:
            return None
    
    def update_user_state(self, phone_number: str, new_state: str, active: bool = True):
        """Actualizar estado del usuario en Redis"""
        try:
            self.hset_field(f"user:{phone_number}", "state", new_state)
            self.hset_field(f"user:{phone_number}", "last_activity", str(datetime.now()))
            # Convertir booleano a string para Redis
            self.hset_field(f"user:{phone_number}", "session_expired", str(not active))
            print(f"[Redis] ✅ Estado actualizado para {phone_number}: '{new_state}'")
        except Exception as e:
            print(f"[Redis] ❌ Error actualizando estado para {phone_number}: {e}")
    
    def update_user_activity(self, phone_number: str, active: bool = True):
        """Actualizar timestamp de última actividad y estado activo"""
        try:
            self.hset_field(f"user:{phone_number}", "last_activity", str(datetime.now()))
            # Convertir booleano a string para Redis
            self.hset_field(f"user:{phone_number}", "session_expired", str( not active))
        except Exception as e:
            print(f"[Redis] ❌ Error actualizando actividad para {phone_number}: {e}")
    
    def get_user_session_data(self, phone_number: str) -> Optional[Dict[str, str]]:
        """Obtener todos los datos de la sesión del usuario"""
        try:
            # Obtenemos todos los campos del hash
            session_data = self.redis.hgetall(f"user:{phone_number}")
            return session_data if session_data else None
        except:
            return None
    
    def delete_user_session(self, phone_number: str):
        """Eliminar sesión del usuario de Redis"""
        try:
            key = f"user:{phone_number}"
            print(f"[Redis] 🗑️ Intentando eliminar sesión para {phone_number}")
            print(f"[Redis] 🗑️ Clave a eliminar: {key}")
            
            # Verificar si existe antes de eliminar
            exists_before = self.exists(key)
            print(f"[Redis] 🗑️ ¿Existe antes de eliminar?: {exists_before}")
            
            if exists_before:
                # Eliminar la sesión
                delete_result = self.delete(key)
                print(f"[Redis] 🗑️ Resultado de eliminación: {delete_result}")
                
                # Verificar si realmente se eliminó
                exists_after = self.exists(key)
                print(f"[Redis] 🗑️ ¿Existe después de eliminar?: {exists_after}")
                
                if not exists_after:
                    print(f"[Redis] ✅ Sesión eliminada exitosamente para {phone_number}")
                else:
                    print(f"[Redis] ⚠️ ADVERTENCIA: Sesión aún existe después de eliminar para {phone_number}")
            else:
                print(f"[Redis] ⚠️ Sesión no existía para {phone_number} (ya estaba eliminada)")
                
        except Exception as e:
            print(f"[Redis] ❌ Error eliminando sesión para {phone_number}: {e}")
    
    def is_user_session_active(self, phone_number: str) -> bool:
        """Verificar si la sesión del usuario está activa en Redis"""
        try:
            # Verificar si existe la clave
            key = f"user:{phone_number}"
            if not self.exists(key):
                return False
            
            # Verificar si está marcada como caducada
            session_expired = self.hget(key, "session_expired")
            if session_expired is None:
                return True  # Si no existe el campo, considerar activa
            
            # Retornar True si NO está caducada (comparar con string "true" o "True")
            return str(session_expired).lower() not in ["true", "1", "yes"]
            
        except Exception as e:
            print(f"[Redis] ❌ Error verificando sesión activa para {phone_number}: {e}")
            return False
    
    def get_session_ttl(self, phone_number: str) -> int:
        """Obtener tiempo restante de la sesión en segundos"""
        try:
            ttl = self.redis.ttl(f"user:{phone_number}")
            return ttl if ttl > 0 else 0
        except:
            return 0
    
    def recreate_session_from_bd(self, phone_number: str, bd_state: str, ttl: int = 3600):
        """Recrear sesión Redis desde datos de BD cuando Redis falla"""
        try:
            # Crear sesión con timestamp actual
            session_data = {
                "state": bd_state,
                "last_activity": str(datetime.now()),  # Timestamp actual
                "session_expired": str(False),     # Por defecto, sesión activa (convertido a string)
                "created_at": str(datetime.now())
            }
            
            # Guardar en Redis con TTL
            self.hset(f"user:{phone_number}", session_data)
            self.expire(f"user:{phone_number}", ttl)
            
            print(f"[Redis] 🔄 Sesión recreada desde BD para {phone_number} con estado '{bd_state}'")
            return True
        except Exception as e:
            print(f"[Redis] ❌ Error recreando sesión desde BD para {phone_number}: {e}")
            return False

    def is_session_expired(self, phone_number: str) -> bool:
        """Verificar si la sesión está marcada como caducada (retorna booleano)"""
        try:
            # Obtener valor string desde Redis
            session_expired = self.hget(f"user:{phone_number}", "session_expired")
            
            # Si no existe, considerar como False (activa)
            if session_expired is None:
                return False
            
            # Comparar con string "true" o "True" (caducada) - ambos formatos
            return str(session_expired).lower() in ["true", "1", "yes"]
            
        except Exception as e:
            print(f"[Redis] ❌ Error verificando sesión para {phone_number}: {e}")
            return False

    def debug_user_session(self, phone_number: str) -> None:
        """Mostrar todos los valores de la sesión del usuario para debugging"""
        try:
            key = f"user:{phone_number}"
            
            # Verificar si existe la clave
            if not self.exists(key):
                print(f"[DEBUG] 🔍 Sesión no existe para {phone_number}")
                return
            
            # Obtener todos los campos del hash usando self.redis.hgetall
            session_data = self.redis.hgetall(key)
            
            print(f"[DEBUG] 🔍 Sesión Redis para {phone_number}:")
            print(f"[DEBUG]   Clave: {key}")
            
            if session_data:
                for field, value in session_data.items():
                    print(f"[DEBUG]   {field}: {value}")
            else:
                print(f"[DEBUG]   No hay datos en la sesión")
                
            # También mostrar TTL
            ttl = self.redis.ttl(key)
            print(f"[DEBUG]   TTL: {ttl} segundos")
            
        except Exception as e:
            print(f"[Redis] ❌ Error mostrando sesión para {phone_number}: {e}")

# Creamos una instancia global de RedisClient que se puede usar en toda la aplicación
# Esto es un patrón común llamado "Singleton" - una sola instancia compartida
redis_client = RedisClient()