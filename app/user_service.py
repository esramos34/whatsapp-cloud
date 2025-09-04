# app/user_service.py
from sqlalchemy.orm import Session
from app.database import User, get_db
from typing import Optional, Dict, Any

class UserService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_user(self, phone_number: str) -> Optional[User]:
        """Obtener usuario por número de teléfono"""
        return self.db.query(User).filter(User.phone_number == phone_number).first()
    
    def create_user(self, phone_number: str) -> User:
        """Crear nuevo usuario"""
        user = User(phone_number=phone_number, flow_state="inicial")  # Establecer estado inicial por defecto
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def get_or_create_user(self, phone_number: str) -> User:
        """Obtener usuario existente o crear uno nuevo"""
        user = self.get_user(phone_number)
        if not user:
            user = self.create_user(phone_number)
        return user
    
    def update_user(self, phone_number: str, updates: Dict[str, Any]) -> User:
        """Actualizar datos del usuario"""
        user = self.get_or_create_user(phone_number)  # ✅ Crear si no existe
        
        print(f"[DEBUG] 🔧 Actualizando usuario {phone_number}")
        print(f"[DEBUG] 📝 Campos a actualizar: {updates}")
        
        for key, value in updates.items():
            if hasattr(user, key):
                old_value = getattr(user, key)
                setattr(user, key, value)
                print(f"[DEBUG] ✅ Campo '{key}': {old_value} → {value}")
            else:
                print(f"[DEBUG] ⚠️ Campo '{key}' no existe en el modelo User")
        
        try:
            self.db.commit()
            self.db.refresh(user)
            print(f"[DEBUG] ✅ Usuario {phone_number} actualizado exitosamente en BD")
        except Exception as e:
            print(f"[DEBUG] ❌ Error haciendo commit: {e}")
            self.db.rollback()
            raise
        
        return user
    
    def accept_terms(self, phone_number: str) -> User:
        """Marcar términos como aceptados"""
        print(f"[DEBUG] 📋 Aceptando términos para usuario {phone_number}")
        
        try:
            user = self.update_user(phone_number, {"terms_accepted": True})
            
            # Verificar que realmente se actualizó
            if user and user.terms_accepted:
                print(f"[DEBUG] ✅ Términos aceptados exitosamente para {phone_number}")
            else:
                print(f"[DEBUG] ⚠️ Términos NO se actualizaron correctamente para {phone_number}")
            
            return user
            
        except Exception as e:
            print(f"[DEBUG] ❌ Error aceptando términos para {phone_number}: {e}")
            raise
    
    def complete_registration(self, phone_number: str, full_name: str, age: int, 
                             city: str, cedula: str, email: str = None) -> User:
        """Completar registro del usuario"""
        updates = {
            "full_name": full_name,
            "age": age,
            "city": city,
            "cedula": cedula,
            "email": email
        }
        return self.update_user(phone_number, updates)
    
    def mark_participation(self, phone_number: str) -> User:
        """Marcar participación en el concurso"""
        user = self.get_user(phone_number)
        if user:
            user.has_participated = True
            user.participation_count += 1
            self.db.commit()
            self.db.refresh(user)
        return user
    
    def is_user_registered(self, phone_number: str) -> bool:
        """Verificar si el usuario está completamente registrado"""
        user = self.get_user(phone_number)
        if not user:
            return False
        
        return (user.terms_accepted and 
                user.full_name is not None and 
                user.age is not None and 
                user.city is not None and 
                user.cedula is not None)
    
    def can_participate(self, phone_number: str) -> bool:
        """Verificar si el usuario puede participar en el concurso"""
        return self.is_user_registered(phone_number)
    
    def update_user_state(self, phone_number: str, flow_state: str) -> User:
        """Actualizar estado del flujo del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.flow_state = flow_state
        user.last_activity = datetime.now()
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        
        # Si el estado es completado o rechazado, limpiar Redis inmediatamente
        if flow_state in ["completado", "rechazado_menor"]:
            self._clean_redis_session(phone_number)
        
        return user
    
    def update_user_name(self, phone_number: str, full_name: str) -> User:
        """Actualizar nombre completo del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.full_name = full_name
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        print(f"[DEBUG] ✅ Nombre actualizado para {phone_number}: {full_name}")
        return user
    
    def update_user_cedula(self, phone_number: str, cedula: str) -> User:
        """Actualizar cédula del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.cedula = cedula
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        print(f"[DEBUG] ✅ Cédula actualizada para {phone_number}: {cedula}")
        return user
    
    def update_user_city(self, phone_number: str, city: str) -> User:
        """Actualizar ciudad del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.city = city
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        print(f"[DEBUG] ✅ Ciudad actualizada para {phone_number}: {city}")
        return user
    
    def update_user_email(self, phone_number: str, email: str) -> User:
        """Actualizar email del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.email = email
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        print(f"[DEBUG] ✅ Email actualizado para {phone_number}: {email}")
        return user
    
    def update_user_age(self, phone_number: str, age: int) -> User:
        """Actualizar edad del usuario"""
        from datetime import datetime
        
        user = self.get_or_create_user(phone_number)
        user.age = age
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        print(f"[DEBUG] ✅ Edad actualizada para {phone_number}: {age}")
        return user
    
    def _clean_redis_session(self, phone_number: str):
        """Limpiar sesión específica de Redis"""
        try:
            from app.redis_client import redis_client
            redis_client.delete_user_session(phone_number)
        except Exception as e:
            print(f"Error limpiando sesión Redis para {phone_number}: {e}")
    
    def is_session_expired(self, phone_number: str) -> bool:
        """Verificar si la sesión del usuario expiró en la BD"""
        user = self.get_user(phone_number)
        if not user:
            return False
        
        # Si no tiene columna is_session_expired, considerar como no expirado
        if not hasattr(user, 'is_session_expired'):
            return False
        
        return user.is_session_expired
    
    def mark_session_active(self, phone_number: str) -> User:
        """Marcar sesión como activa (no expirada)"""
        from datetime import datetime
        
        user = self.get_user(phone_number)
        if user and hasattr(user, 'is_session_expired'):
            user.is_session_expired = False
            user.last_activity = datetime.now()
            self.db.commit()
            self.db.refresh(user)
        return user
    
    def mark_session_expired(self, phone_number: str) -> User:
        """Marcar sesión como expirada"""
        user = self.get_user(phone_number)
        if user and hasattr(user, 'is_session_expired'):
            user.is_session_expired = True
            self.db.commit()
            self.db.refresh(user)
        return user
        try:
            from app.redis_client import redis_client
            
            session_key = f"session:{phone_number}"
            timeout_key = f"timeout:{phone_number}"
            
            deleted_session = redis_client.delete(session_key)
            deleted_timeout = redis_client.delete(timeout_key)
            
            if deleted_session or deleted_timeout:
                print(f"🧹 Redis limpiado para {phone_number}: {deleted_session + deleted_timeout} claves eliminadas")
                
        except Exception as e:
            print(f"Error limpiando Redis para {phone_number}: {e}")
    
    def get_user_state(self, phone_number: str) -> str:
        """Obtener estado actual del usuario"""
        user = self.get_or_create_user(phone_number)
        return user.flow_state
    
    # Método is_session_expired duplicado eliminado - se usa el de BD
    
    def reactivate_redis_session(self, phone_number: str):
        """Reactivar sesión en Redis cuando usuario vuelve después de expiración"""
        try:
            from app.redis_client import redis_client
            from app.config import settings
            from datetime import datetime
            
            # Crear nueva sesión temporal en Redis
            session_key = f"session:{phone_number}"
            timeout_key = f"timeout:{phone_number}"
            
            # Datos mínimos para sesión temporal
            session_data = {
                "phone_number": phone_number,
                "created_at": str(datetime.now()),
                "reactivated": "true"
            }
            
            # Guardar sesión con timeout MÁS LARGO que el monitor
            # Redis debe durar más para que el monitor detecte expiración
            timeout_seconds = (settings.USER_TIMEOUT_MINUTES * 60) + 30  # +30 segundos extra
            redis_client.hset(session_key, mapping=session_data)
            redis_client.expire(session_key, timeout_seconds)
            redis_client.set(timeout_key, "active", ex=timeout_seconds)
            
            print(f"🔄 Redis reactivado para {phone_number} por {settings.USER_TIMEOUT_MINUTES} minutos")
            
        except Exception as e:
            print(f"Error reactivando Redis para {phone_number}: {e}")
    
    def force_expire_session(self, phone_number: str):
        """Forzar expiración de sesión (para testing)"""
        from datetime import datetime, timedelta
        
        user = self.get_or_create_user(phone_number)
        # Establecer last_activity hace 2 minutos (mayor que timeout de 1 minuto)
        user.last_activity = datetime.now() - timedelta(minutes=2)
        user.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(user)
        
        print(f"🔧 Sesión de {phone_number} forzada a expirar (hace 2 minutos)")
        return user
    
    def check_session_status(self, phone_number: str):
        """Verificar estado detallado de la sesión"""
        from datetime import datetime, timedelta
        from app.config import settings
        
        user = self.db.query(User).filter(User.phone_number == phone_number).first()
        
        if not user:
            print(f"❌ Usuario {phone_number} no existe")
            return None
            
        now = datetime.now()
        timeout_minutes = settings.USER_TIMEOUT_MINUTES
        
        print(f"\\n📊 Estado de sesión para {phone_number}:")
        print(f"  🎯 Estado: {user.flow_state}")
        print(f"  📅 Última actividad: {user.last_activity}")
        print(f"  ⏰ Tiempo actual: {now}")
        
        if user.last_activity:
            time_diff = now - user.last_activity
            timeout_delta = timedelta(minutes=timeout_minutes)
            
            print(f"  ⏱️  Diferencia: {time_diff}")
            print(f"  ⏳ Límite: {timeout_delta}")
            
            is_expired = time_diff > timeout_delta
            print(f"  ❓ ¿Expirado?: {is_expired}")
            
            if is_expired:
                print(f"  🚨 EXPIRADO hace: {time_diff}")
            else:
                remaining = timeout_delta - time_diff
                print(f"  ✅ ACTIVO - Expira en: {remaining}")
        else:
            print(f"  ⚠️  Sin registro de última actividad")
            
        return user
    
    def delete_user_completely(self, phone_number: str) -> bool:
        """Eliminar usuario completamente de la base de datos y Redis"""
        try:
            print(f"[DEBUG] 🗑️ Iniciando eliminación completa para {phone_number}")
            
            # PASO 1: Eliminar de Redis PRIMERO
            try:
                from app.redis_client import redis_client
                redis_client.delete_user_session(phone_number)
                print(f"🧹 Redis: Sesión eliminada para {phone_number}")
            except Exception as e:
                print(f"⚠️ Error eliminando Redis para {phone_number}: {e}")
            
            # PASO 2: Eliminar de la base de datos
            user = self.db.query(User).filter(User.phone_number == phone_number).first()
            
            if user:
                # Eliminar usuario de la base de datos
                self.db.delete(user)
                self.db.commit()
                print(f"🗑️ BD: Usuario {phone_number} eliminado completamente")
                
                # VERIFICAR que realmente se eliminó
                user_check = self.db.query(User).filter(User.phone_number == phone_number).first()
                if user_check:
                    print(f"❌ ERROR: Usuario {phone_number} aún existe en BD después de eliminar")
                    return False
                else:
                    print(f"✅ VERIFICADO: Usuario {phone_number} eliminado correctamente de BD")
            else:
                print(f"⚠️ Usuario {phone_number} no encontrado en BD (ya estaba eliminado)")
            
            return True
            
        except Exception as e:
            print(f"❌ Error eliminando usuario {phone_number}: {e}")
            self.db.rollback()
            return False

    # ===== MÉTODOS PARA CONTROL DE USUARIOS BANEADOS POR MENOR EDAD =====
    
    def ban_user_for_minor_age(self, phone_number: str) -> User:
        """Banear usuario por indicar que es menor de edad"""
        from datetime import datetime, timedelta
        
        print(f"[DEBUG] 🚫 Baneando usuario {phone_number} por menor edad")
        
        user = self.get_or_create_user(phone_number)
        
        # Calcular fecha de baneo (1 hora desde ahora)
        banned_at = datetime.now()
        banned_until = banned_at + timedelta(hours=1)
        
        # Actualizar campos de baneo
        user.banned_for_minor_age = True
        user.banned_at = banned_at
        user.banned_until = banned_until
        user.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(user)
        
        print(f"[DEBUG] ✅ Usuario {phone_number} baneado hasta {banned_until}")
        return user
    
    def is_user_banned_for_minor_age(self, phone_number: str) -> bool:
        """Verificar si el usuario está baneado por menor edad"""
        from datetime import datetime
        
        user = self.get_user(phone_number)
        if not user:
            return False
        
        # Si no está baneado, retornar False
        if not user.banned_for_minor_age:
            return False
        
        # Si está baneado, verificar si ya pasó el tiempo
        now = datetime.now()
        if user.banned_until and now >= user.banned_until:
            # El baneo ya expiró, desbanear automáticamente
            self.unban_user_for_minor_age(phone_number)
            return False
        
        return True
    
    def unban_user_for_minor_age(self, phone_number: str) -> User:
        """Desbanear usuario por menor edad (cuando expira el tiempo)"""
        from datetime import datetime
        
        print(f"[DEBUG] ✅ Desbaneando usuario {phone_number} por menor edad")
        
        user = self.get_user(phone_number)
        if not user:
            return None
        
        # Limpiar campos de baneo
        user.banned_for_minor_age = False
        user.banned_at = None
        user.banned_until = None
        user.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(user)
        
        print(f"[DEBUG] ✅ Usuario {phone_number} desbaneado exitosamente")
        return user
    
    def get_ban_remaining_time(self, phone_number: str) -> str:
        """Obtener tiempo restante del baneo en formato legible"""
        from datetime import datetime
        
        user = self.get_user(phone_number)
        if not user or not user.banned_for_minor_age or not user.banned_until:
            return "0 minutos"
        
        now = datetime.now()
        remaining = user.banned_until - now
        
        if remaining.total_seconds() <= 0:
            return "0 minutos"
        
        # Convertir a minutos
        minutes = int(remaining.total_seconds() / 60)
        return f"{minutes} minutos"
    
    def check_and_unban_if_expired(self, phone_number: str) -> bool:
        """Verificar si el baneo expiró y desbanear automáticamente"""
        from datetime import datetime
        
        user = self.get_user(phone_number)
        if not user or not user.banned_for_minor_age:
            return False
        
        now = datetime.now()
        if user.banned_until and now >= user.banned_until:
            self.unban_user_for_minor_age(phone_number)
            return True
        
        return False


def get_user_service(db: Session = None) -> UserService:
    """Factory para obtener UserService"""
    if db is None:
        db = next(get_db())
    return UserService(db)