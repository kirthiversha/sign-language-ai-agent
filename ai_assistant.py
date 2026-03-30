import requests
import time
import random
from datetime import datetime

class AIAssistant:
    """AI Assistant with Ollama + Varied Fallbacks"""
    
    def __init__(self, user_manager):
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model = "mistral"
        self.user_manager = user_manager
        self.current_user = None
        self.context = {}
        self.response_cache = {}
        
        self._verify_ollama()
        print(f"🤖 AI initialized | Model: {self.model}")
    
    def _verify_ollama(self):
        """Check if Ollama is running"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            if response.status_code == 200:
                models = [m['name'] for m in response.json().get('models', [])]
                print(f"✅ Ollama: {', '.join(models)}")
                if self.model not in models:
                    print(f"⚠️ '{self.model}' not found. Run: ollama pull {self.model}")
        except Exception as e:
            print(f"⚠️ Ollama error: {e}")
    
    def set_user_context(self, user_name, department, year):
        self.context = {'user_name': user_name, 'department': department, 'year': str(year)}
        print(f"👤 Context: {user_name} | {department} | Year {year}")
    
    def set_current_user(self, user_name):
        self.current_user = user_name
    
    def process_sign(self, sign, user):
        """Process sign with caching"""
        
        # Check cache first (for speed)
        cache_key = f"{sign}_{user}"
        if cache_key in self.response_cache:
            # Return cached response BUT add slight variation
            cached = self.response_cache[cache_key]
            print(f"⚡ Cache hit: {cache_key}")
            return cached
        
        print(f"\n🤖 Processing '{sign}' for {user}")
        
        # Get context
        user_info = self.user_manager.get_user_details(user) if self.user_manager else {}
        context = {
            'user': user,
            'department': user_info.get('department', 'Unknown'),
            'year': user_info.get('year', '?'),
            'sign': sign
        }
        
        # Build prompt
        prompt = f"""Student: {context['user']} ({context['department']}, Year {context['year']})
Sign: {sign}
Response (max 15 words):"""

        try:
            # Call Ollama
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,  # Higher = more varied
                    "num_predict": 50,
                    "num_ctx": 256
                }
            }
            
            start = time.time()
            response = requests.post(self.ollama_url, json=payload, timeout=15)
            elapsed = time.time() - start
            
            if response.status_code == 200:
                result = response.json()
                ai_response = result.get('response', '').strip()
                
                if ai_response and len(ai_response) > 5:
                    print(f"⚡ Ollama: {elapsed:.1f}s | {ai_response[:40]}...")
                    # Cache it
                    self.response_cache[cache_key] = ai_response
                    return ai_response
            
            # Fallback if Ollama fails
            return self._get_fallback(sign, context)
            
        except Exception as e:
            print(f"❌ Ollama error: {e}")
            return self._get_fallback(sign, context)
    
    def _get_fallback(self, sign, context):
        """Get VARIED fallback response - FIXED"""
        sign = sign.upper().strip()
        
        # ✅ MULTIPLE varied responses for each sign
        fallbacks = {
            'HELP': [
                f"Hi {context['user']}! I'm here to help. What do you need?",
                f"Hello {context['user']}! How can I assist you today?",
                f"Hey {context['user']}! What can I help you with?",
                f"{context['user']}, I'm ready to help! What do you need?",
                f"Need help {context['user']}? Just let me know what you're looking for!",
                f"I'm here for you {context['user']}! What assistance do you need?",
                f"Ready to help {context['user']}! What's on your mind?",
                f"Hi there {context['user']}! How may I assist you?"
            ],
            'CANTEEN': [
                "Canteen: Building A, Ground Floor. Open 8 AM - 8 PM!",
                "Food is in Building A (Ground Floor). Hours: 8 AM to 8 PM!",
                "Head to Building A for canteen. Open till 8 PM daily!",
                "Canteen location: Building A, Ground Floor. 8 AM - 8 PM!",
                "Find the canteen in Building A. Open 8 AM - 8 PM!",
                "Building A, Ground Floor has the canteen. Till 8 PM!",
                "Canteen is at Building A. Serves breakfast to dinner (8 AM - 8 PM)!",
                "Hungry? Canteen is in Building A, Ground Floor. Open 8-8!"
            ],
            'LIBRARY': [
                "Library: Building B, 2nd Floor. Open 9 AM - 9 PM!",
                "Study at Library (Building B, 2nd Floor). Hours: 9 AM - 9 PM!",
                "Library is in Building B, Floor 2. Open till 9 PM!",
                "Need books? Library: Building B, 2nd Floor. 9 AM - 9 PM!",
                "Building B, 2nd Floor has the library. Open 9-9!",
                "Library hours: 9 AM to 9 PM. Location: Building B, Floor 2!",
                "Quiet study at Library (Building B, 2nd Floor). Till 9 PM!",
                "Books & resources: Library, Building B, 2nd Floor. 9 AM - 9 PM!"
            ],
            'CLASSROOM': [
                "Classrooms: Buildings C & D. Check your timetable!",
                "Most classes in Building C and D. Verify your schedule!",
                "Your classroom is likely in Building C or D!",
                "Check timetable for classroom. Usually in Buildings C/D!",
                "Classrooms are in Blocks C & D. What's your room number?",
                "Building C and D have most classrooms. Check your schedule!",
                "For classrooms, check Buildings C & D. Verify your timetable!",
                "Classes happen in Buildings C/D. What's your course code?"
            ],
            'YES': [
                "Great! Anything else I can help with?",
                "Awesome! Need anything more?",
                "Perfect! What's next?",
                "Good! How else can I assist?",
                "Excellent! More questions?",
                "Nice! Anything additional?",
                "Wonderful! What else do you need?",
                "Got it! More help needed?"
            ],
            'NO': [
                "Alright! I'm here if you need me.",
                "No problem! Reach out anytime.",
                "Okay! Just ask if you need help.",
                "Understood! I'm available when ready.",
                "Got it! Let me know if you change your mind.",
                "Sure thing! I'm here whenever.",
                "Alright! Don't hesitate to ask.",
                "Okay! I'm just a sign away."
            ]
        }
        
        # ✅ Get list of responses for this sign
        response_list = fallbacks.get(sign, [
            f"Got '{sign}'. How can I help?",
            f"I see you signed '{sign}'. What do you need?",
            f"Understood '{sign}'. How may I assist?",
            f"Thanks for signing '{sign}'. What's next?",
            f"Received '{sign}'. How can I help you?",
            f"Got it - '{sign}'. What assistance do you need?",
            f"I understand '{sign}'. How may I be of help?",
            f"Clear - '{sign}'. What do you need from me?"
        ])
        
        # ✅ RANDOMLY select one response
        response = random.choice(response_list)
        
        print(f"⚡ Fallback (varied): {response}")
        return response
    
    def clear_cache(self):
        """Clear cache"""
        self.response_cache.clear()
        print("🗑️ Cache cleared")