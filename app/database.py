# app/database.py
from sqlalchemy import create_engine, Column, String, Boolean, DateTime, Integer, Float, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.config import settings

# Configuración de SQLAlchemy con POOL EXPANDIDO para ALTO TRÁFICO
print("🔧 [DATABASE] Configurando pool de conexiones EXPANDIDO para campeonato...")
engine = create_engine(
    settings.database_url,
    pool_size=200,       # 200 conexiones base (siempre disponibles)
    max_overflow=400,    # 400 conexiones extra en picos de tráfico
    pool_pre_ping=True,  # Verificar conexiones antes de usar
    pool_recycle=1800,   # Reciclar conexiones cada 30 minutos
    pool_timeout=60,     # Timeout de 1 minuto para obtener conexión
    echo=False           # Desactivar logs SQL para mejor rendimiento
)
print(f"✅ [DATABASE] Pool EXPANDIDO configurado: {engine.pool.size()} conexiones base + {engine.pool._max_overflow} overflow")
print(f"🚀 [DATABASE] Capacidad total: {engine.pool.size() + engine.pool._max_overflow} usuarios simultáneos")
print(f"🎯 [DATABASE] Capacidad real estimada: 500-800 usuarios simultáneos")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    phone_number = Column(String, primary_key=True, index=True)
    terms_accepted = Column(Boolean, default=False)
    full_name = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    city = Column(String, nullable=True)
    cedula = Column(String, nullable=True)
    email = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Estado del concurso
    ya_participando = Column(Boolean, default=False)  # Si el usuario ya está participando activamente
    
    # Estado del flujo (persistente en BD)
    flow_state = Column(String, default="inicial")  # Estado actual del proceso
    last_activity = Column(DateTime, default=datetime.now)  # Última actividad para timeout
    
    # Control de sesión (para validación de expiración)
    is_session_expired = Column(Boolean, default=False)  # TRUE = sesión expirada, FALSE = sesión activa
    
    # Campo ganador del concurso
    ganador = Column(Boolean, default=False)  # TRUE = usuario ganador, FALSE = no ganador
    
    # Fecha de asignación del premio (puede ser null si no ha ganado)
    fecha_asignacion = Column(DateTime, nullable=True)  # Fecha cuando se asignó el premio
    
    # Control de usuarios baneados por menor edad
    banned_for_minor_age = Column(Boolean, default=False)  # TRUE = usuario baneado por menor edad
    banned_at = Column(DateTime, nullable=True)  # Fecha y hora cuando fue baneado
    banned_until = Column(DateTime, nullable=True)  # Fecha y hora hasta cuando está baneado (1 hora después)

class Photo(Base):
    __tablename__ = "photos"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    phone_number = Column(String, ForeignKey("users.phone_number"), nullable=False)
    
    # Información de la foto
    whatsapp_media_id = Column(String, nullable=False)  # ID de WhatsApp
    file_path = Column(String, nullable=False)  # Ruta local del archivo
    file_hash = Column(String, nullable=False, unique=True)  # Hash para evitar duplicados
    file_size = Column(Integer, nullable=True)  # Tamaño en bytes
    mime_type = Column(String, nullable=True)  # image/jpeg, image/png, etc.
    
    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.now)
    
    # Relación con User
    # user = relationship("User", back_populates="photos")

def create_tables():
    """Crear todas las tablas en la base de datos"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Obtener sesión de base de datos del pool EXPANDIDO"""
    print(f"🔓 [DATABASE] Abriendo sesión - Pool disponible: {engine.pool.checkedin()} conexiones")
    db = SessionLocal()
    print(f"📊 [DATABASE] Sesión creada - Pool en uso: {engine.pool.checkedout()} conexiones")
    
    try:
        yield db
    finally:
        print(f"🔒 [DATABASE] Cerrando sesión - Pool disponible: {engine.pool.checkedin()} conexiones")
        db.close()
        print(f"✅ [DATABASE] Sesión cerrada - Pool total: {engine.pool.size()} conexiones")

# Función para monitorear el estado del pool EXPANDIDO
def get_pool_status():
    """Obtener estado actual del pool de conexiones EXPANDIDO"""
    total_capacity = engine.pool.size() + engine.pool._max_overflow
    current_usage = engine.pool.checkedout()
    usage_percentage = (current_usage / total_capacity) * 100 if total_capacity > 0 else 0
    
    return {
        "pool_size": engine.pool.size(),
        "max_overflow": engine.pool._max_overflow,
        "total_capacity": total_capacity,
        "checked_in": engine.pool.checkedin(),
        "checked_out": current_usage,
        "usage_percentage": round(usage_percentage, 2),
        "available_connections": engine.pool.checkedin(),
        "status": "🟢 Normal" if usage_percentage < 70 else "🟡 Moderado" if usage_percentage < 85 else "🔴 Alto tráfico"
    }

def print_pool_status():
    """Imprimir estado actual del pool EXPANDIDO"""
    status = get_pool_status()
    print(f"📊 [DATABASE] Estado del Pool EXPANDIDO:")
    print(f"   ├─ Tamaño base: {status['pool_size']}")
    print(f"   ├─ Overflow máximo: {status['max_overflow']}")
    print(f"   ├─ Capacidad total: {status['total_capacity']} usuarios")
    print(f"   ├─ Conexiones disponibles: {status['available_connections']}")
    print(f"   ├─ Conexiones en uso: {status['checked_out']}")
    print(f"   ├─ Uso del pool: {status['usage_percentage']}%")
    print(f"   └─ Estado: {status['status']}")

def get_pool_health_alert():
    """Obtener alerta de salud del pool"""
    status = get_pool_status()
    
    if status['usage_percentage'] >= 90:
        return f"🚨 ALERTA CRÍTICA: Pool al {status['usage_percentage']}% de capacidad!"
    elif status['usage_percentage'] >= 80:
        return f"⚠️ ADVERTENCIA: Pool al {status['usage_percentage']}% de capacidad"
    elif status['usage_percentage'] >= 70:
        return f"🟡 ATENCIÓN: Pool al {status['usage_percentage']}% de capacidad"
    else:
        return f"✅ Pool funcionando normalmente al {status['usage_percentage']}%"