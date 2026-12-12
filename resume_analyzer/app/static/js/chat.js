/**
 * Resume Advisor Chat - Frontend JavaScript
 * Handles chat UI interactions and API communication
 */

let currentSessionId = null;
let sessions = [];

// DOM Elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.querySelector('.send-btn');
const loadingIndicator = document.getElementById('loadingIndicator');
const chatHistoryList = document.getElementById('chatHistoryList');
const sidebarToggle = document.getElementById('sidebarToggle');
const sidebar = document.querySelector('.chat-sidebar');

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    loadSessions();

    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    messageInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 120) + 'px';
    });

    messageInput.focus();

    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('sidebar-visible');
        });
    }
});

function loadSessions() {
    fetch('/api/chat/sessions')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                sessions = data.sessions;
                renderSessionList();
                if (sessions.length > 0) {
                    selectSession(sessions[0].id);
                } else {
                    createNewChat();
                }
            }
        })
        .catch(error => {
            console.error('Error loading sessions:', error);
        });
}

function renderSessionList() {
    chatHistoryList.innerHTML = '';
    sessions.forEach(session => {
        const item = document.createElement('div');
        item.className = `chat-history-item${currentSessionId === session.id ? ' active' : ''}`;
        item.dataset.sessionId = session.id;
        item.innerHTML = `
            <span class="chat-history-title">${escapeHtml(session.title)}</span>
            <button class="delete-session-btn" onclick="event.stopPropagation(); deleteSession(${session.id})" title="Delete chat">✕</button>
        `;
        item.addEventListener('click', function() {
            selectSession(session.id);
        });
        chatHistoryList.appendChild(item);
    });
}

function selectSession(sessionId) {
    currentSessionId = sessionId;
    renderSessionList();

    fetch(`/api/chat/sessions/${sessionId}/messages`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                chatMessages.innerHTML = '';
                const welcomeGroup = document.createElement('div');
                welcomeGroup.className = 'message-group welcome-group';
                welcomeGroup.innerHTML = `
                    <div class="assistant-message">
                        <div class="message-avatar">
                            <span class="avatar-icon">🤖</span>
                        </div>
                        <div class="message-content">
                            <div class="message-text">
                                <h3>Welcome to Resume Advisor! 👋</h3>
                                <p>I'm your AI assistant specialized in resume writing, career development, and interview preparation.</p>
                            </div>
                            <span class="message-time">Earlier</span>
                        </div>
                    </div>
                `;
                chatMessages.appendChild(welcomeGroup);

                data.messages.forEach(msg => {
                    addMessageToChat(msg.content, msg.role);
                });
                scrollToBottom();
                messageInput.focus();
            }
        })
        .catch(error => {
            console.error('Error loading messages:', error);
        });
}

function createNewChat() {
    fetch('/api/chat/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            sessions.unshift(data.session);
            currentSessionId = data.session.id;
            renderSessionList();

            chatMessages.innerHTML = `
                <div class="message-group welcome-group">
                    <div class="assistant-message">
                        <div class="message-avatar">
                            <span class="avatar-icon">🤖</span>
                        </div>
                        <div class="message-content">
                            <div class="message-text">
                                <h3>Welcome to Resume Advisor! 👋</h3>
                                <p>I'm your helpful AI assistant. I can help you with anything!</p>
                                <p><strong>How can I help you today?</strong></p>
                                <p><strong>Just ask me anything about your resume or career!</strong></p>
                            </div>
                            <span class="message-time">Just now</span>
                        </div>
                    </div>
                </div>
            `;
            messageInput.focus();
        }
    })
    .catch(error => {
        console.error('Error creating session:', error);
    });
}

function deleteSession(sessionId) {
    if (!confirm('Delete this chat? This cannot be undone.')) return;

    fetch(`/api/chat/sessions/${sessionId}`, {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            sessions = sessions.filter(s => s.id !== sessionId);
            if (currentSessionId === sessionId) {
                currentSessionId = null;
                if (sessions.length > 0) {
                    selectSession(sessions[0].id);
                } else {
                    createNewChat();
                }
            } else {
                renderSessionList();
            }
        }
    })
    .catch(error => {
        console.error('Error deleting session:', error);
    });
}

function sendMessage() {
    const message = messageInput.value.trim();

    if (!message) {
        return;
    }

    if (!currentSessionId) {
        return;
    }

    addMessageToChat(message, 'user');
    messageInput.value = '';
    messageInput.style.height = 'auto';

    showLoading(true);

    fetch('/api/chat/message', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            message: message,
            session_id: currentSessionId
        })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);

        if (data.success) {
            addMessageToChat(data.message, 'assistant');
            refreshSessionList();
        } else {
            addMessageToChat(
                'Error: ' + (data.error || 'Failed to get response from Resume Advisor'),
                'assistant',
                true
            );
        }
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        addMessageToChat(
            'Error: Failed to connect to Resume Advisor. Please check your network and try again.',
            'assistant',
            true
        );
    });
}

function refreshSessionList() {
    fetch('/api/chat/sessions')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                sessions = data.sessions;
                renderSessionList();
            }
        })
        .catch(error => {
            console.error('Error refreshing sessions:', error);
        });
}

function addMessageToChat(message, sender, isError = false) {
    const messageGroup = document.createElement('div');
    messageGroup.className = `message-group ${sender === 'user' ? 'user-group' : ''}`;

    const avatar = sender === 'user' ? '👤' : '🤖';
    const time = new Date().toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: true
    });

    const messageClass = sender === 'user' ? 'user-message' : 'assistant-message';
    const messageTextClass = isError ? 'message-text error-message' : 'message-text';

    messageGroup.innerHTML = `
        <div class="${messageClass}">
            <div class="message-avatar">
                <span class="avatar-icon">${avatar}</span>
            </div>
            <div class="message-content">
                <div class="${messageTextClass}">
                    ${formatMessage(message)}
                </div>
                <span class="message-time">${time}</span>
            </div>
        </div>
    `;

    chatMessages.appendChild(messageGroup);
    scrollToBottom();
}

function formatMessage(message) {
    let formatted = message;

    formatted = formatted.replace(/[&<>"]/g, function(m) {
        return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[m];
    });

    formatted = formatted.replace(/\n/g, '<br>');
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');

    return formatted;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function insertQuickMessage(message) {
    messageInput.value = message;
    messageInput.style.height = 'auto';
    messageInput.focus();
    sendMessage();
}

function showLoading(show) {
    loadingIndicator.style.display = show ? 'flex' : 'none';
}

function scrollToBottom() {
    setTimeout(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }, 0);
}

function scoreResume(resumeText) {
    if (!resumeText.trim()) {
        return;
    }

    showLoading(true);

    fetch('/api/chat/score-resume', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ resume_text: resumeText })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);

        if (data.success) {
            addMessageToChat(data.analysis, 'assistant');
        } else {
            addMessageToChat(
                'Error scoring resume: ' + (data.error || 'Unknown error'),
                'assistant',
                true
            );
        }
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        addMessageToChat(
            'Error: Failed to score resume. Please try again.',
            'assistant',
            true
        );
    });
}
