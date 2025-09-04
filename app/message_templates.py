# app/message_templates.py
# Funciones modulares para enviar mensajes al usuario

from app.whatsapp_client import whatsapp_client

class MessageTemplates:
    """Clase con todas las plantillas de mensajes del bot"""
    
    @staticmethod
    def send_welcome_message(phone_number: str):
        """Enviar mensaje de bienvenida"""
        welcome_msg = """¡Bienvenido al campeonato! 🏆

Participa por un viaje a la final de la CONMEBOL Libertadores."""
        whatsapp_client.send_message(phone_number, welcome_msg)
    
    @staticmethod
    def send_video_promotional(phone_number: str):
        """Enviar video promocional"""
        video_path = "/root/whatsapp-cloud/22_SEPT_BOT_WHATSAPP.mp4"
        whatsapp_client.send_video(
            phone_number,
            video_path,
            caption="¡Vive la emoción del fútbol! ⚽🔥"
        )
    
    @staticmethod
    def send_age_question(phone_number: str):
        """Enviar pregunta de edad con botones"""
        age_question = "¿Eres mayor de edad?"
        whatsapp_client.send_interactive_message(
            phone_number,
            age_question,
            [
                {"id": "si", "title": "Sí"},
                {"id": "no", "title": "No"}
            ]
        )
    
    @staticmethod
    def send_terms_and_conditions(phone_number: str):
        """Enviar términos y condiciones con botones"""
        terms_msg = """Acuerdo:
¿Aceptas los siguientes términos y condiciones, además del uso de tu información conforme a la ley de protección de datos?

📋 **Leer Términos y Condiciones:**
https://18a7f440c6b1.ngrok-free.app/terminos-condiciones

⚠️ **Importante:** Debes leer y aceptar los términos para continuar."""
        
        whatsapp_client.send_interactive_message(
            phone_number,
            terms_msg,
            [
                {"id": "si", "title": "Sí"},
                {"id": "no", "title": "No"}
            ]
        )
    
    @staticmethod
    def send_name_request(phone_number: str):
        """Solicitar nombre completo"""
        name_msg = "📝 **Por favor, ingresa tu nombre completo:**"
        whatsapp_client.send_message(phone_number, name_msg)
    
    @staticmethod
    def send_age_request(phone_number: str):
        """Solicitar edad"""
        age_msg = "📅 **¿Cuál es tu edad?**\n\n💡 **Ingresa solo el número de años:**"
        whatsapp_client.send_message(phone_number, age_msg)
    
    @staticmethod
    def send_city_request(phone_number: str):
        """Solicitar ciudad"""
        city_msg = "🏙️ **¿En qué ciudad vives?**\n\n💡 **Ingresa el nombre de tu ciudad:**"
        whatsapp_client.send_message(phone_number, city_msg)
    
    @staticmethod
    def send_cedula_request(phone_number: str):
        """Solicitar cédula"""
        cedula_msg = "🆔 **¿Cuál es tu número de cédula?**\n\n💡 **Ingresa solo los números (sin guiones):**"
        whatsapp_client.send_message(phone_number, cedula_msg)
    
    @staticmethod
    def send_email_request(phone_number: str):
        """Solicitar email"""
        email_msg = "📧 **¿Cuál es tu correo electrónico?**\n\n💡 **Ingresa tu email completo:**"
        whatsapp_client.send_message(phone_number, email_msg)
    
    @staticmethod
    def send_data_confirmation(phone_number: str, user_data: dict):
        """Enviar resumen de datos para confirmación"""
        resumen_msg = f"""🎉 **¡Registro completado exitosamente!**

📋 **Resumen de tus datos:**
👤 **Nombre:** {user_data.get('name', 'N/A')}
📅 **Edad:** {user_data.get('age', 'N/A')} años
🏙️ **Ciudad:** {user_data.get('city', 'N/A')}
🆔 **Cédula:** {user_data.get('cedula', 'N/A')}
📧 **Email:** {user_data.get('email', 'N/A')}

✅ **¿Tus datos están correctos?**

📝 **Si necesitas corregir algo, podemos volver al inicio del registro.**
📸 **Si todo está bien, continuaremos para que envíes tu foto.**"""
        
        whatsapp_client.send_interactive_message(
            phone_number,
            resumen_msg,
            [
                {"id": "confirmar", "title": "✅ Confirmar"},
                {"id": "corregir", "title": "❌ Corregir"}
            ]
        )
    
    @staticmethod
    def send_photo_request(phone_number: str):
        """Solicitar foto del usuario"""
        foto_msg = """📸 **¡Perfecto! Ahora necesitamos tu foto.**

🎯 **Envía una foto donde se vea tu rostro claramente.**

💡 **Tip:** Asegúrate de que la foto esté bien iluminada y se vea tu cara completa.

📱 **Envía tu foto ahora:**"""
        
        whatsapp_client.send_message(phone_number, foto_msg)
    
    @staticmethod
    def send_registration_complete(phone_number: str):
        """Mensaje de registro completo"""
        felicitacion_msg = """🎉 **¡Felicitaciones! Tu participación está completa!**

📸 **Foto recibida y procesada exitosamente!**

🏆 **¡Ya estás participando por el viaje a la final de la CONMEBOL Libertadores!**

✅ **Tu registro está completo.**

🍺 **¡Gracias por participar con Amstel!**

📱 **Te contactaremos si resultas ganador.**"""
        
        whatsapp_client.send_message(phone_number, felicitacion_msg)
    
    @staticmethod
    def send_session_expired(phone_number: str):
        """Mensaje de sesión expirada"""
        expired_msg = """⏰ **Tu sesión expiró por inactividad.**

¡No te preocupes! Continuaremos desde donde te quedaste.

💬 **Envía cualquier mensaje para continuar...**"""
        
        whatsapp_client.send_message(phone_number, expired_msg)
    
    @staticmethod
    def send_goodbye_minor_age(phone_number: str):
        """Mensaje de despedida para menores de edad"""
        goodbye_msg = """¡Gracias por participar con Amstel! 🍺

❌ **No puedes continuar siendo menor de edad.**

💡 **Si cambias de opinión o cumples la mayoría de edad:**
📱 **¡Solo escribe cualquier mensaje para volver a comenzar!**

👋 **¡Hasta pronto!**"""
        
        whatsapp_client.send_message(phone_number, goodbye_msg)
    
    @staticmethod
    def send_goodbye_terms_rejected(phone_number: str):
        """Mensaje de despedida por rechazar términos"""
        goodbye_msg = """¡Gracias por participar con Amstel! 🍺

❌ **No puedes continuar sin aceptar los términos y condiciones.**

💡 **Si cambias de opinión:**
📱 **¡Solo escribe cualquier mensaje para volver a comenzar!**

👋 **¡Hasta pronto!**"""
        
        whatsapp_client.send_message(phone_number, goodbye_msg)
    
    @staticmethod
    def send_error_message(phone_number: str, error_type: str):
        """Enviar mensaje de error según el tipo"""
        error_messages = {
            "name_empty": "❌ **El nombre no puede estar vacío.**\n\n📝 **Por favor, ingresa tu nombre completo:**",
            "age_invalid": "❌ **La edad debe estar entre 18 y 120 años.**\n\n📅 **Por favor, ingresa tu edad correcta:**",
            "age_format": "❌ **Por favor, ingresa solo el número de años.**\n\n📅 **Ejemplo: 25**",
            "city_empty": "❌ **La ciudad no puede estar vacía.**\n\n🏙️ **Por favor, ingresa el nombre de tu ciudad:**",
            "cedula_invalid": "❌ **Por favor, ingresa un número de cédula válido.**\n\n🆔 **Solo números, sin guiones ni espacios:**",
            "email_invalid": "❌ **Por favor, ingresa un email válido.**\n\n📧 **Ejemplo: usuario@dominio.com**",
            "photo_required": "❌ **Por favor, envía una foto.**\n\n📸 **Necesitamos una imagen donde se vea tu rostro claramente.**\n\n💡 **Tip:** Asegúrate de que la foto esté bien iluminada y se vea tu cara completa.\n\n📱 **Envía tu foto ahora:**",
            "text_instead_photo": "❌ **Por favor, envía una foto, no texto.**\n\n📸 **Necesitamos una foto donde se vea tu rostro claramente.**\n\n💡 **Tip:** Asegúrate de que la foto esté bien iluminada y se vea tu cara completa.\n\n📱 **Envía tu foto ahora:**"
        }
        
        message = error_messages.get(error_type, "❌ **Error desconocido. Por favor, intenta de nuevo.**")
        whatsapp_client.send_message(phone_number, message)
    
    @staticmethod
    def send_clarification_message(phone_number: str, clarification_type: str):
        """Enviar mensaje de clarificación según el tipo"""
        clarification_messages = {
            "age_confirmation": "❓ **No entendí tu respuesta.**\n\n✅ **Responde 'Sí' si eres mayor de edad.**\n❌ **Responde 'No' si no lo eres.**\n\n📱 **¿Eres mayor de edad?**",
            "terms_acceptance": "❓ **No entendí tu respuesta.**\n\n✅ **Responde 'Sí' si aceptas los términos.**\n❌ **Responde 'No' si no los aceptas.**\n\n📋 **¿Aceptas los términos y condiciones?**",
            "data_confirmation": "❓ **No entendí tu respuesta.**\n\n✅ **Responde 'Sí' o 'Confirmar' si tus datos están correctos.**\n❌ **Responde 'No' o 'Corregir' si quieres cambiar algo.**\n\n📋 **¿Tus datos están correctos?**"
        }
        
        message = clarification_messages.get(clarification_type, "❓ **No entendí tu respuesta. Por favor, intenta de nuevo.**")
        whatsapp_client.send_message(phone_number, message)

# Instancia global para usar en otros archivos
message_templates = MessageTemplates() 