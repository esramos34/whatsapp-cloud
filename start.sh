#!/bin/bash

# Script para iniciar el bot de WhatsApp

echo "🚀 Iniciando WhatsApp Bot - Concurso CONMEBOL..."

# Verificar si existe el entorno virtual
if [ ! -d "venv" ]; then
    echo "📦 Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
echo "🔧 Activando entorno virtual..."
source venv/bin/activate

# Instalar dependencias
echo "📚 Instalando dependencias..."
pip install -r requirements.txt

# Verificar si Redis está corriendo
echo "🔍 Verificando Redis..."
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis no está corriendo. Por favor instala e inicia Redis:"
    echo "   Ubuntu/Debian: sudo apt install redis-server && sudo systemctl start redis"
    echo "   MacOS: brew install redis && brew services start redis"
    echo "   Windows: Descarga Redis desde https://redis.io/download"
    exit 1
fi

echo "✅ Redis está corriendo"

# Verificar archivo .env
if [ ! -f ".env" ]; then
    echo "⚠️  Archivo .env no encontrado. Copiando .env.example..."
    cp .env.example .env
    echo "📝 Por favor edita el archivo .env con tus credenciales de WhatsApp"
    echo "   VERIFY_TOKEN=tu_verify_token"
    echo "   WHATSAPP_TOKEN=tu_whatsapp_token"
    echo "   PHONE_NUMBER_ID=tu_phone_number_id"
    exit 1
fi

echo "🎯 Iniciando servidor..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload