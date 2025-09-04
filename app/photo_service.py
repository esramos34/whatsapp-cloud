# app/photo_service.py
import os
import hashlib
import requests
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from PIL import Image
from app.database import Photo, get_db
from app.config import settings

class PhotoService:
    def __init__(self, db: Session):
        self.db = db
        self.photos_base_dir = "uploads/photos"
        self.ensure_photos_directory()
    
    def ensure_photos_directory(self):
        """Crear directorio base para fotos si no existe"""
        os.makedirs(self.photos_base_dir, exist_ok=True)
    
    def get_user_photo_directory(self, phone_number: str) -> str:
        """Obtener directorio de fotos para un usuario específico"""
        user_dir = os.path.join(self.photos_base_dir, phone_number)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir
    
    def calculate_file_hash(self, file_path: str) -> str:
        """Calcular hash SHA-256 de un archivo"""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def _calculate_inverted_hash(self, file_path: str) -> str:
        """Calcular hash de la foto invertida verticalmente (sin guardar archivo)"""
        try:
            import tempfile
            
            # Crear archivo temporal para la versión invertida
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                temp_inverted_path = temp_file.name
            
            # Abrir imagen original, invertirla y guardar temporalmente
            with Image.open(file_path) as img:
                # Invertir verticalmente (rotar 180 grados)
                inverted_img = img.rotate(180)
                
                # Asegurar formato RGB
                if inverted_img.mode != 'RGB':
                    inverted_img = inverted_img.convert('RGB')
                
                # Guardar temporalmente
                inverted_img.save(temp_inverted_path, "JPEG", quality=70, optimize=True)
            
            # Calcular hash de la versión invertida
            inverted_hash = self.calculate_file_hash(temp_inverted_path)
            
            # Eliminar archivo temporal
            os.remove(temp_inverted_path)
            
            return inverted_hash
            
        except Exception as e:
            print(f"Error calculando hash invertido: {e}")
            return ""
    
    def is_duplicate_photo(self, file_path: str, phone_number: str = None) -> bool:
        """Verificar duplicados: hash original + hash invertido verticalmente"""
        try:
            # 1. Hash de la foto original
            original_hash = self.calculate_file_hash(file_path)
            
            # 2. Crear versión invertida verticalmente y calcular su hash
            inverted_hash = self._calculate_inverted_hash(file_path)
            
            # 3. Verificar si alguno de los hashes ya existe en la DB
            # Si se proporciona phone_number, verificar solo contra fotos del mismo usuario
            if phone_number:
                existing_original = self.db.query(Photo).filter(
                    Photo.file_hash == original_hash,
                    Photo.phone_number == phone_number
                ).first()
                existing_inverted = self.db.query(Photo).filter(
                    Photo.file_hash == inverted_hash,
                    Photo.phone_number == phone_number
                ).first()
            else:
                # Verificar contra todas las fotos (para casos especiales)
                existing_original = self.db.query(Photo).filter(Photo.file_hash == original_hash).first()
                existing_inverted = self.db.query(Photo).filter(Photo.file_hash == inverted_hash).first()
            
            # Es duplicado si cualquiera de los dos hashes existe
            if existing_original:
                print(f"Foto duplicada detectada (original): {original_hash[:8]}... para usuario {phone_number}")
                return True
            
            if existing_inverted:
                print(f"Foto duplicada detectada (invertida): {inverted_hash[:8]}... para usuario {phone_number}")
                return True
                
            print(f"✅ Foto NO duplicada para usuario {phone_number}")
            return False
            
        except Exception as e:
            print(f"Error verificando duplicados: {e}")
            return False
    
    def download_whatsapp_media(self, media_id: str, phone_number: str) -> Optional[str]:
        """Descargar media de WhatsApp y guardar en formato liviano"""
        try:
            # 1. Obtener URL del media desde WhatsApp API
            headers = {
                "Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"
            }
            
            # Obtener URL del media
            media_url_response = requests.get(
                f"{settings.GRAPH_URL}/{media_id}",
                headers=headers
            )
            
            if media_url_response.status_code != 200:
                print(f"Error obteniendo URL del media: {media_url_response.text}")
                return None
            
            media_data = media_url_response.json()
            download_url = media_data.get("url")
            mime_type = media_data.get("mime_type", "image/jpeg")
            
            if not download_url:
                print("No se encontró URL de descarga")
                return None
            
            # 2. Descargar el archivo
            download_response = requests.get(download_url, headers=headers)
            
            if download_response.status_code != 200:
                print(f"Error descargando media: {download_response.status_code}")
                return None
            
            # 3. Determinar directorio y nombre del archivo
            user_dir = self.get_user_photo_directory(phone_number)
            file_extension = "jpg" if "jpeg" in mime_type else "png"
            temp_filename = f"temp_{media_id}.{file_extension}"
            temp_path = os.path.join(user_dir, temp_filename)
            
            # 4. Guardar archivo temporal
            with open(temp_path, "wb") as f:
                f.write(download_response.content)
            
            # 5. Optimizar imagen (formato liviano)
            optimized_filename = f"{media_id}_optimized.jpg"
            optimized_path = os.path.join(user_dir, optimized_filename)
            
            with Image.open(temp_path) as img:
                # Convertir a RGB si es necesario
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # Redimensionar si es muy grande (máximo 1920x1080)
                max_size = (1920, 1080)
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Guardar optimizada con calidad reducida
                img.save(optimized_path, "JPEG", quality=70, optimize=True)
            
            # 6. Eliminar archivo temporal
            os.remove(temp_path)
            
            return optimized_path
            
        except Exception as e:
            print(f"Error descargando media: {str(e)}")
            return None
    
    def save_photo(self, phone_number: str, media_id: str, mime_type: str = "image/jpeg") -> Optional[Photo]:
        """Guardar foto en base de datos y sistema de archivos"""
        try:
            # 1. Descargar y optimizar foto
            file_path = self.download_whatsapp_media(media_id, phone_number)
            
            if not file_path:
                print("No se pudo descargar la foto")
                return None
            
            # 2. Calcular hash
            file_hash = self.calculate_file_hash(file_path)
            
            # 3. Verificar duplicados (original + invertida)
            if self.is_duplicate_photo(file_path):
                # Eliminar archivo descargado
                os.remove(file_path)
                return None
            
            # 4. Obtener tamaño del archivo
            file_size = os.path.getsize(file_path)
            
            # 5. Crear registro en base de datos
            photo = Photo(
                phone_number=phone_number,
                whatsapp_media_id=media_id,
                file_path=file_path,
                file_hash=file_hash,
                file_size=file_size,
                mime_type=mime_type
            )
            
            self.db.add(photo)
            self.db.commit()
            self.db.refresh(photo)
            
            print(f"Foto guardada exitosamente: {file_path}")
            return photo
            
        except Exception as e:
            self.db.rollback()
            print(f"Error guardando foto: {str(e)}")
            return None
    
    def get_user_photos(self, phone_number: str) -> list[Photo]:
        """Obtener todas las fotos de un usuario"""
        return self.db.query(Photo).filter(Photo.phone_number == phone_number).all()
    
    def get_photo_count(self, phone_number: str) -> int:
        """Obtener cantidad de fotos de un usuario"""
        return self.db.query(Photo).filter(Photo.phone_number == phone_number).count()
    
    def is_duplicate_photo_by_hash(self, file_hash: str) -> bool:
        """Verificar si una foto con el mismo hash ya existe en la BD"""
        try:
            print(f"[DEBUG] 🔍 Verificando hash en BD: {file_hash}")
            
            # Contar total de fotos en BD para contexto
            total_photos = self.db.query(Photo).count()
            print(f"[DEBUG] 📊 Total de fotos en BD: {total_photos}")
            
            # Buscar foto con el mismo hash
            existing_photo = self.db.query(Photo).filter(Photo.file_hash == file_hash).first()
            
            if existing_photo:
                print(f"[DEBUG] ⚠️ Hash duplicado encontrado en BD:")
                print(f"   - Usuario: {existing_photo.phone_number}")
                print(f"   - Archivo: {existing_photo.file_path}")
                print(f"   - Subida: {existing_photo.uploaded_at}")
                print(f"   - Hash: {existing_photo.file_hash}")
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
    
    def get_photo_by_media_id(self, media_id: str) -> Optional[Photo]:
        """Obtener foto por WhatsApp media ID"""
        try:
            print(f"[DEBUG] 🔍 Buscando foto por media ID: {media_id}")
            
            photo = self.db.query(Photo).filter(Photo.whatsapp_media_id == media_id).first()
            
            if photo:
                print(f"[DEBUG] ✅ Foto encontrada:")
                print(f"   - ID: {photo.id}")
                print(f"   - Usuario: {photo.phone_number}")
                print(f"   - Archivo: {photo.file_path}")
                print(f"   - Subida: {photo.uploaded_at}")
                return photo
            else:
                print(f"[DEBUG] ❌ Foto no encontrada para media ID: {media_id}")
                return None
                
        except Exception as e:
            print(f"[DEBUG] ❌ Error buscando foto por media ID: {e}")
            import traceback
            traceback.print_exc()
            return None

def get_photo_service(db: Session = None) -> PhotoService:
    """Factory para obtener PhotoService"""
    if db is None:
        db = next(get_db())
    return PhotoService(db)