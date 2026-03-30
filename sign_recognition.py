import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2
import numpy as np
import os

class SignLanguageRecognizer:
    """MediaPipe Gesture Recognizer - Compatible with all versions"""
    
    def __init__(self):
        self.recognizer = None
        self.landmarker = None
        self.last_sign = None
        self.last_confidence = 0
        self.no_detection_count = 0
        
        self.gesture_to_sign = {
            'Closed_Fist': 'NO',
            'Open_Palm': 'YES',
            'Pointing_Up': 'HELP',
            'Thumb_Down': 'CANTEEN',
            'Thumb_Up': 'LIBRARY',
            'ILoveYou': 'CLASSROOM',
            'Victory': 'HELP',
        }
        
        self._init_components()
        print("✅ SignRecognizer initialized")
    
    def _init_components(self):
        """Initialize components - compatible with all MediaPipe versions"""
        
        # Try Gesture Recognizer
        try:
            model_path = 'models/gesture_recognizer.task'
            if os.path.exists(model_path):
                base_options = python.BaseOptions(model_asset_path=model_path)
                
                # Build options WITHOUT min_confidence (not supported in all versions)
                options_kwargs = {
                    'base_options': base_options,
                    'running_mode': vision.RunningMode.IMAGE,
                    'num_hands': 2,
                }
                
                # Add confidence params only if supported (try/except)
                try:
                    options_kwargs['min_hand_detection_confidence'] = 0.7
                    options_kwargs['min_hand_presence_confidence'] = 0.7
                except TypeError:
                    pass  # Skip if not supported
                
                # Try to create options
                try:
                    options = vision.GestureRecognizerOptions(**options_kwargs)
                    self.recognizer = vision.GestureRecognizer.create_from_options(options)
                    print("✅ Gesture Recognizer loaded")
                except TypeError as e:
                    # If still fails, try without any confidence params
                    print(f"⚠️ Using basic GestureRecognizer: {e}")
                    basic_options = vision.GestureRecognizerOptions(
                        base_options=base_options,
                        running_mode=vision.RunningMode.IMAGE,
                        num_hands=2
                    )
                    self.recognizer = vision.GestureRecognizer.create_from_options(basic_options)
            else:
                print("⚠️ gesture_recognizer.task not found")
                
        except Exception as e:
            print(f"⚠️ Gesture Recognizer failed: {e}")
            self.recognizer = None
        
        # Try Hand Landmarker
        try:
            landmarker_path = 'models/hand_landmarker.task'
            if os.path.exists(landmarker_path):
                base_options = python.BaseOptions(model_asset_path=landmarker_path)
                
                try:
                    options = vision.HandLandmarkerOptions(
                        base_options=base_options,
                        running_mode=vision.RunningMode.IMAGE,
                        num_hands=2,
                        min_hand_detection_confidence=0.7,
                        min_hand_presence_confidence=0.7
                    )
                except TypeError:
                    options = vision.HandLandmarkerOptions(
                        base_options=base_options,
                        running_mode=vision.RunningMode.IMAGE,
                        num_hands=2
                    )
                
                self.landmarker = vision.HandLandmarker.create_from_options(options)
                print("✅ Hand Landmarker loaded")
        except Exception as e:
            print(f"⚠️ Hand Landmarker failed: {e}")
            self.landmarker = None
    
    def detect_sign(self, frame):
        """Detect gesture"""
        
        if self.recognizer is not None:
            try:
                result = self._detect_with_recognizer(frame)
                # Only accept high confidence detections
                if result[0] is not None and result[1] > 0.6:
                    self.no_detection_count = 0
                    return result
            except Exception as e:
                print(f"⚠️ Recognizer error: {e}")
        
        return self._detect_with_fallback(frame)
    
    def _detect_with_recognizer(self, frame):
        """Detect using MediaPipe Gesture Recognizer"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        result = self.recognizer.recognize(mp_image)
        
        # Get landmarks
        landmarks = None
        if self.landmarker:
            try:
                land_result = self.landmarker.detect(mp_image)
                landmarks = land_result.hand_landmarks
            except:
                pass
        
        if result.gestures:
            gesture = result.gestures[0][0]
            gesture_name = gesture.category_name
            confidence = gesture.score
            
            # Only accept high confidence
            if confidence > 0.65:
                sign = self.gesture_to_sign.get(gesture_name, None)
                
                if sign:
                    self.last_sign = sign
                    self.last_confidence = confidence
                    self.no_detection_count = 0
                    return sign, confidence, landmarks
        
        # No valid detection
        self.no_detection_count += 1
        
        # Reset after consecutive no-detections
        if self.no_detection_count > 5:
            self.last_sign = None
            self.last_confidence = 0
        
        return None, 0, landmarks
    
    def _detect_with_fallback(self, frame):
        """Fallback detection - MORE STRICT"""
        
        # Convert to HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Skin color range - MORE RESTRICTIVE
        lower_skin = np.array([0, 30, 80], dtype=np.uint8)
        upper_skin = np.array([20, 200, 255], dtype=np.uint8)
        
        # Create mask
        mask = cv2.inRange(hsv, lower_skin, upper_skin)
        mask = cv2.GaussianBlur(mask, (7, 7), 0)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # Get largest contour
            largest = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest)
            
            # STRICT: Minimum hand size
            if area > 10000:
                # Check if contour is hand-like
                perimeter = cv2.arcLength(largest, True)
                if perimeter > 100:
                    circularity = 4 * np.pi * (area / (perimeter * perimeter))
                    
                    # Hand typically has circularity between 0.3-0.9
                    if 0.3 < circularity < 0.9:
                        hull = cv2.convexHull(largest, returnPoints=False)
                        defects = None
                        
                        try:
                            if len(largest) > 4 and len(hull) > 4:
                                defects = cv2.convexityDefects(largest, hull)
                        except:
                            pass
                        
                        finger_count = self._count_fingers_simple(largest, hull, defects)
                        
                        # Only return if we have a valid finger count
                        if finger_count > 0:
                            sign, confidence = self._map_fingers_to_sign(finger_count)
                            
                            if sign:
                                self.last_sign = sign
                                self.last_confidence = confidence
                                self.no_detection_count = 0
                                return sign, confidence, None
        
        # No hand detected
        self.no_detection_count += 1
        
        if self.no_detection_count > 5:
            self.last_sign = None
            self.last_confidence = 0
        
        return None, 0, None
    
    def _count_fingers_simple(self, contour, hull, defects):
        """Count fingers - MORE ACCURATE"""
        if defects is None or len(defects) == 0:
            return 0
        
        count = 0
        valid_defects = 0
        
        for i in range(defects.shape[0]):
            s, e, f, d = defects[i, 0]
            start = tuple(contour[s][0])
            end = tuple(contour[e][0])
            far = tuple(contour[f][0])
            
            # Calculate distances
            a = ((start[0] - end[0])**2 + (start[1] - end[1])**2)**0.5
            b = ((start[0] - far[0])**2 + (start[1] - far[1])**2)**0.5
            c = ((end[0] - far[0])**2 + (end[1] - far[1])**2)**0.5
            
            # Stricter angle check
            if a < 120 and b < 120 and c < 120:
                # Check angle at far point
                angle = np.arccos((b**2 + c**2 - a**2) / (2*b*c + 1e-6)) * 180 / np.pi
                
                # Finger angles typically < 90 degrees
                if angle < 90:
                    count += 1
                    valid_defects += 1
        
        # Must have at least 2 valid defects
        if valid_defects >= 2:
            return min(count + 1, 5)
        
        return 0
    
    def _map_fingers_to_sign(self, finger_count):
        """Map fingers to sign - CONSERVATIVE"""
        mappings = {
            0: (None, 0),
            1: ('HELP', 0.6),
            2: ('HELP', 0.5),
            3: (None, 0),
            4: (None, 0),
            5: ('YES', 0.7),
        }
        return mappings.get(finger_count, (None, 0))
    
    def draw_landmarks(self, frame, landmarks):
        """Draw landmarks with WHITE lines and RED dots"""
        if landmarks is None:
            return frame
        
        try:
            h, w, _ = frame.shape
            
            for hand_landmarks in landmarks:
                # Draw RED dots at each landmark point
                for landmark in hand_landmarks:
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    
                    # Draw RED filled circle
                    cv2.circle(frame, (x, y), 6, (0, 0, 255), -1)  # Red (BGR: 0,0,255)
                    cv2.circle(frame, (x, y), 8, (255, 255, 255), 1)  # White outline
                
                # Draw WHITE lines connecting landmarks
                connections = [
                    (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                    (0, 5), (5, 6), (6, 7), (7, 8),  # Index finger
                    (0, 9), (9, 10), (10, 11), (11, 12),  # Middle finger
                    (0, 13), (13, 14), (14, 15), (15, 16),  # Ring finger
                    (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
                    (5, 9), (9, 13), (13, 17)  # Palm base
                ]
                
                for connection in connections:
                    pt1 = hand_landmarks[connection[0]]
                    pt2 = hand_landmarks[connection[1]]
                    
                    x1 = int(pt1.x * w)
                    y1 = int(pt1.y * h)
                    x2 = int(pt2.x * w)
                    y2 = int(pt2.y * h)
                    
                    # Draw WHITE line
                    cv2.line(frame, (x1, y1), (x2, y2), (255, 255, 255), 2)
                    
        except Exception as e:
            print(f"Error drawing landmarks: {e}")
            pass
        
        return frame