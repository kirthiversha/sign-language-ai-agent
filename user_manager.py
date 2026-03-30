import json
import os
from datetime import datetime

class UserManager:
    """Manages users and conversations"""
    
    def __init__(self):
        self.users_file = 'data/users.json'
        self.conversations_file = 'data/conversations.json'
        
        self.pre_registered_users = [
            {'name': 'Kirthiversha', 'department': 'CSE', 'year': '4'},
            {'name': 'Devsri', 'department': 'EEE', 'year': '1'},
            {'name': 'Dhanya', 'department': 'ECE', 'year': '3'}
        ]
        
        os.makedirs('data', exist_ok=True)
        self._initialize_users()
        self._load_conversations()
        print(f"✅ UserManager: {len(self.users)} users")
    
    def _initialize_users(self):
        if os.path.exists(self.users_file):
            with open(self.users_file, 'r', encoding='utf-8') as f:
                self.users = json.load(f)
            print(f"✅ Loaded {len(self.users)} users")
        else:
            self.users = {}
            for user in self.pre_registered_users:
                self.users[user['name']] = {
                    'name': user['name'],
                    'department': user['department'],
                    'year': user['year'],
                    'registered_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            self._save_users()
            print(f"✅ Created {len(self.users)} users")
    def _save_users(self):
        """Save users to JSON file (FIXED WITH DEBUG)"""
        try:
            # ✅ Ensure folder exists
            os.makedirs('data', exist_ok=True)

            # ✅ Write file
            with open(self.users_file, 'w', encoding='utf-8') as f:
                json.dump(self.users, f, indent=2, ensure_ascii=False)

            print("💾 Users saved successfully")

        except Exception as e:
            print(f"❌ Error saving users: {e}")
    
    
    def _load_conversations(self):
        if os.path.exists(self.conversations_file):
            with open(self.conversations_file, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            
            if isinstance(loaded, dict):
                self.conversations = loaded
            else:
                self.conversations = {
                    'Kirthiversha': loaded if loaded else [],
                    'Devsri': [],
                    'Dhanya': []
                }
                for user_name in self.users.keys():
                    if user_name not in self.conversations:
                        self.conversations[user_name] = []
                self._save_conversations()
        else:
            self.conversations = {}
            for user_name in self.users.keys():
                self.conversations[user_name] = []
            self._save_conversations()
    
    def _save_conversations(self):
        with open(self.conversations_file, 'w', encoding='utf-8') as f:
            json.dump(self.conversations, f, indent=2, ensure_ascii=False)
    
    def user_exists(self, name):
        return name in self.users
    
    def get_user_details(self, name):
        return self.users.get(name, {}).copy()
    
    def get_all_users(self):
        return [
            {'name': d['name'], 'details': {'department': d['department'], 'year': d['year']}}
            for d in self.users.values()
        ]
    
    def add_message(self, user, message):
        if user not in self.conversations:
            self.conversations[user] = []
        
        self.conversations[user].append({
            'timestamp': message.get('timestamp', datetime.now().strftime("%H:%M:%S")),
            'sign': message.get('sign'),
            'response': message.get('response'),
            'user': user
        })
        
        if len(self.conversations[user]) > 50:
            self.conversations[user] = self.conversations[user][-50:]
        
        self._save_conversations()
    
    def get_conversation(self, user):
        if user not in self.conversations:
            self.conversations[user] = []
            return []
        return list(self.conversations[user])
    
    def clear_conversation(self, user):
        if user in self.conversations:
            self.conversations[user] = []
            self._save_conversations()
        return True
    
    def get_all_conversations(self):
        return {user: conv[-5:] for user, conv in self.conversations.items()}
    
    def register_user(self, name, department, year):
        name = name.strip() if name else ''
        department = department.strip() if department else ''
        year = str(year).strip()
        
        if not name:
            return False, "Name is required"
        if not department:
            return False, "Department is required"
        if not year.isdigit() or not (1 <= int(year) <= 4):
            return False, "Year must be 1-4"
        
        if any(name.lower() == k.lower() for k in self.users.keys()):
            return False, f"User '{name}' already exists"
        
        self.users[name] = {
            'name': name,
            'department': department,
            'year': year,
            'registered_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.conversations[name] = []
        
        self._save_users()
        self._save_conversations()
        
        print(f"✅ Registered: {name}")
        return True, f"User '{name}' registered successfully"
    
    def get_conversation_count(self, user):
        return len(self.conversations.get(user, []))