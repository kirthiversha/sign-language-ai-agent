// Global state
let currentUser = "Kirthiversha";
let isCameraActive = false;
let pollInterval = null;

// ============================================================================
// 🚀 INITIALIZATION
// ============================================================================
document.addEventListener('DOMContentLoaded', () => {
    console.log('✅ App initialized');
    loadUsers();
    loadConversation();
    
    // Setup registration modal
    setupModal();
});

// ============================================================================
// 📝 MODAL & REGISTRATION
// ============================================================================
function setupModal() {
    const modal = document.getElementById('registerModal');
    const form = document.getElementById('registerForm');
    const closeBtn = document.querySelector('#registerModal .close-btn');
    
    // Show modal function (global)
    window.showRegisterModal = function() {
        if (modal) {
            modal.classList.add('active');
            // Focus first input
            setTimeout(() => {
                const nameInput = document.getElementById('userName');
                if (nameInput) nameInput.focus();
            }, 100);
        }
    };
    
    // Close modal function (global)
    window.closeRegisterModal = function() {
        if (modal) {
            modal.classList.remove('active');
        }
        if (form) {
            form.reset();
        }
    };
    
    // Close on × button
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            closeRegisterModal();
        });
    }
    
    // Close on outside click
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeRegisterModal();
            }
        });
    }
    
    // Handle form submission
    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            console.log('📝 Form submitted');
            
            // ✅ CRITICAL: Get input elements by ID
            const nameInput = document.getElementById('userName');
            const deptInput = document.getElementById('userDept');
            const yearInput = document.getElementById('userYear');
            
            // ✅ Get values with null checks
            const name = nameInput ? nameInput.value.trim() : '';
            const department = deptInput ? deptInput.value.trim() : '';
            const year = yearInput ? yearInput.value : '1';
            
            console.log('📝 Values:', { name, department, year });
            
            // Validate
            if (!name || name.length === 0) {
                alert('❌ Please enter a name');
                if (nameInput) nameInput.focus();
                return;
            }
            
            if (!department || department.length === 0) {
                alert('❌ Please enter a department');
                if (deptInput) deptInput.focus();
                return;
            }
            
            // Disable button
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalText = submitBtn ? submitBtn.innerHTML : 'Register';
            
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '⏳ Registering...';
            }
            
            try {
                console.log('📡 Sending request...');
                
                const response = await fetch('/api/users/register', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Accept': 'application/json'
                    },
                    body: JSON.stringify({
                        name: name,
                        department: department,
                        year: year
                    })
                });
                
                console.log('📥 Response status:', response.status);
                
                const data = await response.json();
                console.log('📊 Response:', data);
                
                if (data.success) {
                    alert('✅ ' + data.message);
                    closeRegisterModal();
                    
                    // Reload users and switch to new user
                    await loadUsers();
                    await selectUser(name);
                } else {
                    alert('❌ ' + (data.message || 'Registration failed'));
                }
            } catch (error) {
                console.error('❌ Error:', error);
                alert('❌ Registration failed: ' + error.message);
            } finally {
                // Re-enable button
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }
            }
        });
        
        console.log('✅ Registration form setup complete');
    } else {
        console.error('❌ Registration form not found!');
    }
}

// ============================================================================
// 👥 USER MANAGEMENT
// ============================================================================
async function loadUsers() {
    try {
        const res = await fetch('/api/users');
        const users = await res.json();
        
        const list = document.getElementById('userList');
        if (!list) return;
        
        if (users.length === 0) {
            list.innerHTML = '<p style="padding:15px;color:#999;text-align:center">No users</p>';
            return;
        }
        
        list.innerHTML = users.map(u => `
            <div class="user-card ${currentUser === u.name ? 'active' : ''}" 
                 onclick="selectUser('${u.name}')">
                <h4>${u.name}</h4>
                <p>${u.details?.department || 'N/A'} - Year ${u.details?.year || 'N/A'}</p>
            </div>
        `).join('');
        
        console.log('✅ Loaded', users.length, 'users');
    } catch (e) {
        console.error('❌ Load users failed:', e);
    }
}

async function selectUser(userName) {
    try {
        const res = await fetch('/api/users/select', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name: userName})
        });
        
        const data = await res.json();
        
        if (data.success) {
            currentUser = userName;
            
            // Clear chat and show welcome
            const chat = document.getElementById('chatMessages');
            if (chat) {
                chat.innerHTML = `
                    <div class="message bot-message">
                        <div class="message-avatar">🤖</div>
                        <div class="message-content">
                            <p>👋 Welcome, ${userName}!</p>
                            <span class="message-time">${new Date().toLocaleTimeString()}</span>
                        </div>
                    </div>
                `;
                
                // Load messages if any
                if (data.messages && data.messages.length > 0) {
                    data.messages.forEach(m => {
                        addMessage('user', m.sign, m.timestamp);
                        addMessage('bot', m.response, m.timestamp);
                    });
                }
            }
            
            loadUsers();
            updateCurrentUserDisplay(userName);
            console.log('✅ Switched to', userName);
        }
    } catch (e) {
        console.error('❌ Select user failed:', e);
    }
}

