# WhatsApp Bot - Concurso CONMEBOL Libertadores 🏆

Bot de WhatsApp para manejo de concurso de la CONMEBOL Libertadores con Amstel, implementando control de actividad con Redis.

## 🚀 Características

- ✅ Control de sesiones de usuario con Redis
- ⏰ Timeout automático de inactividad (5 minutos configurable)
- 🔄 Estados del flujo del concurso
- 📱 Mensajes interactivos con botones
- 📸 Manejo de fotos
- 💾 Persistencia de datos del usuario

## 📋 Flujo del Concurso

1. **Bienvenida** - Usuario acepta participar
2. **Verificación de edad** - Confirma ser mayor de edad
3. **Términos y condiciones** - Acepta T&C
4. **Foto** - Envía foto viviendo las emociones
5. **Datos personales** - Completa información
6. **Confirmación** - Participación completada

## 🛠️ Instalación

### Prerequisitos

1. **Python 3.8+**
2. **Redis** 
   ```bash
   # Ubuntu/Debian
   sudo apt install redis-server
   sudo systemctl start redis
   
   # MacOS
   brew install redis
   brew services start redis
   ```

### Configuración

1. **Clonar y configurar el proyecto:**
   ```bash
   cd whatsapp-cloud
   chmod +x start.sh
   ```

2. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   # Editar .env con tus credenciales de WhatsApp Business API
   ```

3. **Ejecutar:**
   ```bash
   ./start.sh
   ```

## ⚙️ Configuración de Variables

Edita el archivo `.env`:

```env
# WhatsApp Business API
VERIFY_TOKEN=tu_verify_token_aqui
WHATSAPP_TOKEN=tu_whatsapp_access_token
PHONE_NUMBER_ID=tu_phone_number_id

# Redis (local)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Configuración del concurso
USER_TIMEOUT_MINUTES=5
```

## 🔧 Control de Actividad con Redis

### Estados de Sesión
- **INICIAL** - Usuario nuevo
- **BIENVENIDA** - Mostrar mensaje de bienvenida
- **VERIFICAR_EDAD** - Confirmar mayoría de edad
- **ACEPTAR_TERMINOS** - Aceptar términos y condiciones
- **SOLICITAR_FOTO** - Pedir foto del usuario
- **SOLICITAR_DATOS** - Pedir datos personales
- **CONFIRMACION** - Proceso completado
- **EXPIRADO** - Sesión expirada por inactividad

### Timeout de Actividad
- Cada mensaje del usuario resetea el timer de 5 minutos
- Si no hay actividad, la sesión expira automáticamente
- El monitor revisa sesiones expiradas cada 30 segundos

### Datos Almacenados en Redis
```json
{
  "state": "solicitar_datos",
  "created_at": "2024-01-15T10:30:00",
  "last_activity": "2024-01-15T10:35:00",
  "data": {
    "foto_enviada": true,
    "datos_personales": "Juan Pérez\n1234567890\nQuito\nAv. Amazonas 123"
  }
}
```

## 📡 Endpoints

- `GET /webhook` - Verificación de WhatsApp webhook
- `POST /webhook` - Recepción de mensajes
- `GET /health` - Estado del servicio y Redis

## 🧪 Testing

Verifica que Redis esté funcionando:
```bash
redis-cli ping
# Respuesta: PONG
```

Verifica el health check:
```bash
curl http://localhost:8000/health
```

## 📱 Configuración en WhatsApp Business

1. Configura el webhook URL: `https://tu-dominio.com/webhook`
2. Usa el `VERIFY_TOKEN` configurado en `.env`
3. Suscríbete a eventos de `messages`

## 🎯 Uso

1. Usuario envía cualquier mensaje al número de WhatsApp
2. Bot inicia el flujo del concurso automáticamente
3. Redis maneja el estado y timeout de cada usuario
4. Si el usuario no responde en 5 minutos, la sesión expira

## 🔍 Logs y Monitoreo

Los logs incluyen:
- Conexión a Redis
- Mensajes entrantes y salientes
- Cambios de estado de usuarios
- Sesiones expiradas
- Errores de procesamiento

## ⚡ Estructura del Proyecto

```
whatsapp-cloud/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app principal
│   ├── config.py            # Configuración
│   ├── webhook.py           # Endpoints de WhatsApp
│   ├── redis_client.py      # Cliente Redis
│   ├── session_manager.py   # Manejo de sesiones
│   ├── flow_handler.py      # Lógica del flujo
│   ├── whatsapp_client.py   # Cliente WhatsApp API
│   └── timeout_monitor.py   # Monitor de timeouts
├── requirements.txt
├── .env.example
├── start.sh
└── README.md
```