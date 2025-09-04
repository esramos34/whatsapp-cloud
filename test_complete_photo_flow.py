#!/usr/bin/env python3
"""
Script de prueba para verificar el flujo completo de validación y eliminación de fotos
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.photo_validator import photo_validator
from app.database import get_db, Photo, User
from app.user_service import get_user_service
from app.photo_service import PhotoService
from datetime import datetime

def test_complete_photo_flow():
    """Probar el flujo completo de validación y eliminación de fotos"""
    
    print("🧪 INICIANDO PRUEBAS DE FLUJO COMPLETO DE FOTOS")
    print("=" * 70)
    
    # Obtener servicios
    db = next(get_db())
    user_service = get_user_service(db)
    photo_service = PhotoService(db)
    
    # Datos de prueba
    test_phone = "593991234567"
    test_media_id = "test_media_id_123"
    
    print(f"📱 Usando número de teléfono de prueba: {test_phone}")
    print()
    
    # ===== PRUEBA 1: Verificar estado inicial =====
    print("🔍 PRUEBA 1: Verificar estado inicial")
    
    # Contar fotos antes de la prueba
    photos_before = db.query(Photo).count()
    print(f"   📊 Fotos en BD antes de la prueba: {photos_before}")
    
    # Verificar si existe el usuario de prueba
    test_user = user_service.get_user(test_phone)
    if test_user:
        print(f"   ✅ Usuario de prueba existe: {test_user.phone_number}")
        print(f"   📊 Estado participación: {test_user.ya_participando}")
    else:
        print(f"   ⚠️ Usuario de prueba no existe, se creará automáticamente")
    
    print()
    
    # ===== PRUEBA 2: Crear foto de prueba =====
    print("🔍 PRUEBA 2: Crear foto de prueba")
    
    # Crear una imagen de prueba simple
    from PIL import Image, ImageDraw
    
    # Crear imagen 640x480 con fondo blanco
    img = Image.new('RGB', (640, 480), color='white')
    draw = ImageDraw.Draw(img)
    
    # Solo dibujar un rectángulo (persona) sin logo - esto debería ser rechazada
    draw.rectangle([200, 150, 440, 400], fill='blue', outline='black', width=2)
    
    # Guardar imagen de prueba
    photos_dir = "/root/whatsapp-cloud/photos/"
    os.makedirs(photos_dir, exist_ok=True)
    test_photo_path = os.path.join(photos_dir, f"test_photo_{test_phone}.jpg")
    img.save(test_photo_path)
    
    print(f"   ✅ Foto de prueba creada: {test_photo_path}")
    print(f"   📸 Contenido: Solo persona (sin logo) - debería ser rechazada")
    
    print()
    
    # ===== PRUEBA 3: Simular verificación de duplicados =====
    print("🔍 PRUEBA 3: Verificar duplicados")
    
    # Calcular hash de la foto
    file_hash = photo_service.calculate_file_hash(test_photo_path)
    print(f"   🔐 Hash de la foto: {file_hash[:16]}...")
    
    # Verificar si es duplicada
    is_duplicate = photo_service.is_duplicate_photo_by_hash(file_hash)
    print(f"   📊 ¿Es duplicada?: {is_duplicate}")
    
    if is_duplicate:
        print("   ❌ Foto duplicada - no se procesaría")
        return False
    else:
        print("   ✅ Foto no es duplicada - continuar con validación")
    
    print()
    
    # ===== PRUEBA 4: Simular guardado en BD =====
    print("🔍 PRUEBA 4: Simular guardado en BD")
    
    # Crear registro de foto en BD
    photo_record = Photo(
        phone_number=test_phone,
        whatsapp_media_id=test_media_id,
        file_path=test_photo_path,
        file_hash=file_hash,
        file_size=os.path.getsize(test_photo_path),
        mime_type="image/jpeg",
        status=0  # Pendiente
    )
    
    db.add(photo_record)
    db.commit()
    db.refresh(photo_record)
    
    print(f"   ✅ Foto guardada en BD con ID: {photo_record.id}")
    print(f"   📊 Status inicial: {photo_record.status}")
    
    # Contar fotos después del guardado
    photos_after_save = db.query(Photo).count()
    print(f"   📊 Fotos en BD después del guardado: {photos_after_save}")
    
    print()
    
    # ===== PRUEBA 5: Validar con YOLOv8 =====
    print("🔍 PRUEBA 5: Validar con YOLOv8")
    
    validation_result = photo_validator.validate_photo_for_contest(test_photo_path)
    
    print(f"   📊 Resultado de validación:")
    print(f"      - Éxito: {validation_result['success']}")
    print(f"      - Válida para concurso: {validation_result['valid_for_contest']}")
    print(f"      - Personas detectadas: {validation_result['summary']['total_persons']}")
    print(f"      - Logos detectados: {validation_result['summary']['total_logos']}")
    print(f"      - Notas: {validation_result['validation_notes']}")
    
    print()
    
    # ===== PRUEBA 6: Simular eliminación si no es válida =====
    print("🔍 PRUEBA 6: Simular eliminación si no es válida")
    
    if not validation_result['valid_for_contest']:
        print("   🗑️ Foto no válida - procediendo a eliminar...")
        
        # Eliminar registro de BD
        try:
            db.delete(photo_record)
            db.commit()
            print("   ✅ Registro eliminado de BD")
        except Exception as e:
            print(f"   ❌ Error eliminando registro: {e}")
            db.rollback()
        
        # Eliminar archivo físico
        try:
            if os.path.exists(test_photo_path):
                os.remove(test_photo_path)
                print("   ✅ Archivo físico eliminado")
            else:
                print("   ⚠️ Archivo físico ya no existe")
        except Exception as e:
            print(f"   ❌ Error eliminando archivo: {e}")
        
        # Verificar eliminación
        photos_after_delete = db.query(Photo).count()
        print(f"   📊 Fotos en BD después de eliminar: {photos_after_delete}")
        
        if photos_after_delete == photos_before:
            print("   ✅ Eliminación exitosa - BD vuelve al estado inicial")
        else:
            print("   ❌ Error en eliminación - BD no volvió al estado inicial")
        
        # Verificar que el archivo no existe
        if not os.path.exists(test_photo_path):
            print("   ✅ Archivo físico eliminado correctamente")
        else:
            print("   ❌ Archivo físico aún existe")
            
    else:
        print("   ✅ Foto válida - no se elimina")
    
    print()
    
    # ===== PRUEBA 7: Verificar estado final =====
    print("🔍 PRUEBA 7: Verificar estado final")
    
    # Contar fotos finales
    photos_final = db.query(Photo).count()
    print(f"   📊 Fotos en BD al final: {photos_final}")
    
    # Verificar que el usuario no cambió su estado de participación
    final_user = user_service.get_user(test_phone)
    if final_user:
        print(f"   📊 Estado participación final: {final_user.ya_participando}")
    
    print()
    print("=" * 70)
    print("🎉 PRUEBAS COMPLETADAS")
    
    if not validation_result['valid_for_contest'] and photos_final == photos_before:
        print("✅ Flujo de eliminación funciona correctamente")
        return True
    else:
        print("❌ Error en el flujo de eliminación")
        return False

if __name__ == "__main__":
    test_complete_photo_flow() 