from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
from sign_recognition import SignLanguageRecognizer
from user_manager import UserManager
from ai_assistant import AIAssistant
from orchestrator import Orchestrator
import cv2
import numpy as np
from datetime import datetime
import threading
import time
import json
import os

app = Flask(__name__)
CORS(app)

# ============================================================================
# 🚀 SYSTEM INITIALIZATION
# ============================================================================
print("\n" + "="*70)
print("🤟 AI Sign Language Assistant - FINAL VERSION")
print("="*70)

# Initialize components
sign_recognizer = SignLanguageRecognizer()
user_manager = UserManager()
ai_assistant = AIAssistant(user_manager)

orchestrator = Orchestrator(ai_assistant, user_manager)

# Global state
current_user = "Kirthiversha"
last_sign = None
last_sign_time = 0
camera_active = False

print(f"✅ System ready | User: {current_user}")
print("="*70 + "\n")

# ============================================================================
# 🌐 API ROUTES
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/users', methods=['GET'])
def get_users():
    return jsonify(user_manager.get_all_users())

@app.route('/api/users/register', methods=['POST'])
def register_user():
    """Register new user - with full debug logging"""
    print(f"\n{'='*60}")
    print(f"🔍 REGISTRATION REQUEST RECEIVED")
    print(f"{'='*60}")
    print(f"Method: {request.method}")
    print(f"Content-Type: {request.content_type}")
    print(f"Headers: {dict(request.headers)}")
    
    try:
        # Try to get JSON data
        print(f"\n📥 Attempting to parse JSON...")
        data = request.get_json(force=True, silent=True)
        print(f"Parsed data: {data}")
        
        # ✅ FIXED: Check if data exists
        if not data:
            print(f"❌ No data received")
            return jsonify({'success': False, 'message': 'No data received'}), 400
        
        # Extract and clean values
        name = str(data.get('name', '')).strip()
        department = str(data.get('department', '')).strip()
        year = str(data.get('year', '1')).strip()
        
        print(f"\n📝 Extracted values:")
        print(f"  Name: '{name}' (length: {len(name)})")
        print(f"  Department: '{department}' (length: {len(department)})")
        print(f"  Year: '{year}'")
        
        # Validate
        if not name:
            print(f"❌ Validation failed: Name is empty")
            return jsonify({'success': False, 'message': 'Name is required'}), 400
        
        if not department:
            print(f"❌ Validation failed: Department is empty")
            return jsonify({'success': False, 'message': 'Department is required'}), 400
        
        # Register user
        print(f"\n✅ Validation passed, registering user...")
        success, message = user_manager.register_user(name, department, year)
        
        if success:
            print(f"✅ SUCCESS: {message}")
            print(f"{'='*60}\n")
            return jsonify({
                'success': True,
                'message': message,
                'user': {'name': name, 'department': department, 'year': year}
            })
        
        print(f"❌ FAILED: {message}")
        print(f"{'='*60}\n")
        return jsonify({'success': False, 'message': message}), 400
        
    except Exception as e:
        print(f"\n❌ EXCEPTION: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500
        
@app.route('/api/users/select', methods=['POST'])
def select_user():
    """Switch user"""
    global current_user
    data = request.json
    user_name = data.get('name')
    
    if user_name and user_manager.user_exists(user_name):
        old_user = current_user
        current_user = user_name
        
        try:
            ai_assistant.set_current_user(user_name)
            details = user_manager.get_user_details(user_name)
            ai_assistant.set_user_context(
                user_name,
                details.get('department', ''),
                details.get('year', '')
            )
        except:
            pass
        
        conv_count = user_manager.get_conversation_count(user_name)
        print(f"👤 Switched: {old_user} → {user_name} ({conv_count} msgs)")
        
        return jsonify({
            'success': True,
            'user': user_name,
            'conversation_count': conv_count,
            'messages': user_manager.get_conversation(user_name)
        })
    
    return jsonify({'success': False, 'message': 'User not found'}), 404

@app.route('/api/video/feed')
def video_feed():
    """MJPEG video stream"""
    global camera_active
    
    def generate():
        global camera_active, last_sign, last_sign_time
        
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        if not cap.isOpened():
            print("❌ Cannot open camera")
            return
        
        camera_active = True
        print("📹 Camera started")
        
        last_process_time = time.time()
        
        while camera_active:
            ret, frame = cap.read()
            if not ret:
                break
            
            current_time = time.time()
            
            if current_time - last_process_time >= 0.3:
                processed_frame = process_frame(frame)
                last_process_time = current_time
            else:
                processed_frame = frame
            
            ret, buffer = cv2.imencode('.jpg', processed_frame, 
                                       [cv2.IMWRITE_JPEG_QUALITY, 75])
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
            time.sleep(0.01)
        
        cap.release()
        camera_active = False
        print("📴 Camera stopped")
    
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/camera/start', methods=['POST'])
def start_camera():
    global camera_active
    camera_active = True
    return jsonify({'success': True})

@app.route('/api/camera/stop', methods=['POST'])
def stop_camera():
    global camera_active
    camera_active = False
    return jsonify({'success': True})

# ============================================================================
# 🎯 CORE PROCESSING
# ============================================================================

def process_frame(frame):
    """Process frame"""
    global last_sign, last_sign_time, current_user
    
    try:
        sign, confidence, landmarks = sign_recognizer.detect_sign(frame)
        
        if landmarks:
            frame = sign_recognizer.draw_landmarks(frame, landmarks)
        
        if sign and confidence > 0.5:
            cv2.putText(frame, f"SIGN: {sign}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            cv2.putText(frame, f"Conf: {confidence:.0%}", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            
            print(f"🎯 Detected: {sign} ({confidence:.0%}) | {current_user}")
            
            current_time = time.time()
            if sign != last_sign and (current_time - last_sign_time) > 2.0:
                last_sign = sign
                last_sign_time = current_time
                
                print(f"🔄 Processing '{sign}' for {current_user}...")
                response = generate_ai_response(sign, current_user)
                
                if response:
                    print(f"✅ Response: {response[:50]}...")
        
        cv2.putText(frame, f"User: {current_user}", 
                   (frame.shape[1] - 200, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (102, 0, 255), 2)
        cv2.putText(frame, f"Last: {last_sign or 'None'}", 
                   (10, frame.shape[0] - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
    except Exception as e:
        print(f"❌ Processing error: {e}")
    
    return frame

def generate_ai_response(sign, user):
    """Generate AI response"""
    try:
        response = orchestrator.handle(sign, user)
        
        user_manager.add_message(user, {
            'timestamp': datetime.now().strftime("%H:%M:%S"),
            'sign': sign,
            'response': response,
            'user': user
        })
        
        return response
        
    except Exception as e:
        print(f"❌ AI error: {e}")
        return f"Error: {str(e)}"

# ============================================================================
# 💬 CONVERSATION API
# ============================================================================

@app.route('/api/conversation/history', methods=['GET'])
def get_conversation():
    """Get conversation for current user"""
    global current_user
    return jsonify(user_manager.get_conversation(current_user))

@app.route('/api/conversation/clear', methods=['POST'])
def clear_conversation():
    """Clear conversation"""
    global current_user
    user_manager.clear_conversation(current_user)
    return jsonify({'success': True})

@app.route('/api/quick-action', methods=['POST'])
def quick_action():
    """Handle quick buttons"""
    global current_user
    data = request.json
    action = data.get('action')
    
    print(f"🔘 Quick: {action} → {current_user}")
    
    response = ai_assistant.process_sign(action, current_user)
    
    user_manager.add_message(current_user, {
        'timestamp': datetime.now().strftime("%H:%M:%S"),
        'sign': action,
        'response': response,
        'user': current_user
    })
    
    return jsonify({'sign': action, 'response': response})

# ============================================================================
# 🔍 DEBUG
# ============================================================================

@app.route('/api/debug/status', methods=['GET'])
def debug_status():
    return jsonify({
        'current_user': current_user,
        'camera_active': camera_active,
        'last_sign': last_sign,
        'users': user_manager.get_all_users()
    })

@app.route('/api/debug/conversations', methods=['GET'])
def debug_conversations():
    return jsonify(user_manager.get_all_conversations())

# ============================================================================
# 🚀 MAIN
# ============================================================================

if __name__ == '__main__':
    print("📋 Users:", [u['name'] for u in user_manager.get_all_users()])
    print("📍 Open: http://localhost:5000")
    print("="*70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)