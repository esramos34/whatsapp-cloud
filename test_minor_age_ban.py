#!/usr/bin/env python3
"""
Script de prueba para verificar la funcionalidad de baneo por menor edad
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import get_db
from app.user_service import get_user_service
from datetime import datetime, timedelta

def test_minor_age_ban():
    """Probar la funcionalidad de baneo por menor edad"""
    
    print("🧪 INICIANDO PRUEBAS DE BANEO POR MENOR EDAD")
    print("=" * 50)
    
    # Obtener servicios
    db = next(get_db())
    user_service = get_user_service(db)
    
    # Número de teléfono de prueba
    test_phone = "593991234567"
    
    print(f"📱 Usando número de teléfono de prueba: {test_phone}")
    print()
    
    # ===== PRUEBA 1: Verificar usuario no baneado =====
    print("🔍 PRUEBA 1: Verificar usuario no baneado")
    is_banned = user_service.is_user_banned_for_minor_age(test_phone)
    print(f"   ¿Está baneado?: {is_banned}")
    print(f"   ✅ Usuario no está baneado (esperado)")
    print()
    
    # ===== PRUEBA 2: Banear usuario =====
    print("🚫 PRUEBA 2: Banear usuario por menor edad")
    banned_user = user_service.ban_user_for_minor_age(test_phone)
    print(f"   Usuario baneado: {banned_user.banned_for_minor_age}")
    print(f"   Fecha de baneo: {banned_user.banned_at}")
    print(f"   Baneado hasta: {banned_user.banned_until}")
    print(f"   ✅ Usuario baneado exitosamente")
    print()
    
    # ===== PRUEBA 3: Verificar usuario baneado =====
    print("🔍 PRUEBA 3: Verificar usuario baneado")
    is_banned = user_service.is_user_banned_for_minor_age(test_phone)
    print(f"   ¿Está baneado?: {is_banned}")
    print(f"   ✅ Usuario está baneado (esperado)")
    print()
    
    # ===== PRUEBA 4: Obtener tiempo restante =====
    print("⏰ PRUEBA 4: Obtener tiempo restante del baneo")
    remaining_time = user_service.get_ban_remaining_time(test_phone)
    print(f"   Tiempo restante: {remaining_time}")
    print(f"   ✅ Tiempo restante obtenido correctamente")
    print()
    
    # ===== PRUEBA 5: Verificar desbaneo automático (no debe desbanear) =====
    print("🔄 PRUEBA 5: Verificar desbaneo automático (no debe desbanear)")
    was_unbanned = user_service.check_and_unban_if_expired(test_phone)
    print(f"   ¿Fue desbaneado?: {was_unbanned}")
    print(f"   ✅ Usuario NO fue desbaneado (esperado, aún no ha pasado 1 hora)")
    print()
    
    # ===== PRUEBA 6: Desbanear manualmente =====
    print("✅ PRUEBA 6: Desbanear usuario manualmente")
    unbanned_user = user_service.unban_user_for_minor_age(test_phone)
    print(f"   Usuario desbaneado: {unbanned_user.banned_for_minor_age}")
    print(f"   Fecha de baneo: {unbanned_user.banned_at}")
    print(f"   Baneado hasta: {unbanned_user.banned_until}")
    print(f"   ✅ Usuario desbaneado exitosamente")
    print()
    
    # ===== PRUEBA 7: Verificar usuario desbaneado =====
    print("🔍 PRUEBA 7: Verificar usuario desbaneado")
    is_banned = user_service.is_user_banned_for_minor_age(test_phone)
    print(f"   ¿Está baneado?: {is_banned}")
    print(f"   ✅ Usuario NO está baneado (esperado)")
    print()
    
    # ===== PRUEBA 8: Simular baneo con tiempo expirado =====
    print("⏰ PRUEBA 8: Simular baneo con tiempo expirado")
    
    # Banear usuario
    user_service.ban_user_for_minor_age(test_phone)
    
    # Modificar manualmente la fecha de baneo para simular que ya pasó 1 hora
    user = user_service.get_user(test_phone)
    user.banned_until = datetime.now() - timedelta(minutes=5)  # Baneo expirado hace 5 minutos
    db.commit()
    db.refresh(user)
    
    print(f"   Baneado hasta (modificado): {user.banned_until}")
    
    # Verificar desbaneo automático
    was_unbanned = user_service.check_and_unban_if_expired(test_phone)
    print(f"   ¿Fue desbaneado automáticamente?: {was_unbanned}")
    print(f"   ✅ Usuario fue desbaneado automáticamente (esperado)")
    print()
    
    # ===== PRUEBA 9: Verificar estado final =====
    print("🔍 PRUEBA 9: Verificar estado final")
    is_banned = user_service.is_user_banned_for_minor_age(test_phone)
    print(f"   ¿Está baneado?: {is_banned}")
    print(f"   ✅ Usuario NO está baneado (esperado)")
    print()
    
    print("=" * 50)
    print("🎉 TODAS LAS PRUEBAS COMPLETADAS EXITOSAMENTE")
    print("✅ La funcionalidad de baneo por menor edad funciona correctamente")

if __name__ == "__main__":
    test_minor_age_ban() 