# app/flow_handler.py
# Manejador simple de flujo - solo para recibir mensajes

from app.whatsapp_client import whatsapp_client
from app.redis_client import redis_client
from app.user_service import get_user_service, UserService
from app.photo_service import PhotoService
from app.photo_validator import photo_validator
from app.database import get_db
import os
import re
import hashlib
from datetime import datetime

class FlowHandler:
    def __init__(self):
        pass
    
    def process_message(self, phone_number: str, message_text: str, message_type: str = "text", media_id: str = None) -> None:
        """Procesar mensaje del usuario - solo recibir por ahora"""
        print(f"[DEBUG] 🚀 Mensaje recibido de {phone_number}: '{message_text}' ({message_type})")

        # Obtener servicios
        db = next(get_db())  # ✅ Obtener conexión
        user_service = get_user_service(db)  # ✅ Pasar conexión(bd)
        
        # ===== VERIFICAR SI EL USUARIO ESTÁ BANEADO POR MENOR EDAD =====
        if user_service.is_user_banned_for_minor_age(phone_number):
            print(f"[DEBUG] 🚫 Usuario {phone_number} está baneado por menor edad")
            
            # Obtener tiempo restante del baneo
            remaining_time = user_service.get_ban_remaining_time(phone_number)
            
            # Enviar mensaje de baneo activo
            ban_active_msg = f"""**ACCESO BLOQUEADO POR MENOR EDAD**

⏰ Tiempo restante: {remaining_time}

Debes esperar el tiempo completo antes de volver a participar.

💡 Para volver a participar: Escribe cualquier mensaje después de que termine el tiempo de espera.

🔄 Si te equivocaste: No te preocupes, después de {remaining_time} podrás volver a intentar.

¡Gracias por tu paciencia! 🍺"""
            
            whatsapp_client.send_message(phone_number, ban_active_msg)
            return
        
        # ===== VERIFICAR SI EL BANEO EXPIRÓ Y DESBANEAR =====
        if user_service.check_and_unban_if_expired(phone_number):
            print(f"[DEBUG] ✅ Usuario {phone_number} desbaneado automáticamente")
            
            # Enviar mensaje de bienvenida de vuelta
            welcome_back_msg = """✅ **¡BIENVENIDO DE VUELTA!**

🎉 **Tu tiempo de espera por menor edad ha terminado.**

🏆 **¡Ahora puedes participar en el concurso CONMEBOL LIBERTADORES con Amstel!**

📱 **Para comenzar:** Escribe cualquier mensaje para iniciar el proceso de registro.

¡Disfruta del concurso! 🍺"""
            
            whatsapp_client.send_message(phone_number, welcome_back_msg)
            
            # Continuar con el flujo normal
            pass
        
        # Por ahora solo confirmar que se recibió el mensaje
        response_msg = f"✅ **Mensaje recibido:** {message_text}\n\n📱 **Tipo:** {message_type}\n👤 **Usuario:** {phone_number}"
        print(response_msg)
        #Confirmar si existe el usuario en redis
        print(f"el numero de telefono es: {phone_number}")
        redis_state = redis_client.get_user_state(phone_number)
        redis_active = redis_client.is_user_session_active(phone_number)

        print(f"[DEBUG] 🔍 Redis: Estado='{redis_state}', Activo={redis_active}")
        
        #Si existe aplicar logica para un usario redis existente
        if redis_state:
            print(f"[DEBUG] Usuario en redis si existe")
            #aplicar logica para un usuario redis existente
            #verificar si no caduco la activdad de redis
            session_expired = redis_client.hget(f"user:{phone_number}", "session_expired")
            print(f"[DEBUG] 🔍 Redis: Session Expired={session_expired}")
            redis_client.debug_user_session(phone_number)
            
            # 🚀 CONTROL ESPECIAL: Si usuario está en estado validate_foto en BD y envía foto
            user_state_bd = user_service.get_user_state(phone_number)
            if user_state_bd == "validate_foto" and message_type == "image":
                print(f"[DEBUG] 🎯 Usuario en estado 'validate_foto' en BD - Procesando foto directamente")
                self.validate_foto(phone_number, message_text, user_service, message_type, media_id)
                return
            
            self.control_flow(phone_number, message_text, message_type, media_id, user_service)
                
        else:
            print(f"[DEBUG] Usuario en redis no existe")
            #Si no existe se aplica otra logica
            #Verificar si existe el usuario en bd
            user_exists = user_service.get_user(phone_number) is not None
            print(f"[DEBUG] 🔍 Usuario {phone_number}: Existe en BD={user_exists}")
            if user_exists:
                #Si existe en bd, aplicar logica para un usuario bd existente
               
                #verificar el estados en bd
                user_state_bd = user_service.get_user_state(phone_number)
                print(f"[DEBUG] 🔍 Estado en BD: {user_state_bd}")
                print(f"[DEBUG] 🔍 Tipo de mensaje: {message_type}")
                if user_state_bd == "validate_foto" and message_type == "image" :
                    print(f"[DEBUG] 🎯 Usuario en estado 'validate_foto' en BD - Procesando foto directamente")
                    self.validate_foto(phone_number, message_text, user_service, message_type, media_id)
                    return
                if user_state_bd in ["inicial", "inicial_confirmacion_mayor_edad", "terminos_y_condicones","aceptar_terminos"]:
                    #actualizar estado en redis y bd a estado inicial
                     # Recrear el redis 
                    redis_client.create_user_session(phone_number, "inicial")
                    # update_user_session_active no existe, usar update_user_activity
                    user_service.update_user_state(phone_number, "inicial")
                    # user_service no tiene update_last_activity, solo actualizar en Redis
                    #aplicar logica para un usuario redis existente
                    self.control_flow(phone_number, message_text, message_type, media_id, user_service)
                elif user_state_bd in ["solicitar_nombre", "solicitar_cedula", "solicitar_cuidad", "solicitar_correo",
                "confirmar_datos","validar_nombre","validate_cedula","validate_cuidad","validate_correo",
                "validate_confirmar_datos","solicitar_edad","validate_edad"]:
                    redis_client.update_user_state(phone_number, "validar_nombre")
                    redis_client.update_user_activity(phone_number, active=True)
                    user_service.update_user_state(phone_number, "validar_nombre")
                    self.send_solicitud_nombre(phone_number)
                else:
                    print("se valida la foto del usuario")
                    redis_client.create_user_session(phone_number, "validate_foto")
                    # update_user_session_active no existe, usar update_user_activity
                    user_service.update_user_state(phone_number, "validate_foto")
                    self.solicitar_foto(phone_number)
                    
            else:
                print("no existe en bd")
                #crear el usuario en redis
                redis_client.create_user_session(phone_number,"inicial")
                print(f"[DEBUG] Usuario en redis creado {redis_client.get_user_state(phone_number)}") 
                #Se trata con un usuario nuevo
                redis_client.debug_user_session(phone_number)
                self.control_flow(phone_number, message_text, message_type, media_id, user_service)

    def control_flow(self, phone_number: str, message_text: str, message_type: str = "text", media_id: str = None, user_service: UserService = None) -> None:
        #Ver el estado en redis
        redis_state = redis_client.get_user_state(phone_number)
        redis_active = redis_client.is_user_session_active(phone_number)
        print(f"[DEBUG] 🔍 Redis: Estado='{redis_state}', Activo={redis_active}")

        #aplicar logica para un usuario redis existente
        #Si esta inicial
        if redis_state == "inicial":
            #Enviar bienvenida
            self.send_welcome_sequence(phone_number)
        elif redis_state == "confirmacion_edad":
            self.validate_age_response(phone_number, message_text, user_service)
        elif redis_state == "aceptar_terminos":
            print(f"[DEBUG] 🔍 Redis: Estado='{redis_state}', Activo={redis_active}")
            print("se analiza la respuesta del usuario para aceptar o rechazar los terminos")
            self.send_aceptar_terminos(phone_number, message_text, user_service)
        elif redis_state == "solicitar_nombre":
            print("se solicita el nombre del usuario")
            self.send_solicitud_nombre(phone_number)
        elif redis_state == "validar_nombre":
            print("se valida el nombre del usuario")
            self.validate_nombre(phone_number, message_text, user_service)
        elif redis_state == "solicitar_edad":
            print("se solicita la edad del usuario")
            self.solicitar_edad(phone_number)
        elif redis_state == "validate_edad":
            print("se valida la edad del usuario")
            self.validate_edad(phone_number, message_text, user_service)
        elif redis_state == "solicitar_cedula":
            print("se solicita la cedula del usuario")
            self.send_solicitud_cedula(phone_number)
        elif redis_state == "validate_cedula":
            print("se valida la cedula del usuario")
            self.validate_cedula(phone_number, message_text, user_service)
        elif redis_state == "solicitar_cuidad":
            print("se solicita la cuidad del usuario")
            self.send_solicitud_cuidad(phone_number)
        elif redis_state == "validate_cuidad":
            print("se valida la cuidad del usuario")
            self.validate_cuidad(phone_number, message_text, user_service)
        elif redis_state == "solicitar_correo":
            print("se solicita el correo del usuario")
            self.send_solicitud_correo(phone_number)
        elif redis_state == "validate_correo":
            print("se valida el correo del usuario")
            self.validate_correo(phone_number, message_text, user_service)
        elif redis_state == "confirmar_datos":
            print("se confirma los datos del usuario")
            self.send_confirmar_datos(phone_number, user_service)
        elif redis_state == "validate_confirmar_datos":
            print("se confirma los datos del usuario")
            self.validate_confirmar_datos(phone_number, message_text, user_service)
        elif redis_state == "validate_foto":
            print("se valida la foto del usuario")
            self.validate_foto(phone_number, message_text, user_service, message_type, media_id)

    def send_welcome_sequence(self, phone_number: str) -> None:
        """Enviar secuencia completa de bienvenida: mensaje + video + confirmación de edad"""
        print(f"[DEBUG] 🎬 Enviando secuencia de bienvenida a {phone_number}")
        
        # 🔍 DEBUG: Mostrar estado actual de Redis
        redis_client.debug_user_session(phone_number)
        
        try:
            # PASO 1: Mensaje de bienvenida
            welcome_msg = """¡Bienvenido a participar por un viaje a la final de la CONMEBOL Libertadores y muchos premios más! 🍻"""
            
            print(f"[DEBUG] 📤 Enviando mensaje de bienvenida a {phone_number}")
            whatsapp_client.send_message(phone_number, welcome_msg)
            print(f"[DEBUG] ✅ Mensaje de bienvenida enviado a {phone_number}")
            
            # PASO 2: Video promocional
            video_path = "/root/amstel_bot/whatsapp-cloud/22 SEPT BOT_MEDIUM.mp4"
            
            if os.path.exists(video_path):
                print(f"[DEBUG] 🎥 Enviando video promocional a {phone_number}")
                whatsapp_client.send_video(
                    phone_number,
                    video_path,
                    caption="¡Vive la emoción del fútbol! ⚽🔥"
                )
                print(f"[DEBUG] ✅ Video promocional enviado a {phone_number}")
            else:
                print(f"[DEBUG] ⚠️ Video no encontrado en: {video_path}")
                # Enviar mensaje alternativo si no hay video
                whatsapp_client.send_message(
                    phone_number,
                    "🎥 **Video promocional:** ¡Vive la emoción del fútbol! ⚽🔥"
                )
            
            # PASO 3: Pregunta de confirmación de edad
            age_question = "¿Eres mayor de edad?"
            
            print(f"[DEBUG] 📋 Enviando pregunta de edad a {phone_number}")
            whatsapp_client.send_interactive_message(
                phone_number,
                age_question,
                [
                    {"id": "si", "title": "Sí"},
                    {"id": "no", "title": "No"}
                ]
            )
            print(f"[DEBUG] ✅ Pregunta de edad enviada a {phone_number}")
            
            print(f"[DEBUG] 🎉 Secuencia de bienvenida completada para {phone_number}")

            #Actualizar estado de redis y actividad
            redis_client.update_user_state(phone_number, "confirmacion_edad")
            redis_client.update_user_activity(phone_number, active=True)

            redis_client.debug_user_session(phone_number)


            
        except Exception as e:
            print(f"[DEBUG] ❌ Error enviando secuencia de bienvenida a {phone_number}: {e}")
            # Enviar mensaje de error simple
            error_msg = "Error enviando bienvenida. Por favor, intenta de nuevo."
            whatsapp_client.send_message(phone_number, error_msg)

    def validate_age_response(self, phone_number: str, message_text: str, user_service) -> tuple[bool, str]:
        """
        Validar si la respuesta del usuario es válida para confirmación de edad
        
        Returns:
            tuple[bool, str]: (es_válida, tipo_respuesta)
            - es_válida: True si es respuesta válida, False si no
            - tipo_respuesta: "si", "no", o "invalida"
        """
        response = message_text.lower().strip()
        print("se analiza la respuesta del usuario para confirmar o rechazar la edad")
        # Respuestas válidas para "Sí"
        if "sí" in response or "si" in response or "confirmar" in response:
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "terminos_condiciones")
            redis_client.update_user_activity(phone_number, active=True)
            # user_service no tiene update_last_activity, solo actualizar en Redis
            self.send_terminos_y_condiciones(phone_number)
            return 
        
        # Respuestas válidas para "No" - NUEVA LÓGICA DE BANEO
        elif "no" in response or "rechazar" in response:
            print(f"[DEBUG] 🚫 Usuario {phone_number} indicó ser menor de edad")
            
            # Banear usuario por 1 hora
            user_service.ban_user_for_minor_age(phone_number)
            
            # Enviar mensaje de baneo
            ban_msg = """¡Gracias por participar con Amstel! 🍻"""
            
            whatsapp_client.send_message(phone_number, ban_msg)

            # Limpiar Redis pero mantener usuario en BD con estado de baneo
            redis_client.delete_user_session(phone_number)
            return
        
        # Respuesta no válida
        else:
            respuesta_invalida = "Por favor, selecione uno de los botones de respuesta"
            
            whatsapp_client.send_interactive_message(phone_number, respuesta_invalida
            , [
                    {"id": "si", "title": "Sí"},
                    {"id": "no", "title": "No"}
                ])
            return 

    def send_terminos_y_condiciones(self, phone_number: str) -> None:
        """Enviar términos y condiciones (versión simple)"""
        print(f"[DEBUG] 📋 Enviando términos y condiciones a {phone_number}")
        
        terms_msg = """📋 **TÉRMINOS Y CONDICIONES**

🏆 CONCURSO CONMEBOL LIBERTADORES - AMSTEL

📖 Por favor, lee los términos completos aquí:
🔗 https://seroweconta.com/terminos-condiciones

⚠️ **IMPORTANTE:** Debes aceptar los términos para continuar.

¿Aceptas los términos y condiciones del concurso?"""
        
        # Enviar términos con botones de confirmación
        whatsapp_client.send_interactive_message(
            phone_number,
            terms_msg,
            [
                {"id": "si", "title": "Sí, Acepto"},
                {"id": "no", "title": "No Acepto"}
            ]
        )
        
        print(f"[DEBUG] ✅ Términos y condiciones enviados a {phone_number}")
        #Actualizar estado de redis y actividad
        print(f"[DEBUG] 🔍 Actualizando estado de redis y actividad a {phone_number}")
        redis_client.update_user_state(phone_number, "aceptar_terminos")
        redis_client.update_user_activity(phone_number, active=True)
        redis_client.debug_user_session(phone_number)

    def send_aceptar_terminos(self, phone_number: str, message_text: str, user_service) -> None:
        """Enviar mensaje de aceptación de términos y condiciones"""
        print(f"[DEBUG] 📋 Enviando mensaje de aceptación de términos y condiciones a {phone_number}")

        #analizar la respuesta del usuario
        response = message_text.strip()
        
        if response == "Sí, Acepto":
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validar_nombre")
            redis_client.update_user_activity(phone_number, active=True)
            
            # Verificar si el usuario existe antes de aceptar términos
            existing_user = user_service.get_user(phone_number)
            if existing_user:
                # Solo actualizar términos y condiciones si el usuario existe
                user_service.accept_terms(phone_number)
                user_service.update_user_state(phone_number, "validar_nombre")
                print(f"[DEBUG] ✅ Términos aceptados para usuario existente {phone_number}")
            else:
                print(f"[DEBUG] ⚠️ Usuario {phone_number} no existe en BD - no se pueden aceptar términos")
                # Enviar mensaje de error
                error_msg = "❌ **Error:** Usuario no encontrado en la base de datos.\n\n🔄 **Por favor, inicia el proceso nuevamente.**"
                whatsapp_client.send_message(phone_number, error_msg)
                return
            
            self.send_solicitud_nombre(phone_number)
        elif response == "No Acepto":
            #Eliminar redis y bd
            redis_client.delete_user_session(phone_number)
            user_service.delete_user_completely(phone_number)

            #Enviar mensaje de despedida por no aceptar términos
            goodbye_msg = """¡Gracias por participar con Amstel! 🍻"""

            whatsapp_client.send_message(phone_number, goodbye_msg)

            return
        else:
            #Respuesta no válida
            respuesta_invalida = "Por favor, selecione uno de los botones de respuesta"
            redis_client.update_user_activity(phone_number, active=True)
            print(f"[DEBUG] 🔍 Respuesta no válida: {respuesta_invalida}")
            whatsapp_client.send_message(phone_number, respuesta_invalida)
            self.send_terminos_y_condiciones(phone_number)
            return
    def send_solicitud_nombre(self, phone_number: str) -> None:
        """Enviar solicitud de nombre"""
        print(f"[DEBUG] 📋 Enviando solicitud de nombre a {phone_number}")

        #Enviar solicitud de nombre
        solicitud_nombre = "Por favor, ingresa tus nombres completos"
        whatsapp_client.send_message(phone_number, solicitud_nombre)


    def validate_nombre(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar el nombre del usuario"""
        print(f"[DEBUG] 📋 Validando el nombre del usuario a {phone_number}")

        #Validar el nombre del usuario
        nombre = message_text.strip()
        #verificar que el nombre sea 2 palabras
        if len(nombre.split()) >= 2:
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validate_edad")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_edad")
            user_service.update_user_name(phone_number, nombre)
            self.solicitar_edad(phone_number)
            return
        else:   
            #Enviar mensaje de error
            error_msg = "Por favor, ingresa tus nombres completos debe ser nombre y apellido"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return

    def solicitar_edad(self, phone_number: str) -> None:
        """Enviar solicitud de edad"""
        print(f"[DEBUG] 📋 Enviando solicitud de edad a {phone_number}")
        #Enviar solicitud de edad
        solicitud_edad = "Por favor, ingresa tu edad"
        whatsapp_client.send_message(phone_number, solicitud_edad)
        redis_client.update_user_activity(phone_number, active=True)
        return
    
    def validate_edad(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar la edad del usuario"""
        print(f"[DEBUG] 📋 Validando la edad del usuario a {phone_number}")
        #Validar la edad del usuario
        edad = message_text.strip()
        #verificar que la edad sea un numero
        if edad.isdigit() and 18 <= int(edad) <= 100:
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validate_cedula")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_cedula")
            user_service.update_user_age(phone_number, edad)
            self.send_solicitud_cedula(phone_number)
            return
        else:
            #Enviar mensaje de error
            error_msg = "Por favor, ingresa tu edad debe ser un numero entre 18 y 100"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return

    def send_solicitud_cedula(self, phone_number: str) -> None:
        """Enviar solicitud de cédula"""
        print(f"[DEBUG] 📋 Enviando solicitud de cédula a {phone_number}")
        #Enviar solicitud de cédula
        solicitud_cedula = "Por favor, ingresa tu número de cédula"
        whatsapp_client.send_message(phone_number, solicitud_cedula)
        redis_client.update_user_activity(phone_number, active=True)

        return

    def validate_cedula(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar la cédula del usuario"""
        print(f"[DEBUG] 📋 Validando la cédula del usuario a {phone_number}")
        #Validar la cédula del usuario
        cedula = message_text.strip()
        #verificar que la cédula sea 10 dígitos
        if len(cedula) == 10:
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number,"validate_cuidad")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_cuidad")
            user_service.update_user_cedula(phone_number, cedula)
            self.send_solicitud_cuidad(phone_number)
            return
        else:
            #Enviar mensaje de error
            error_msg = "Por favor, ingresa tu número de cédula debe ser 10 dígitos"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return

    def send_solicitud_cuidad(self, phone_number: str) -> None:
        """Enviar solicitud de ciudad"""
        print(f"[DEBUG] 📋 Enviando solicitud de ciudad a {phone_number}")
        #Enviar solicitud de ciudad
        solicitud_ciudad = "Por favor, ingresa tu ciudad de residencia"
        whatsapp_client.send_message(phone_number, solicitud_ciudad)
        return
    
    def validate_cuidad(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar la ciudad del usuario"""
        print(f"[DEBUG] 📋 Validando la ciudad del usuario a {phone_number}")
        #Validar la ciudad del usuario
        ciudad = message_text.strip()

        if ciudad.lower() == "ecuador":
            #Enviar mensaje de error
            error_msg = "Por favor, debe ingresar una cuidad residencial"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return
        #verificar si la cuidad es de mas de 3 letras
        if len(ciudad) > 3:
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validate_correo")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_correo")
            user_service.update_user_city(phone_number, ciudad)
            self.send_solicitud_correo(phone_number)
            return
        else:
            #Enviar mensaje de error
            error_msg = "Por favor, ingresa tu ciudad de residencia debe ser de mas de 3 letras o 0 para continuar"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return

    def send_solicitud_correo(self, phone_number: str) -> None:
        """Enviar solicitud de correo"""
        print(f"[DEBUG] 📋 Enviando solicitud de correo a {phone_number}")
        #Enviar solicitud de correo
        solicitud_correo = "Por favor, ingresa tu correo electrónico"
        whatsapp_client.send_message(phone_number, solicitud_correo)
        return
    
    def validate_correo(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar el correo del usuario"""
        print(f"[DEBUG] 📋 Validando el correo del usuario a {phone_number}")
        #Validar el correo del usuario
        correo = message_text.strip()
        
        # Verificar si el correo es válido (debe tener @ y .)
        if '@' in correo and '.' in correo and correo.count('@') == 1:
            # Verificar que no empiece ni termine con @ o .
            if not correo.startswith('@') and not correo.endswith('@') and not correo.startswith('.') and not correo.endswith('.'):
                #Actualizar estado en redis
                redis_client.update_user_state(phone_number, "validate_confirmar_datos")
                redis_client.update_user_activity(phone_number, active=True)
                #Actualizar estado en bd
                user_service.update_user_state(phone_number, "validate_confirmar_datos")
                user_service.update_user_email(phone_number, correo)
                self.send_confirmar_datos(phone_number, user_service)
                return
            else:
                error_msg = "❌ **Error:** El correo no puede empezar ni terminar con @ o .\n\n💡 **Ejemplo válido:** usuario@dominio.com"
        else:
            error_msg = "❌ **Error:** El correo debe contener exactamente un @ y un punto (.)\n\n💡 **Ejemplo válido:** usuario@dominio.com"
        
        #Enviar mensaje de error
        whatsapp_client.send_message(phone_number, error_msg)
        redis_client.update_user_activity(phone_number, active=True)
        return
        
    def send_confirmar_datos(self, phone_number: str, user_service) -> None:
        """Enviar mensaje de confirmación de datos"""
        print(f"[DEBUG] 📋 Enviando mensaje de confirmación de datos a {phone_number}")
        
        # Obtener datos del usuario desde la BD
        print(f"[DEBUG] 🔍 Buscando usuario {phone_number} en BD...")
        print(f"[DEBUG] 🔍 user_service: {user_service}")
        print(f"[DEBUG] 🔍 user_service.db: {user_service.db}")
        
        try:
            user = user_service.get_user(phone_number)
            print(f"[DEBUG] 🔍 Usuario encontrado en BD: {user}")
            if user:
                print(f"[DEBUG] 🔍 Usuario tiene datos: nombre={user.full_name}, edad={user.age}, ciudad={user.city}")
        except Exception as e:
            print(f"[DEBUG] ❌ Error obteniendo usuario: {e}")
            user = None
        
        if user and user.full_name:
            # Mostrar datos del usuario
            datos_usuario = f"""📋 **TUS DATOS REGISTRADOS:**
            
👤 Nombre completo: {user.full_name}
🎂 Edad: {user.age} años
🏙️ Ciudad: {user.city}
🆔 Cédula: {user.cedula}
📧 Email: {user.email if user.email else 'No registrado'}

¿Estos datos son correctos?"""
            
            # Enviar datos con botones de confirmación
            whatsapp_client.send_interactive_message(
                phone_number,
                datos_usuario,
                [
                    {"id": "si", "title": "Sí, Correctos"},
                    {"id": "no", "title": "No, Corregir"}
                ]
            )

            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validate_confirmar_datos")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_confirmar_datos")
            return
        else:
            # Si no hay datos, enviar mensaje de error
            error_msg = "❌ **Error:** No se encontraron datos para mostrar.\n\n💬 Por favor, contacta al administrador."
            whatsapp_client.send_message(phone_number, error_msg)
        
        print(f"[DEBUG] ✅ Datos del usuario enviados a {phone_number}")
        return

    def validate_confirmar_datos(self, phone_number: str, message_text: str, user_service) -> None:
        """Validar la confirmación de datos"""
        print(f"[DEBUG] 📋 Validando la confirmación de datos a {phone_number}")
        #Validar la confirmación de datos
        confirmar_datos = message_text.strip()
        #verificar si la confirmación de datos es correcta
        if confirmar_datos == "Sí, Correctos":
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validate_foto")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validate_foto")
            self.solicitar_foto(phone_number)
            return
        elif confirmar_datos == "No, Corregir":
            #Actualizar estado en redis
            redis_client.update_user_state(phone_number, "validar_nombre")
            redis_client.update_user_activity(phone_number, active=True)
            #Actualizar estado en bd
            user_service.update_user_state(phone_number, "validar_nombre")
            self.send_solicitud_nombre(phone_number)
            return
        else:
            #Enviar mensaje de error
            error_msg = "Por favor, selecione uno de los botones de respuesta"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            self.send_confirmar_datos(phone_number, user_service)
            return

    def solicitar_foto(self, phone_number: str) -> None:
        """Solicitar foto"""
        print(f"[DEBUG] 📋 Solicitar foto a {phone_number}")
        #Solicitar foto
        solicitud_foto = "¡Envía tu foto viviendo las emociones de la Libertadores con Amstel! 📸"
        whatsapp_client.send_message(phone_number, solicitud_foto)
        redis_client.update_user_activity(phone_number, active=True)
        return

    def validate_foto(self, phone_number: str, message_text: str, user_service, message_type: str = "text", media_id: str = None) -> None:
        """Validar la foto del usuario"""
        print(f"[DEBUG] 📋 Validando la foto del usuario a {phone_number}")
        print(f"[DEBUG] 📸 Tipo de mensaje: {message_type}, Media ID: {media_id}")
        
        # Verificar si el mensaje es una foto
        if message_type == "image" and media_id:
            print(f"[DEBUG] ✅ Foto recibida correctamente - Media ID: {media_id}")
            
            try:
                # PASO 1: Descargar la foto desde WhatsApp
                print(f"[DEBUG] 📥 Descargando foto para {phone_number}...")
                print(f"[DEBUG] 🔗 Media ID: {media_id}")
                print(f"[DEBUG] 📱 Phone Number: {phone_number}")
                
                photo_info = self._download_whatsapp_photo(phone_number, media_id)
                
                if not photo_info:
                    print(f"[DEBUG] ❌ No se pudo descargar la foto para {phone_number}")
                    error_msg = "❌ **Error:** No se pudo descargar la foto.\n\n📸 **Por favor, envía la foto nuevamente.**"
                    whatsapp_client.send_message(phone_number, error_msg)
                    return
                
                # PASO 2: Generar hash/firma digital
                print(f"[DEBUG] 🔐 Generando hash para la foto...")
                file_hash = self._generate_file_hash(photo_info['file_path'])
                
                if not file_hash:
                    error_msg = "❌ **Error:** No se pudo generar la firma digital de la foto.\n\n📸 **Por favor, envía la foto nuevamente.**"
                    whatsapp_client.send_message(phone_number, error_msg)
                    return
                
                # PASO 2.5: Verificar si la foto ya existe en BD
                print(f"[DEBUG] 🔍 Verificando si la foto ya existe en BD...")
                if self._photo_hash_exists(file_hash):
                    redis_client.update_user_state(phone_number, "validate_foto")
                    redis_client.update_user_activity(phone_number, active=True)
                    error_msg = """❌ **Foto duplicada detectada**

🔐 Esta foto ya fue utilizada anteriormente.
⚠️ No puedes usar fotos que ya han sido subidas.

💡 **Por favor:**
1. Toma una **nueva foto** diferente
2. Asegúrate de que sea **original y única**
3. Envía la nueva foto

🎯 **Recuerda:** Debe ser una foto de ti viviendo las emociones de la Libertadores con Amstel!"""
                    
                    whatsapp_client.send_message(phone_number, error_msg)
                    
                    # Eliminar archivo temporal
                    try:
                        os.remove(photo_info['file_path'])
                        print(f"[DEBUG] 🗑️ Archivo temporal eliminado: {photo_info['file_path']}")
                    except:
                        pass
                    
                    return
                
                # PASO 3: Validar foto con YOLOv8 ANTES de guardar
                print(f"[DEBUG] 🤖 Validando foto con YOLOv8 ANTES de guardar...")
                validation_result = photo_validator.validate_photo_for_contest(photo_info['file_path'])
                
                if not validation_result['success']:
                    print(f"[DEBUG] ❌ Error en validación YOLOv8: {validation_result['error']}")
                    # Continuar sin validación si hay error
                    validation_result = {
                        'valid_for_contest': True,  # Por defecto aprobar si hay error
                        'summary': {'total_persons': 1, 'total_logos': 1},
                        'validation_notes': ['Error en validación automática - aprobada por defecto']
                    }
                
                # PASO 4: Verificar si la foto es válida ANTES de guardar
                print(f"[DEBUG] 📊 Resultado validación: {'VÁLIDA' if validation_result['valid_for_contest'] else 'INVÁLIDA'}")
                print(f"[DEBUG] 👥 Personas detectadas: {validation_result['summary']['total_persons']}")
                print(f"[DEBUG] 🍺 Logos detectados: {validation_result['summary']['total_logos']}")
                
                if not validation_result['valid_for_contest']:
                    # Foto no válida - ELIMINAR ARCHIVO Y NO GUARDAR EN BD
                    print(f"[DEBUG] 🗑️ Foto no válida - eliminando archivo para {phone_number}")
                    redis_client.update_user_state(phone_number, "validate_foto")
                    redis_client.update_user_activity(phone_number, active=True)
                    
                    # Eliminar archivo físico
                    try:
                        if os.path.exists(photo_info['file_path']):
                            os.remove(photo_info['file_path'])
                            print(f"[DEBUG] ✅ Archivo físico eliminado: {photo_info['file_path']}")
                    except Exception as e:
                        print(f"[DEBUG] ❌ Error eliminando archivo físico: {e}")
                    
                    # Enviar mensaje de foto no válida
                    invalid_msg = """❌ La foto debe contener tu rostro y un producto de Amstel para ser válida
💡 *Por favor:*
1. Toma una *nueva foto* que incluya ambos elementos
2. Envía la nueva foto

🎯 *Recuerda:* Debe ser una foto de ti viviendo las emociones de la Libertadores con Amstel!"""
                    
                    whatsapp_client.send_message(phone_number, invalid_msg)
                    return
                
                # PASO 5: Guardar en BD SOLO si es válida
                print(f"[DEBUG] 💾 Guardando foto VÁLIDA en BD...")
                photo_saved = self._save_photo_to_db(phone_number, media_id, photo_info, file_hash, user_service)
                redis_client.update_user_state(phone_number, "validate_foto")
                redis_client.update_user_activity(phone_number, active=True)
                if not photo_saved:
                    error_msg = "❌ **Error:** No se pudo guardar la foto en la base de datos.\n\n📸 **Por favor, intenta nuevamente.**"
                    whatsapp_client.send_message(phone_number, error_msg)
                    return
                
                # PASO 6: Activar participación del usuario
                print(f"[DEBUG] ✅ Foto guardada exitosamente - Activando participación del usuario")
                user_service.update_user(phone_number, {"ya_participando": True})
                print(f"[DEBUG] ✅ Usuario {phone_number} activado para participación")
                
                # PASO 7: Enviar mensaje de éxito para foto aprobada
                success_msg = """✅ **¡FOTO APROBADA!**

Gracias por participar compartiendo las emociones de la CONMEBOL Libertadores con Amstel 🥳⚽️🍺, recuerda que puedes ganar un viaje a la gran final en Lima 🇵🇪, además de premios instantáneos semanales. 🙌

¡Mucha suerte! 🍀"""
                
                # PASO 8: Actualizar estado del usuario
                print(f"[DEBUG] ✅ Foto procesada exitosamente, actualizando estado...")
                redis_client.update_user_state(phone_number, "validate_foto")
                redis_client.update_user_activity(phone_number, active=True)
                user_service.update_user_state(phone_number, "validate_foto")
                
                whatsapp_client.send_message(phone_number, success_msg)
                print(f"[DEBUG] 🎉 Usuario {phone_number} completó su registro exitosamente")
                return
                
            except Exception as e:
                print(f"[DEBUG] ❌ Error procesando foto para {phone_number}: {e}")
                error_msg = f"Error procesando foto:** {str(e)}\n\n📸 **Por favor, intenta nuevamente.**"
                whatsapp_client.send_message(phone_number, error_msg)
                return
            
        elif message_type == "image" and not media_id:
            # Foto sin media_id (error)
            error_msg = "Error: La foto no se pudo procesar correctamente.\n\n📸 **Por favor, envía la foto nuevamente.**"
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return
            
        else:
            # No es una foto
            error_msg = """📸 **Por favor, envía una FOTO**

❌ Lo que enviaste no es una imagen válida.

💡 **Para enviar una foto:**
1. Toca el 📎 (clip)
2. Selecciona 📷 **Cámara** o 🖼️ **Galería**
3. Toma o selecciona tu foto
4. Enviar la foto

🎯 **Recuerda:** Sube una foto donde tú aparezcas y se vea un producto Amstel (lata/botella/vaso). ¡Que se note la pasión por la Libertadores! ⚽️🍻"""
            
            whatsapp_client.send_message(phone_number, error_msg)
            redis_client.update_user_activity(phone_number, active=True)
            return

    def _download_whatsapp_photo(self, phone_number: str, media_id: str) -> dict:
        """Descargar foto real desde WhatsApp usando PhotoService"""
        try:
            import os
            
            print(f"[DEBUG] 📥 Descargando foto real desde WhatsApp para {phone_number}")
            print(f"[DEBUG] 🔗 Media ID: {media_id}")
            
            # Usar PhotoService para descargar la foto real
            print(f"[DEBUG] 🔧 Creando PhotoService...")
            db = next(get_db())
            photo_service = PhotoService(db)
            print(f"[DEBUG] 🔧 PhotoService creado exitosamente")
            
            print(f"[DEBUG] 📥 Llamando download_whatsapp_media...")
            file_path = photo_service.download_whatsapp_media(media_id, phone_number)
            print(f"[DEBUG] 📥 Resultado de download_whatsapp_media: {file_path}")
            
            if not file_path:
                print(f"[DEBUG] ❌ No se pudo descargar la foto desde WhatsApp")
                return None
            
            # Verificar que el archivo existe
            if not os.path.exists(file_path):
                print(f"[DEBUG] ❌ Archivo descargado no existe: {file_path}")
                return None
            
            # Obtener información del archivo
            file_size = os.path.getsize(file_path)
            filename = os.path.basename(file_path)
            mime_type = "image/jpeg"  # PhotoService siempre guarda como JPEG
            
            print(f"[DEBUG] ✅ Foto real descargada: {file_path}")
            print(f"[DEBUG] 📏 Tamaño: {file_size} bytes")
            print(f"[DEBUG] 📁 Nombre: {filename}")
            
            photo_info = {
                'file_path': file_path,
                'filename': filename,
                'file_size': file_size,
                'mime_type': mime_type,
                'media_id': media_id
            }
            
            return photo_info
            
        except Exception as e:
            print(f"[DEBUG] ❌ Error descargando foto real: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _generate_file_hash(self, file_path: str) -> str:
        """Generar hash SHA-256 del archivo"""
        try:
            import hashlib
            import os
            
            print(f"[DEBUG] 🔐 Generando hash para {file_path}")
            
            # Verificar que el archivo existe y tiene contenido
            if not os.path.exists(file_path):
                print(f"[DEBUG] ❌ Archivo no existe: {file_path}")
                return None
            
            file_size = os.path.getsize(file_path)
            print(f"[DEBUG] 📏 Tamaño del archivo: {file_size} bytes")
            
            if file_size == 0:
                print(f"[DEBUG] ❌ Archivo vacío: {file_path}")
                return None
            
            # Generar hash SHA-256
            hash_sha256 = hashlib.sha256()
            
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            
            file_hash = hash_sha256.hexdigest()
            print(f"[DEBUG] ✅ Hash generado: {file_hash}")
            print(f"[DEBUG] 📏 Hash completo: {len(file_hash)} caracteres")
            
            return file_hash
            
        except Exception as e:
            print(f"[DEBUG] ❌ Error generando hash: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _save_photo_to_db(self, phone_number: str, media_id: str, photo_info: dict, file_hash: str, user_service) -> bool:
        """Guardar información de la foto en la base de datos usando PhotoService"""
        try:
            print(f"[DEBUG] 💾 Guardando foto en BD para {phone_number}")
            
            # Usar PhotoService para guardar la foto
            db = next(get_db())
            photo_service = PhotoService(db)
            photo = photo_service.save_photo(phone_number, media_id, photo_info['mime_type'])
            
            if photo:
                print(f"[DEBUG] ✅ Foto guardada en BD con ID: {photo.id}")
                return True
            else:
                print(f"[DEBUG] ❌ No se pudo guardar la foto en BD")
                return False
            
        except Exception as e:
            print(f"[DEBUG] ❌ Error guardando foto en BD: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _photo_hash_exists(self, file_hash: str) -> bool:
        """Verificar si una foto con el mismo hash ya existe en la BD usando PhotoService"""
        try:
            print(f"[DEBUG] 🔍 Verificando hash en BD: {file_hash}")
            print(f"[DEBUG] 📏 Longitud del hash: {len(file_hash)} caracteres")
            
            # Usar PhotoService para verificar duplicados
            db = next(get_db())
            photo_service = PhotoService(db)
            
            # Verificar si la foto es duplicada
            is_duplicate = photo_service.is_duplicate_photo_by_hash(file_hash)
            
            if is_duplicate:
                print(f"[DEBUG] ⚠️ Hash duplicado encontrado en BD")
                return True
            else:
                print(f"[DEBUG] ✅ Hash único - foto no existe en BD")
                return False
                
        except Exception as e:
            print(f"[DEBUG] ❌ Error verificando hash en BD: {e}")
            import traceback
            traceback.print_exc()
            # En caso de error, asumir que la foto es válida para no bloquear al usuario
            return False

    def _debug_clear_photos_db(self):
        """Método de debug para limpiar la BD de fotos (solo para testing)"""
        try:
            from app.database import Photo
            
            print(f"[DEBUG] 🧹 Limpiando BD de fotos para testing...")
            
            # Obtener conexión a BD
            db = next(get_db())
            
            # Contar fotos antes de limpiar
            photos_before = db.query(Photo).count()
            print(f"[DEBUG] 📊 Fotos en BD antes de limpiar: {photos_before}")
            
            # Eliminar todas las fotos
            db.query(Photo).delete()
            db.commit()
            
            # Contar fotos después de limpiar
            photos_after = db.query(Photo).count()
            print(f"[DEBUG] 📊 Fotos en BD después de limpiar: {photos_after}")
            
            # Limpiar carpeta de fotos
            import os
            import glob
            
            photos_dir = "/root/whatsapp-cloud/photos/"
            photo_files = glob.glob(f"{photos_dir}*.jpg")
            
            for photo_file in photo_files:
                try:
                    os.remove(photo_file)
                    print(f"[DEBUG] 🗑️ Archivo eliminado: {photo_file}")
                except Exception as e:
                    print(f"[DEBUG] ⚠️ Error eliminando archivo {photo_file}: {e}")
            
            print(f"[DEBUG] ✅ BD y carpeta de fotos limpiadas para testing")
            
        except Exception as e:
            print(f"[DEBUG] ❌ Error limpiando BD de fotos: {e}")
            import traceback
            traceback.print_exc()


# Instancia global
flow_handler = FlowHandler()