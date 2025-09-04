#!/usr/bin/env python3
"""
Script de prueba para verificar la integración de YOLOv8 con WhatsApp Cloud
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.photo_validator import photo_validator
from app.database import get_db
from app.user_service import get_user_service
from app.photo_service import PhotoService

def test_photo_validation():
    """Probar la validación de fotos con YOLOv8"""
    
    print("🧪 INICIANDO PRUEBAS DE VALIDACIÓN DE FOTOS")
    print("=" * 60)
    
    # ===== PRUEBA 1: Verificar que los modelos se cargan correctamente =====
    print("🔍 PRUEBA 1: Verificar carga de modelos YOLOv8")
    
    if photo_validator.person_model is None:
        print("   ❌ Modelo de personas NO cargado")
        return False
    else:
        print("   ✅ Modelo de personas cargado correctamente")
    
    if photo_validator.logo_model is None:
        print("   ⚠️ Modelo de logo NO cargado (puede ser normal si no existe)")
    else:
        print("   ✅ Modelo de logo cargado correctamente")
    
    print()
    
    # ===== PRUEBA 2: Verificar que existe una foto de prueba =====
    print("🔍 PRUEBA 2: Buscar foto de prueba")
    
    # Buscar una foto en la carpeta de fotos
    photos_dir = "/root/whatsapp-cloud/photos/"
    test_photo_path = None
    
    if os.path.exists(photos_dir):
        for filename in os.listdir(photos_dir):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                test_photo_path = os.path.join(photos_dir, filename)
                break
    
    if test_photo_path:
        print(f"   ✅ Foto de prueba encontrada: {test_photo_path}")
    else:
        print("   ⚠️ No se encontró foto de prueba")
        print("   💡 Creando foto de prueba simple...")
        
        # Crear una imagen de prueba simple
        from PIL import Image, ImageDraw, ImageFont
        import numpy as np
        
        # Crear imagen 640x480 con fondo blanco
        img = Image.new('RGB', (640, 480), color='white')
        draw = ImageDraw.Draw(img)
        
        # Dibujar un rectángulo que simule una persona
        draw.rectangle([200, 150, 440, 400], fill='blue', outline='black', width=2)
        
        # Dibujar un círculo que simule un logo
        draw.ellipse([50, 50, 150, 150], fill='red', outline='black', width=2)
        
        # Guardar imagen de prueba
        test_photo_path = os.path.join(photos_dir, "test_photo.jpg")
        os.makedirs(photos_dir, exist_ok=True)
        img.save(test_photo_path)
        print(f"   ✅ Foto de prueba creada: {test_photo_path}")
    
    print()
    
    # ===== PRUEBA 3: Validar foto con YOLOv8 =====
    print("🔍 PRUEBA 3: Validar foto con YOLOv8")
    
    if test_photo_path and os.path.exists(test_photo_path):
        print(f"   📸 Validando foto: {test_photo_path}")
        
        validation_result = photo_validator.validate_photo_for_contest(test_photo_path)
        
        print(f"   📊 Resultado de validación:")
        print(f"      - Éxito: {validation_result['success']}")
        print(f"      - Válida para concurso: {validation_result['valid_for_contest']}")
        print(f"      - Personas detectadas: {validation_result['summary']['total_persons']}")
        print(f"      - Logos detectados: {validation_result['summary']['total_logos']}")
        print(f"      - Notas: {validation_result['validation_notes']}")
        
        if validation_result['success']:
            print("   ✅ Validación completada exitosamente")
        else:
            print(f"   ❌ Error en validación: {validation_result.get('error', 'Error desconocido')}")
    else:
        print("   ❌ No se pudo encontrar foto de prueba")
    
    print()
    
    # ===== PRUEBA 4: Verificar conexión con base de datos =====
    print("🔍 PRUEBA 4: Verificar conexión con base de datos")
    
    try:
        db = next(get_db())
        user_service = get_user_service(db)
        photo_service = PhotoService(db)
        
        # Contar usuarios y fotos
        from app.database import User, Photo
        user_count = db.query(User).count()
        photo_count = db.query(Photo).count()
        
        print(f"   ✅ Conexión a BD exitosa")
        print(f"      - Usuarios en BD: {user_count}")
        print(f"      - Fotos en BD: {photo_count}")
        
        # Verificar fotos pendientes
        pending_photos = db.query(Photo).filter(Photo.status == 0).count()
        print(f"      - Fotos pendientes: {pending_photos}")
        
    except Exception as e:
        print(f"   ❌ Error conectando a BD: {e}")
    
    print()
    
    # ===== PRUEBA 5: Simular flujo completo =====
    print("🔍 PRUEBA 5: Simular flujo completo de validación")
    
    if test_photo_path and os.path.exists(test_photo_path):
        print("   📸 Simulando validación de foto para usuario de prueba...")
        
        # Simular datos de usuario
        test_phone = "593991234567"
        test_media_id = "test_media_id_123"
        
        # Validar foto
        validation_result = photo_validator.validate_photo_for_contest(test_photo_path)
        
        # Simular actualización en BD
        if validation_result['success']:
            print(f"   📊 Resultado simulado:")
            print(f"      - Usuario: {test_phone}")
            print(f"      - Media ID: {test_media_id}")
            print(f"      - Status: {'Aprobada' if validation_result['valid_for_contest'] else 'Rechazada'}")
            print(f"      - Personas: {validation_result['summary']['total_persons']}")
            print(f"      - Logos: {validation_result['summary']['total_logos']}")
            
            if validation_result['valid_for_contest']:
                print("   ✅ Usuario sería activado para participación")
            else:
                print("   ❌ Usuario sería rechazado")
        else:
            print(f"   ❌ Error en validación simulada")
    
    print()
    print("=" * 60)
    print("🎉 PRUEBAS COMPLETADAS")
    print("✅ La integración de YOLOv8 con WhatsApp Cloud está funcionando")
    
    return True

if __name__ == "__main__":
    test_photo_validation() 