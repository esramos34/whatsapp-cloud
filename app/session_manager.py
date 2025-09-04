# app/session_manager.py
import json
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum
from app.redis_client import redis_client
from app.config import settings

class FlowState(Enum):
    """Estados del flujo del concurso"""
    INICIAL = "inicial"
    BIENVENIDA = "bienvenida"
    VERIFICAR_EDAD = "verificar_edad"
    ACEPTAR_TERMINOS = "aceptar_terminos"
    SOLICITAR_NOMBRE = "solicitar_nombre"
    SOLICITAR_EDAD = "solicitar_edad"
    SOLICITAR_CIUDAD = "solicitar_ciudad"
    SOLICITAR_CEDULA = "solicitar_cedula"
    SOLICITAR_EMAIL = "solicitar_email"
    REGISTRO_COMPLETO = "registro_completo"
    # Para usuarios ya registrados
    USUARIO_REGISTRADO = "usuario_registrado"
    SOLICITAR_FOTO = "solicitar_foto"
    SOLICITAR_DATOS = "solicitar_datos"
    CONFIRMACION = "confirmacion"
    COMPLETADO = "completado"
    RECHAZADO_MENOR = "rechazado_menor"  # Nuevo estado para menores rechazados
    EXPIRADO = "expirado"

class UserSession:
    def __init__(self, phone_number: str):
        self.phone_number = phone_number
        self.session_key = f"session:{phone_number}"
        self.timeout_key = f"timeout:{phone_number}"
    
    def get_session_data(self) -> Dict[str, Any]:
        """Obtener datos de la sesión del usuario"""
        data = redis_client.redis.get(self.session_key)
        if data:
            return json.loads(data)
        
        # Usuario nuevo - crear sesión inicial y establecer timeout
        session_data = {
            "state": FlowState.INICIAL.value,
            "created_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "data": {}
        }
        
        # Establecer timeout inicial para usuario nuevo
        self.reset_activity_timeout()
        
        return session_data
    
    def update_session(self, updates: Dict[str, Any]) -> None:
        """Actualizar datos de la sesión"""
        session_data = self.get_session_data()
        session_data.update(updates)
        session_data["last_activity"] = datetime.now().isoformat()
        
        # Guardar en Redis con TTL de 1 hora
        redis_client.redis.setex(
            self.session_key,
            3600,  # 1 hora
            json.dumps(session_data)
        )
        
        # Resetear timeout de actividad
        self.reset_activity_timeout()
    
    def set_state(self, state: FlowState) -> None:
        """Cambiar el estado del flujo"""
        self.update_session({"state": state.value})
    
    def get_state(self) -> FlowState:
        """Obtener el estado actual del flujo"""
        session_data = self.get_session_data()
        state_value = session_data.get("state", FlowState.INICIAL.value)
        return FlowState(state_value)
    
    def save_user_data(self, key: str, value: Any) -> None:
        """Guardar datos del usuario"""
        session_data = self.get_session_data()
        if "data" not in session_data:
            session_data["data"] = {}
        session_data["data"][key] = value
        self.update_session(session_data)
    
    def get_user_data(self, key: str) -> Any:
        """Obtener datos específicos del usuario"""
        session_data = self.get_session_data()
        return session_data.get("data", {}).get(key)
    
    def reset_activity_timeout(self) -> None:
        """Resetear el timeout de actividad"""
        timeout_seconds = settings.USER_TIMEOUT_MINUTES * 60
        redis_client.redis.setex(
            self.timeout_key,
            timeout_seconds,
            "active"
        )
    
    def is_session_expired(self) -> bool:
        """Verificar si la sesión ha expirado por inactividad"""
        # Si no existe el timeout key, verificar si hay una sesión existente
        if not redis_client.redis.exists(self.timeout_key):
            # Si tampoco existe la sesión, es un usuario nuevo (no expirado)
            if not redis_client.redis.exists(self.session_key):
                return False
            # Si existe sesión pero no timeout, está expirado
            return True
        return False
    
    def expire_session(self) -> None:
        """Marcar sesión como expirada"""
        self.set_state(FlowState.EXPIRADO)
        redis_client.redis.delete(self.timeout_key)
    
    def delete_session(self) -> None:
        """Eliminar completamente la sesión"""
        redis_client.redis.delete(self.session_key)
        redis_client.redis.delete(self.timeout_key)

class SessionManager:
    @staticmethod
    def get_user_session(phone_number: str) -> UserSession:
        """Obtener o crear sesión de usuario"""
        return UserSession(phone_number)
    
    @staticmethod
    def check_and_handle_expired_sessions():
        """Método para verificar sesiones expiradas (para ejecutar periódicamente)"""
        # Buscar todas las claves de sesión
        session_keys = redis_client.redis.keys("session:*")
        
        for session_key in session_keys:
            phone_number = session_key.split(":", 1)[1]
            session = UserSession(phone_number)
            
            if session.is_session_expired():
                current_state = session.get_state()
                if current_state not in [FlowState.COMPLETADO, FlowState.EXPIRADO]:
                    session.expire_session()
                    print(f"Sesión expirada para usuario {phone_number}")

# Instancia global
session_manager = SessionManager()