function updateCurrentUserDisplay(name) {
    const el = document.getElementById('userName');
    if (el) el.textContent = name;
    
    const details = document.getElementById('userDetails');
    if (details) {
        const userCard = document.querySelector(`.user-card[onclick*="${name}"] p`);
        if (userCard) {
            details.textContent = userCard.textContent;
        }
    }
}

// ============================================================================
// 💬 CHAT
// ============================================================================
function startPolling() {
    loadConversation();
    pollInterval = setInterval(loadConversation, 1500);
}

function stopPolling() {
    if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
}

async function loadConversation() {
    try {
        const res = await fetch('/api/conversation/history');
        const msgs = await res.json();
        
        const chat = document.getElementById('chatMessages');
        if (!chat) return;
        
        // Keep welcome message only
        const first = chat.querySelector('.bot-message:first-child');
        if (first && !first.textContent.includes('Welcome,')) {
            chat.innerHTML = '';
            chat.appendChild(first.cloneNode(true));
        }
        
        // Add messages
        msgs.forEach(m => {
            addMessage('user', m.sign, m.timestamp);
            addMessage('bot', m.response, m.timestamp);
        });
        
        chat.scrollTop = chat.scrollHeight;
    } catch (e) {
        console.error('❌ Load chat failed:', e);
    }
}

function addMessage(type, content, time) {
    const chat = document.getElementById('chatMessages');
    if (!chat) return;
    
    const div = document.createElement('div');
    div.className = `message ${type === 'user' ? 'user-message' : 'bot-message'}`;
    
    const avatar = type === 'bot' ? '🤖' : '👤';
    const prefix = type === 'user' ? '<strong>Signed:</strong> ' : '';
    
    div.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <p>${prefix}${content}</p>
            <span class="message-time">${time}</span>
        </div>
    `;
    
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
}

async function clearChat() {
    await fetch('/api/conversation/clear', {method: 'POST'});
    const chat = document.getElementById('chatMessages');
    if (chat) chat.innerHTML = '';
    loadConversation();
}

// ============================================================================
// 🎯 QUICK ACTIONS
// ============================================================================
async function quickAction(action) {
    try {
        const res = await fetch('/api/quick-action', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({action})
        });
        const data = await res.json();
        const t = new Date().toLocaleTimeString();
        addMessage('user', action, t);
        addMessage('bot', data.response, t);
    } catch (e) {
        console.error('❌ Quick action failed:', e);
    }
}

// ============================================================================
// 📹 CAMERA
// ============================================================================
async function toggleCamera() {
    const feed = document.getElementById('cameraFeed');
    const btn = document.getElementById('startCamera');
    
    if (!feed || !btn) return;
    
    if (!isCameraActive) {
        try {
            btn.disabled = true;
            btn.textContent = 'Starting...';
            feed.innerHTML = '<div class="waiting-message"><h3>Starting...</h3><div class="progress-bar"></div></div>';
            
            const img = document.createElement('img');
            img.id = 'videoStream';
            img.src = '/api/video/feed';
            img.alt = 'Camera';
            feed.innerHTML = '';
            feed.appendChild(img);
            
            await new Promise(r => {
                img.onload = r;
                setTimeout(r, 2000);
            });
            
            isCameraActive = true;
            btn.textContent = '⏹️ Stop';
            btn.disabled = false;
            document.getElementById('cameraStatus').innerHTML = '<span class="status-dot online"></span> On';
            
            startPolling();
        } catch (err) {
            alert('Camera error: ' + err.message);
            btn.textContent = '📹 Start Camera';
            btn.disabled = false;
            feed.innerHTML = '<div class="waiting-message"><h3>Waiting...</h3><div class="progress-bar"></div></div>';
        }
    } else {
        feed.innerHTML = '<div class="waiting-message"><h3>Waiting...</h3><div class="progress-bar"></div></div>';
        btn.textContent = '📹 Start Camera';
        document.getElementById('cameraStatus').innerHTML = '<span class="status-dot"></span> Off';
        isCameraActive = false;
        stopPolling();
    }
}

// ============================================================================
// 🔄 CLEANUP
// ============================================================================
window.addEventListener('beforeunload', () => {
    stopPolling();
    if (isCameraActive) {
        fetch('/api/camera/stop', {method: 'POST'});
    }
});

// Export functions for global access
window.selectUser = selectUser;
window.quickAction = quickAction;
window.clearChat = clearChat;
window.toggleCamera = toggleCamera;
window.showRegisterModal = showRegisterModal;
window.closeRegisterModal = closeRegisterModal;