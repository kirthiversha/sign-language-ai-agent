import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2

class MediaPipeGestureRecognizer:
    """Use MediaPipe's pre-trained gesture recognizer - FASTEST"""
    
    def __init__(self):
        # Create gesture recognizer
        base_options = python.BaseOptions(model_asset_path='gesture_recognizer.task')
        options = vision.GestureRecognizerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.LIVE_STREAM,
            num_hands=2,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6
        )
        
        self.recognizer = vision.GestureRecognizer.create_from_options(options)
        self.last_gesture = None
        self.last_confidence = 0
        
        # Map MediaPipe gestures to your signs
        self.gesture_map = {
            'None': None,
            'Closed_Fist': 'NO',
            'Open_Palm': 'YES',
            'Pointing_Up': 'HELP',
            'Thumb_Down': 'CANTEEN',
            'Thumb_Up': 'LIBRARY',
            'ILoveYou': 'CLASSROOM'
        }
    
    def detect_gesture(self, frame):
        """Detect gesture in frame"""
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame)
        result = self.recognizer.recognize(mp_image)
        
        if result.gestures:
            gesture = result.gestures[0][0].category_name
            confidence = result.gestures[0][0].score
            
            sign = self.gesture_map.get(gesture, None)
            return sign, confidence, result.hand_landmarks
        
        return None, 0, None