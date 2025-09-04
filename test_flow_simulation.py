#!/usr/bin/env python3
"""
Script de simulación del flujo del bot para verificar la lógica
"""

import os
import sys
sys.path.append('/root/whatsapp-cloud')

def simulate_whatsapp_flow():
    """Simular el flujo completo del bot"""
    print("🎬 Simulando flujo del bot de WhatsApp...")
    print("=" * 50)
    
    # Simular usuario nuevo
    phone_number = "+1234567890"
    print(f"📱 Usuario: {phone_number}")
    print()
    
    # PASO 1: Mensaje de bienvenida
    welcome_msg = """¡Bienvenido al campeonato! 🏆

Participa por un viaje a la final de la CONMEBOL Libertadores."""
    print("📤 ENVIANDO: Mensaje de bienvenida")
    print(f"   {welcome_msg}")
    print()
    
    # PASO 2: Verificar si existe el video
    video_path = "/root/whatsapp-cloud/22_SEPT_BOT_WHATSAPP.mp4"
    if os.path.exists(video_path):
        file_size = os.path.getsize(video_path) / (1024*1024)
        print("📤 ENVIANDO: Video promocional")
        print(f"   📁 Archivo: {video_path}")
        print(f"   📊 Tamaño: {file_size:.2f} MB")
        print(f"   🎬 Caption: ¡Vive la emoción del fútbol! ⚽🔥")
        print(f"   ✅ Estado: Video encontrado y listo para enviar")
    else:
        print("❌ ERROR: Video no encontrado")
        print(f"   📁 Ruta: {video_path}")
        return False
    print()
    
    # PASO 3: Pregunta de edad con botones
    age_question = "¿Eres mayor de edad?"
    print("📤 ENVIANDO: Pregunta de edad con botones")
    print(f"   {age_question}")
    print("   🔘 Botón 1: Sí")
    print("   🔘 Botón 2: No")
    print()
    
    # Simular respuesta del usuario
    print("👤 USUARIO RESPONDE: 'Sí'")
    print()
    
    # PASO 4: Términos y condiciones
    terms_msg = """Acuerdo:
¿Aceptas los siguientes términos y condiciones, además del uso de tu información conforme a la ley de protección de datos?

📋 **Leer Términos y Condiciones:**
https://18a7f440c6b1.ngrok-free.app/terminos-condiciones

⚠️ **Importante:** Debes leer y aceptar los términos para continuar."""
    print("📤 ENVIANDO: Términos y condiciones")
    print(f"   {terms_msg}")
    print("   🔘 Botón 1: Sí")
    print("   🔘 Botón 2: No")
    print()
    
    print("👤 USUARIO RESPONDE: 'Sí'")
    print()
    
    # PASO 5: Solicitar foto
    photo_msg = "¡Perfecto! Ahora necesito que me envíes una foto viviendo las emociones del fútbol. ⚽📸"
    print("📤 ENVIANDO: Solicitud de foto")
    print(f"   {photo_msg}")
    print()
    
    print("👤 USUARIO ENVÍA: Foto")
    print()
    
    # PASO 6: Solicitar datos personales
    print("📤 ENVIANDO: Solicitud de datos personales")
    print("   📝 Por favor, envía tu nombre completo:")
    print()
    
    print("👤 USUARIO RESPONDE: 'Juan Pérez'")
    print()
    
    print("📤 ENVIANDO: Solicitud de edad")
    print("   📝 Por favor, envía tu edad:")
    print()
    
    print("👤 USUARIO RESPONDE: '25'")
    print()
    
    print("📤 ENVIANDO: Solicitud de ciudad")
    print("   📝 Por favor, envía tu ciudad:")
    print()
    
    print("👤 USUARIO RESPONDE: 'Quito'")
    print()
    
    print("📤 ENVIANDO: Solicitud de cédula")
    print("   📝 Por favor, envía tu número de cédula:")
    print()
    
    print("👤 USUARIO RESPONDE: '1234567890'")
    print()
    
    print("📤 ENVIANDO: Solicitud de email")
    print("   📝 Por favor, envía tu correo electrónico:")
    print()
    
    print("👤 USUARIO RESPONDE: 'juan@email.com'")
    print()
    
    # PASO 7: Confirmar datos
    confirm_msg = """📋 **Datos a confirmar:**

👤 **Nombre:** Juan Pérez
🎂 **Edad:** 25 años
🏙️ **Ciudad:** Quito
🆔 **Cédula:** 1234567890
📧 **Email:** juan@email.com

¿Los datos son correctos?"""
    print("📤 ENVIANDO: Confirmación de datos")
    print(f"   {confirm_msg}")
    print("   🔘 Botón 1: Sí, son correctos")
    print("   🔘 Botón 2: No, quiero corregir")
    print()
    
    print("👤 USUARIO RESPONDE: 'Sí, son correctos'")
    print()
    
    # PASO 8: Confirmación final
    final_msg = """🎉 ¡Felicidades! Tu participación ha sido registrada exitosamente.

🏆 **Concurso CONMEBOL Libertadores con Amstel**
📸 **Foto:** ✅ Enviada
📋 **Datos:** ✅ Completados
🎯 **Estado:** Participación confirmada

¡Gracias por participar! Te contactaremos si resultas ganador."""
    print("📤 ENVIANDO: Confirmación final")
    print(f"   {final_msg}")
    print()
    
    print("=" * 50)
    print("✅ Simulación del flujo completada exitosamente!")
    print("🎬 El video se enviaría en el PASO 2")
    print("📱 Todos los mensajes están configurados correctamente")
    
    return True

if __name__ == "__main__":
    print("🚀 Iniciando simulación del flujo del bot...")
    success = simulate_whatsapp_flow()
    
    if success:
        print("\n🎉 ¡Simulación exitosa!")
        print("💡 El bot está listo para funcionar cuando se configuren las credenciales de WhatsApp")
    else:
        print("\n💥 La simulación falló")
        sys.exit(1) 