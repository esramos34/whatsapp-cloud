#!/usr/bin/env python3
"""
Validador de fotos usando YOLOv8 integrado en WhatsApp Cloud
"""

import os
import sys
import cv2
import numpy as np
from ultralytics import YOLO
from typing import Dict, List, Tuple, Optional
import logging
from datetime import datetime

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PhotoValidator:
    """
    Validador de fotos que usa YOLOv8 para detectar personas y logo de Amstel
    """
    
    def __init__(self):
        """Inicializar el validador"""
        self.logo_model_path = "models/amstel_yolov8n_best_20250904_101047.pt"
        self.person_model_path = "yolov8n.pt"  # Modelo estándar de YOLOv8
        
        # Cargar modelo preentrenado para detección de personas
        logger.info("Cargando modelo YOLOv8 para detección de personas...")
        try:
            self.person_model = YOLO(self.person_model_path)
            logger.info("✅ Modelo de personas cargado exitosamente")
        except Exception as e:
            logger.error(f"❌ Error cargando modelo de personas: {e}")
            # Intentar con weights_only=False para compatibilidad con PyTorch 2.8
            try:
                import torch
                torch.hub.set_dir('.')
                self.person_model = YOLO(self.person_model_path)
                logger.info("✅ Modelo de personas cargado exitosamente (segundo intento)")
            except Exception as e2:
                logger.error(f"❌ Error definitivo cargando modelo de personas: {e2}")
                self.person_model = None
        
        # Cargar modelo personalizado para logo
        if os.path.exists(self.logo_model_path):
            try:
                logger.info(f"Cargando modelo personalizado: {self.logo_model_path}")
                self.logo_model = YOLO(self.logo_model_path)
                logger.info("✅ Modelo de logo cargado exitosamente")
            except Exception as e:
                logger.error(f"❌ Error cargando modelo de logo: {e}")
                # Intentar con configuración alternativa para PyTorch 2.8
                try:
                    import torch
                    torch.hub.set_dir('.')
                    self.logo_model = YOLO(self.logo_model_path)
                    logger.info("✅ Modelo de logo cargado exitosamente (segundo intento)")
                except Exception as e2:
                    logger.error(f"❌ Error definitivo cargando modelo de logo: {e2}")
                    self.logo_model = None
        else:
            logger.warning(f"⚠️ Modelo de logo no encontrado en: {self.logo_model_path}")
            self.logo_model = None
    
    def detect_persons(self, image_path: str, confidence: float = 0.75) -> List[Dict]:
        """
        Detectar personas en una imagen
        
        Args:
            image_path: Ruta de la imagen
            confidence: Umbral de confianza (0.0 - 1.0)
            
        Returns:
            Lista de detecciones de personas
        """
        if self.person_model is None:
            logger.error("Modelo de personas no disponible")
            return []
        
        try:
            # Realizar predicción
            results = self.person_model(image_path, conf=confidence)
            
            person_detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Solo considerar detecciones de personas (clase 0 en COCO)
                        if int(box.cls) == 0:  # 0 = person en COCO dataset
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            conf = float(box.conf[0].cpu().numpy())
                            
                            # Log detallado de confianza de persona
                            conf_percentage = conf * 100
                            logger.info(f"👤 Persona detectada - Confianza: {conf_percentage:.1f}% (Umbral: 70.0%)")
                            
                            person_detections.append({
                                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                                'confidence': conf,
                                'type': 'person'
                            })
            
            logger.info(f"📊 Total personas detectadas: {len(person_detections)} (Umbral: 70.0%)")
            return person_detections
            
        except Exception as e:
            logger.error(f"Error detectando personas: {e}")
            return []
    
    def detect_logo(self, image_path: str, confidence: float = 0.5) -> List[Dict]:
        """
        Detectar logo de Amstel en una imagen
        
        Args:
            image_path: Ruta de la imagen
            confidence: Umbral de confianza (0.0 - 1.0)
            
        Returns:
            Lista de detecciones del logo
        """
        if self.logo_model is None:
            logger.warning("Modelo de logo no disponible")
            return []
        
        try:
            # Realizar predicción
            results = self.logo_model(image_path, conf=confidence)
            
            logo_detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        conf = float(box.conf[0].cpu().numpy())
                        
                        # Log detallado de confianza de logo
                        conf_percentage = conf * 100
                        logger.info(f"🍺 Logo Amstel detectado - Confianza: {conf_percentage:.1f}% (Umbral: 50.0%)")
                        
                        logo_detections.append({
                            'bbox': [int(x1), int(y1), int(x2), int(y2)],
                            'confidence': conf,
                            'type': 'amstel_logo'
                        })
            
            logger.info(f"📊 Total logos detectados: {len(logo_detections)} (Umbral: 50.0%)")
            return logo_detections
            
        except Exception as e:
            logger.error(f"Error detectando logo: {e}")
            return []
    
    def validate_photo_for_contest(self, image_path: str) -> Dict:
        """
        Validar una foto para el concurso (personas + logo)
        
        Args:
            image_path: Ruta de la imagen
            
        Returns:
            Diccionario con resultado de la validación
        """
        try:
            logger.info(f"🔍 Validando foto: {image_path}")
            
            # PASO 1: Detectar personas PRIMERO
            persons = self.detect_persons(image_path)
            
            # VALIDACIÓN TEMPRANA: Si no hay personas, NO continuar con logo
            if len(persons) == 0:
                logger.info(f"❌ No se detectaron personas - Validación temprana fallida")
                return {
                    'success': True,
                    'valid_for_contest': False,
                    'persons': [],
                    'logos': [],
                    'summary': {
                        'total_persons': 0,
                        'total_logos': 0,
                        'has_persons': False,
                        'has_logo': False,
                        'valid_for_contest': False
                    },
                    'validation_notes': ["No se detectaron personas en la imagen"]
                }
            
            # PASO 2: Solo si hay personas, detectar logo
            logger.info(f"✅ Personas detectadas ({len(persons)}) - Continuando con validación de logo")
            logos = self.detect_logo(image_path)
            
            # PASO 3: Determinar si es válida para el concurso
            has_persons = len(persons) > 0
            has_logo = len(logos) > 0
            is_valid = has_persons and has_logo
            
            result = {
                'success': True,
                'valid_for_contest': is_valid,
                'persons': persons,
                'logos': logos,
                'summary': {
                    'total_persons': len(persons),
                    'total_logos': len(logos),
                    'has_persons': has_persons,
                    'has_logo': has_logo,
                    'valid_for_contest': is_valid
                },
                'validation_notes': []
            }
            
            # Agregar notas de validación
            if not has_persons:
                result['validation_notes'].append("No se detectaron personas en la imagen")
            if not has_logo:
                result['validation_notes'].append("No se detectó logo de Amstel en la imagen")
            if is_valid:
                result['validation_notes'].append("Foto válida para el concurso")
            
            logger.info(f"✅ Validación completada: {'VÁLIDA' if is_valid else 'INVÁLIDA'}")
            logger.info(f"   Personas: {len(persons)} (Umbral: 70.0%), Logos: {len(logos)} (Umbral: 50.0%)")
            
            # Log detallado de confianzas
            if persons:
                person_confidences = [f"{p['confidence']*100:.1f}%" for p in persons]
                logger.info(f"   👤 Confianzas de personas: {', '.join(person_confidences)}")
            if logos:
                logo_confidences = [f"{l['confidence']*100:.1f}%" for l in logos]
                logger.info(f"   🍺 Confianzas de logos: {', '.join(logo_confidences)}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error validando foto: {e}")
            return {
                'success': False,
                'error': str(e),
                'valid_for_contest': False,
                'persons': [],
                'logos': [],
                'summary': {
                    'total_persons': 0,
                    'total_logos': 0,
                    'has_persons': False,
                    'has_logo': False,
                    'valid_for_contest': False
                },
                'validation_notes': [f"Error en validación: {str(e)}"]
            }

# Instancia global del validador
photo_validator = PhotoValidator() 