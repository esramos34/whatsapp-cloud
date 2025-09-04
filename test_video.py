#!/usr/bin/env python3
"""
Script de prueba para verificar la funcionalidad de envío de videos
"""

import os
import sys
sys.path.append('/root/whatsapp-cloud')

from app.whatsapp_client import WhatsAppClient
from app.config import settings

def test_video_upload():
    """Probar la subida y envío de video"""
    print("🎥 Probando funcionalidad de video...")
    
    # Verificar configuración
    if not settings.WHATSAPP_TOKEN or not settings.PHONE_NUMBER_ID:
        print("❌ Error: Configuración de WhatsApp incompleta")
        print(f"Token: {'✅' if settings.WHATSAPP_TOKEN else '❌'}")
        print(f"Phone Number ID: {'✅' if settings.PHONE_NUMBER_ID else '❌'}")
        return False
    
    # Verificar que el video existe
    video_path = "/root/whatsapp-cloud/22_SEPT_BOT_WHATSAPP.mp4"
    if not os.path.exists(video_path):
        print(f"❌ Error: Video no encontrado en {video_path}")
        return False
    
    print(f"✅ Video encontrado: {video_path}")
    print(f"📊 Tamaño: {os.path.getsize(video_path) / (1024*1024):.2f} MB")
    
    # Crear cliente de WhatsApp
    client = WhatsAppClient()
    
    # Probar subida de video
    print("\n📤 Probando subida de video...")
    media_id = client.upload_media(video_path, "video")
    
    if media_id:
        print(f"✅ Video subido exitosamente. Media ID: {media_id}")
        
        # Probar envío usando media_id
        print("\n📱 Probando envío de video...")
        # NOTA: Cambia este número por uno de prueba válido
        test_phone = "1234567890"  # Número de prueba
        
        success = client.send_video_by_id(test_phone, media_id, "¡Prueba de video! 🎥")
        
        if success:
            print("✅ Video enviado exitosamente")
            return True
        else:
            print("❌ Error enviando video")
            return False
    else:
        print("❌ Error subiendo video")
        return False

if __name__ == "__main__":
    print("🚀 Iniciando pruebas de video...")
    success = test_video_upload()
    
    if success:
        print("\n🎉 ¡Todas las pruebas pasaron exitosamente!")
    else:
        print("\n💥 Algunas pruebas fallaron")
        sys.exit(1) 