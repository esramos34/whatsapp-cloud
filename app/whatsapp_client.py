# app/whatsapp_client.py
import requests
import json
import os
from typing import Dict, Any, Optional
from app.config import settings

class WhatsAppClient:
    def __init__(self):
        self.graph_url = settings.GRAPH_URL
        self.phone_number_id = settings.PHONE_NUMBER_ID
        self.token = settings.WHATSAPP_TOKEN
    
    def upload_media(self, file_path: str, media_type: str = "video") -> Optional[str]:
        """Subir archivo multimedia a WhatsApp Media API y retornar el media_id"""
        if not self.token:
            print("Error: WhatsApp token no configurado")
            return None
            
        url = f"{self.graph_url}/{self.phone_number_id}/media"
        headers = {
            "Authorization": f"Bearer {self.token}"
            # NO incluir Content-Type, se establece automáticamente para multipart
        }
        
        # Determinar el tipo MIME correcto
        mime_types = {
            "video": "video/mp4",
            "image": "image/jpeg",
            "audio": "audio/mp3",
            "document": "application/pdf"
        }
        
        content_type = mime_types.get(media_type, "video/mp4")
        
        # Preparar el multipart/form-data correctamente
        try:
            with open(file_path, 'rb') as file:
                files = {
                    'file': (os.path.basename(file_path), file, content_type)
                }
                
                data = {
                    'messaging_product': 'whatsapp',
                    'type': content_type
                }
                
                print(f"[DEBUG] 📤 Subiendo archivo multimedia: {file_path}")
                print(f"[DEBUG] 📋 Tipo: {media_type}, MIME: {content_type}")
                print(f"[DEBUG] 📋 Parámetros: messaging_product=whatsapp, type={content_type}")
                
                response = requests.post(url, headers=headers, files=files, data=data)
            print(f"[DEBUG] 📡 Respuesta HTTP: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[DEBUG] ❌ Error en respuesta: {response.text}")
                response.raise_for_status()
                
            response_data = response.json()
            media_id = response_data.get("id")
            
            if media_id:
                print(f"[DEBUG] ✅ Archivo subido exitosamente. Media ID: {media_id}")
                return media_id
            else:
                print(f"[DEBUG] ❌ No se obtuvo media_id de la respuesta")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Error subiendo archivo: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[DEBUG] ❌ Detalles del error: {e.response.text}")
            return None
    
    def send_video(self, to: str, video_path: str, caption: str = "") -> bool:
        """Enviar video usando archivo local"""
        if not self.token or not self.phone_number_id:
            print("Error: WhatsApp token o phone_number_id no configurados")
            return False
        
        # Primero subir el video
        media_id = self.upload_media(video_path, "video")
        if not media_id:
            print(f"Error: No se pudo subir el video: {video_path}")
            return False
        
        # Luego enviar el video usando el media_id
        return self.send_video_by_id(to, media_id, caption)
    
    def send_video_by_id(self, to: str, media_id: str, caption: str = "") -> bool:
        """Enviar video usando media_id (después de subir)"""
        if not self.token or not self.phone_number_id:
            print("Error: WhatsApp token o phone_number_id no configurados")
            return False
            
        url = f"{self.graph_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "video",
            "video": {
                "id": media_id
            }
        }
        
        # Agregar caption si se proporciona
        if caption:
            payload["video"]["caption"] = caption
        
        print(f"[DEBUG] 📤 Enviando video a {to}")
        print(f"[DEBUG] 📋 Media ID: {media_id}")
        print(f"[DEBUG] 📋 Caption: {caption}")
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            print(f"[DEBUG] 📡 Respuesta HTTP: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[DEBUG] ❌ Error en respuesta: {response.text}")
                response.raise_for_status()
                
            print(f"[DEBUG] ✅ Video enviado exitosamente a {to}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"Error enviando video: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[DEBUG] ❌ Detalles del error: {e.response.text}")
            return False
    
    def send_message(self, to: str, message: str) -> bool:
        """Enviar mensaje de texto"""
        if not self.token or not self.phone_number_id:
            print("Error: WhatsApp token o phone_number_id no configurados")
            return False
            
        url = f"{self.graph_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": message}
        }
        
        print(f"[DEBUG] 📤 Enviando mensaje de texto a {to}")
        print(f"[DEBUG] 📋 Payload: {json.dumps(payload, indent=2)}")
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            print(f"[DEBUG] 📡 Respuesta HTTP: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[DEBUG] ❌ Error en respuesta: {response.text}")
                response.raise_for_status()
                
            print(f"[DEBUG] ✅ Mensaje de texto enviado exitosamente a {to}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"Error enviando mensaje: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[DEBUG] ❌ Detalles del error: {e.response.text}")
            return False
    
    def send_interactive_message(self, to: str, body_text: str, buttons: list) -> bool:
        """Enviar mensaje con botones interactivos"""
        if not self.token or not self.phone_number_id:
            print("Error: WhatsApp token o phone_number_id no configurados")
            return False
            
        url = f"{self.graph_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        # Preparar botones (máximo 3)
        button_components = []
        for i, button in enumerate(buttons[:3]):
            button_components.append({
                "type": "reply",
                "reply": {
                    "id": f"btn_{i}_{button['id']}",
                    "title": button['title']
                }
            })
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body_text},
                "action": {
                    "buttons": button_components
                }
            }
        }
        
        print(f"[DEBUG] 📤 Enviando mensaje interactivo a {to}")
        print(f"[DEBUG] 📋 Payload: {json.dumps(payload, indent=2)}")
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            print(f"[DEBUG] 📡 Respuesta HTTP: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[DEBUG] ❌ Error en respuesta: {response.text}")
                response.raise_for_status()
                
            print(f"[DEBUG] ✅ Mensaje interactivo enviado exitosamente a {to}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"Error enviando mensaje interactivo: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[DEBUG] ❌ Detalles del error: {e.response.text}")
            return False

# Instancia global
whatsapp_client = WhatsAppClient()