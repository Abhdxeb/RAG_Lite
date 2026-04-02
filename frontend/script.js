// 全局变量
let currentSessionId = null;
let currentUser = null;
let isProcessing = false;
const API_BASE_URL = window.location.origin;

// DOM 元素
const chatContainer = document.getElementById('chatContainer');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const sessionsList = document.getElementById('sessionsList');
const newChatBtn = document.getElementById('newChatBtn');
const menuToggle = document.getElementById('menuToggle');
const sidebar = document.getElementById('sidebar');
const clearHistoryBtn = document.getElementById('clearHistoryBtn');
const systemStatus = document.getElementById('systemStatus');
const welcomeMessage = document.getElementById('welcomeMessage');
const confirmModal = document.getElementById('confirmModal');
const modalConfirm = document.getElementById('modalConfirm');
const modalCancel = document.getElementById('modalCancel');
const modalMessage = document.getElementById('modalMessage');

// 初始化应用
async function initApp() {
    try {
        // 检查系统状态
        await checkSystemStatus();
        
        // 初始化默认用户
        await initDefaultUser();
        
        // 加载历史会话
        await loadSessions();
        
        // 设置事件监听器
        setupEventListeners();
        
        // 自动调整输入框高度
        setupAutoResize();
        
    } catch (error) {
        console.error('初始化失败:', error);
        showError('系统初始化失败，请刷新页面重试');
    }
}

// 检查系统状态
async function checkSystemStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        
        const statusIcon = systemStatus.querySelector('.status-icon');
        if (data.status === 'running' && data.agent_initialized) {
            statusIcon.style.color = '#4CAF50';
            systemStatus.querySelector('span').textContent = '系统状态: 运行正常';
        } else {
            statusIcon.style.color = '#FF9800';
            systemStatus.querySelector('span').textContent = '系统状态: 部分功能受限';
        }
    } catch (error) {
        console.error('检查系统状态失败:', error);
        const statusIcon = systemStatus.querySelector('.status-icon');
        statusIcon.style.color = '#F44336';
        systemStatus.querySelector('span').textContent = '系统状态: 连接失败';
    }
}

// 初始化默认用户 - 根据设备自动生成用户
async function initDefaultUser() {
    try {
        // 检查 localStorage 中是否已有设备用户信息
        const deviceUserId = localStorage.getItem('device_user_id');
        const deviceUserName = localStorage.getItem('device_user_name');
        
        if (deviceUserId && deviceUserName) {
            // 如果 localStorage 中有用户信息，直接使用
            currentUser = {
                user_name: deviceUserName,
                pass_word: "auto_generated_device_password",
                user_id: deviceUserId
            };
            console.log('使用设备已有用户:', currentUser.user_name);
        } else {
            // 生成新的设备标识符
            const deviceId = generateDeviceId();
            const userName = `设备用户_${deviceId.substring(0, 8)}`;
            const userId = `device_${deviceId}`;
            
            // 存储到 localStorage
            localStorage.setItem('device_user_id', userId);
            localStorage.setItem('device_user_name', userName);
            
            // 尝试创建用户到后端
            try {
                const newUser = {
                    user_name: userName,
                    pass_word: "auto_generated_device_password"
                };
                
                const createResponse = await fetch(`${API_BASE_URL}/users`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(newUser)
                });
                
                if (createResponse.ok) {
                    const result = await createResponse.json();
                    currentUser = {
                        user_name: userName,
                        pass_word: newUser.pass_word,
                        user_id: result.user_id || userId
                    };
                    console.log('创建新设备用户成功:', currentUser.user_name);
                } else {
                    // 如果创建失败（例如用户已存在），使用本地用户
                    currentUser = {
                        user_name: userName,
                        pass_word: "auto_generated_device_password",
                        user_id: userId
                    };
                    console.log('使用本地设备用户:', currentUser.user_name);
                }
            } catch (error) {
                // 如果网络错误，使用本地用户
                currentUser = {
                    user_name: userName,
                    pass_word: "auto_generated_device_password",
                    user_id: userId
                };
                console.log('网络错误，使用本地设备用户:', currentUser.user_name);
            }
        }
        
    } catch (error) {
        console.error('初始化用户失败:', error);
        // 兜底方案：使用基于时间的默认用户
        const fallbackUserId = `fallback_user_${Date.now()}`;
        currentUser = {
            user_name: `用户_${fallbackUserId.substring(0, 8)}`,
            pass_word: "default_password",
            user_id: fallbackUserId
        };
        console.log('使用兜底用户:', currentUser.user_name);
    }
}

// 生成设备ID的函数
function generateDeviceId() {
    try {
        // 尝试从多个来源获取设备信息生成唯一ID
        const sources = [
            navigator.userAgent,
            navigator.language,
            navigator.platform,
            screen.width + 'x' + screen.height,
            new Date().getTimezoneOffset(),
            // 尝试获取更稳定的标识符
            localStorage.getItem('device_fingerprint') || Math.random().toString(36).substring(2)
        ];
        
        // 生成哈希
        const combined = sources.join('|');
        let hash = 0;
        for (let i = 0; i < combined.length; i++) {
            const char = combined.charCodeAt(i);
            hash = ((hash << 5) - hash) + char;
            hash = hash & hash; // 转换为32位整数
        }
        
        const deviceId = Math.abs(hash).toString(36) + Date.now().toString(36);
        
        // 保存到 localStorage 以便下次使用
        if (!localStorage.getItem('device_fingerprint')) {
            localStorage.setItem('device_fingerprint', deviceId);
        }
        
        return deviceId;
    } catch (error) {
        // 如果生成失败，使用随机ID
        console.error('生成设备ID失败:', error);
        return 'device_' + Math.random().toString(36).substring(2) + Date.now().toString(36);
    }
}

// 加载历史会话
async function loadSessions() {
    try {
        sessionsList.innerHTML = '<div class="loading-sessions"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
        
        // 确保用户已初始化
        if (!currentUser || !currentUser.user_id) {
            await initDefaultUser();
        }
        
        // 在URL中添加user_id查询参数
        const response = await fetch(`${API_BASE_URL}/sessions?user_id=${currentUser.user_id}`);
        const sessions = await response.json();
        
        console.log('获取到的用户会话:', sessions);
        
        if (sessions.length === 0) {
            sessionsList.innerHTML = '<div class="empty-sessions">暂无历史会话<br><small>开始一个新对话吧！</small></div>';
            return;
        }
        
        sessionsList.innerHTML = '';
        
        // 按创建时间排序（最新的在前面）
        sessions.sort((a, b) => b.create_time - a.create_time);
        
        sessions.forEach(session => {
            const sessionItem = createSessionItem(session);
            sessionsList.appendChild(sessionItem);
        });
        
    } catch (error) {
        console.error('加载会话失败:', error);
        sessionsList.innerHTML = '<div class="error-sessions">加载失败，请重试</div>';
    }
}

// 创建会话项
function createSessionItem(session) {
    const div = document.createElement('div');
    div.className = 'session-item';
    div.dataset.sessionId = session.session_id;
    
    // 获取最后一条消息作为预览
    const lastMessage = session.message_stream?.slice(-1)[0];
    const previewText = lastMessage ? 
        (lastMessage.role === 'user' ? '你: ' : '助手: ') + 
        (lastMessage.content?.message || lastMessage.content || '') : 
        '无消息';
    
    // 格式化时间
    const date = new Date(session.create_time * 1000);
    const timeStr = date.toLocaleDateString('zh-CN') + ' ' + date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    
    div.innerHTML = `
        <div>
            <h4>会话 ${session.session_id?.slice(0, 8)}...</h4>
            <div class="session-preview">${previewText.slice(0, 30)}${previewText.length > 30 ? '...' : ''}</div>
            <div class="session-time">${timeStr}</div>
        </div>
        <div class="session-actions">
            <button class="delete-session" title="删除会话">
                <i class="fas fa-trash"></i>
            </button>
        </div>
    `;
    
    // 点击会话项
    div.addEventListener('click', (e) => {
        if (!e.target.closest('.delete-session')) {
            loadSession(session.session_id);
        }
    });
    
    // 删除按钮
    const deleteBtn = div.querySelector('.delete-session');
    deleteBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        confirmDeleteSession(session.session_id);
    });
    
    return div;
}

// 加载特定会话
async function loadSession(sessionId) {
    try {
        currentSessionId = sessionId;
        
        // 确保用户已初始化
        if (!currentUser || !currentUser.user_id) {
            await initDefaultUser();
        }
        
        // 更新UI状态
        document.querySelectorAll('.session-item').forEach(item => {
            item.classList.remove('active');
            if (item.dataset.sessionId === sessionId) {
                item.classList.add('active');
            }
        });
        
        // 隐藏欢迎消息
        welcomeMessage.style.display = 'none';
        
        // 清空聊天区域
        chatContainer.innerHTML = '';
        
        // 在URL中添加user_id查询参数
        const response = await fetch(`${API_BASE_URL}/session/${sessionId}?user_id=${currentUser.user_id}`);
        
        if (!response.ok) {
            if (response.status === 403) {
                throw new Error('您无权访问此会话');
            } else if (response.status === 404) {
                throw new Error('会话不存在');
            }
            throw new Error(`HTTP错误: ${response.status}`);
        }
        
        const session = await response.json();
        
        // 显示消息历史
        session.message_stream?.forEach(message => {
            if (message.role === 'user') {
                addMessageToChat(message.content, 'user');
            } else if (message.role === 'agent' && message.content) {
                const content = Array.isArray(message.content) ? 
                    message.content.map(m => m.message).join('') : 
                    message.content;
                addMessageToChat(content, 'assistant');
            }
        });
        
        // 滚动到底部
        scrollToBottom();
        
        // 移动端关闭侧边栏
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('show');
        }
        
    } catch (error) {
        console.error('加载会话失败:', error);
        showError(`加载会话失败: ${error.message}`);
    }
}

// 发送消息
async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || isProcessing) return;
    
    try {
        isProcessing = true;
        sendButton.disabled = true;
        
        // 添加用户消息到聊天区域
        addMessageToChat(message, 'user');
        messageInput.value = '';
        adjustTextareaHeight();
        
        // 隐藏欢迎消息
        welcomeMessage.style.display = 'none';
        
        // 显示正在输入指示器
        showTypingIndicator();
        
        // 准备请求数据
        const requestData = {
            user_info: {
                user_name: currentUser.user_name,
                pass_word: currentUser.pass_word,
                user_id: currentUser.user_id
            },
            session_id: currentSessionId,
            message: message
        };
        
        // 发送请求
        const response = await fetch(`${API_BASE_URL}/chat-stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        // 处理流式响应
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let assistantMessage = '';
        
        // 移除正在输入指示器
        removeTypingIndicator();
        
        // 创建助手消息容器
        const messageId = 'msg-' + Date.now();
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message assistant';
        messageDiv.id = messageId;
        messageDiv.innerHTML = `
            <div class="avatar">
                <i class="fas fa-robot"></i>
            </div>
            <div class="message-content">
                <div class="message-bubble">
                    <div class="message-text"></div>
                </div>
                <div class="message-time">${new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
            </div>
        `;
        chatContainer.appendChild(messageDiv);
        
        const messageText = messageDiv.querySelector('.message-text');
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        
                        if (data.type === 'chunk') {
                            assistantMessage += data.content;
                            messageText.innerHTML = formatMessage(assistantMessage);
                            scrollToBottom();
                        } else if (data.type === 'complete') {
                            // 如果是新会话，保存sessionId
                            if (data.session_id && !currentSessionId) {
                                currentSessionId = data.session_id;
                                // 刷新会话列表
                                await loadSessions();
                            }
                        } else if (data.type === 'error') {
                            throw new Error(data.error);
                        }
                    } catch (e) {
                        console.error('解析流数据失败:', e);
                    }
                }
            }
        }
        
        // 滚动到底部
        scrollToBottom();
        
        // 刷新会话列表
        await loadSessions();
        
    } catch (error) {
        console.error('发送消息失败:', error);
        removeTypingIndicator();
        addMessageToChat('抱歉，出现了错误。请稍后重试。', 'assistant');
    } finally {
        isProcessing = false;
        sendButton.disabled = false;
        messageInput.focus();
    }
}

// 添加消息到聊天区域
function addMessageToChat(content, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const time = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    
    messageDiv.innerHTML = `
        <div class="avatar">
            <i class="fas fa-${role === 'user' ? 'user' : 'robot'}"></i>
        </div>
        <div class="message-content">
            <div class="message-bubble">
                <div class="message-text">${formatMessage(content)}</div>
            </div>
            <div class="message-time">${time}</div>
        </div>
    `;
    
    chatContainer.appendChild(messageDiv);
    scrollToBottom();
}

// 格式化消息（支持Markdown简单格式化）
function formatMessage(text) {
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code>$1</code>');
}

// 显示正在输入指示器
function showTypingIndicator() {
    const indicator = document.createElement('div');
    indicator.className = 'message assistant';
    indicator.id = 'typing-indicator';
    indicator.innerHTML = `
        <div class="avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    chatContainer.appendChild(indicator);
    scrollToBottom();
}

// 移除正在输入指示器
function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

// 确认删除会话
function confirmDeleteSession(sessionId) {
    modalMessage.textContent = '确定要删除这个会话吗？此操作不可撤销。';
    modalConfirm.dataset.action = 'delete-session';
    modalConfirm.dataset.sessionId = sessionId;
    showModal();
}

// 确认清空历史
function confirmClearHistory() {
    modalMessage.textContent = '确定要清空所有历史会话吗？此操作不可撤销。';
    modalConfirm.dataset.action = 'clear-history';
    showModal();
}

// 显示模态框
function showModal() {
    confirmModal.style.display = 'flex';
}

// 隐藏模态框
function hideModal() {
    confirmModal.style.display = 'none';
}

// 删除会话
async function deleteSession(sessionId) {
    try {
        // 确保用户已初始化
        if (!currentUser || !currentUser.user_id) {
            await initDefaultUser();
        }
        
        const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}?user_id=${currentUser.user_id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            // 如果删除的是当前会话，创建新会话
            if (sessionId === currentSessionId) {
                startNewChat();
            }
            
            // 重新加载会话列表
            await loadSessions();
        } else {
            if (response.status === 403) {
                throw new Error('您无权删除此会话');
            } else if (response.status === 404) {
                throw new Error('会话不存在');
            }
            throw new Error('删除失败');
        }
    } catch (error) {
        console.error('删除会话失败:', error);
        showError(`删除失败: ${error.message}`);
    }
}

// 清空所有历史会话
async function clearHistory() {
    try {
        // 获取所有会话
        const response = await fetch(`${API_BASE_URL}/sessions`);
        const sessions = await response.json();
        
        // 删除每个会话
        for (const session of sessions) {
            await fetch(`${API_BASE_URL}/sessions/${session.session_id}`, {
                method: 'DELETE'
            });
        }
        
        // 创建新会话
        startNewChat();
        
        // 重新加载会话列表
        await loadSessions();
        
    } catch (error) {
        console.error('清空历史失败:', error);
        showError('清空失败，请重试');
    }
}

// 开始新对话
function startNewChat() {
    currentSessionId = null;
    
    // 重置UI
    document.querySelectorAll('.session-item').forEach(item => {
        item.classList.remove('active');
    });
    
    chatContainer.innerHTML = '';
    welcomeMessage.style.display = 'block';
    
    // 移动端关闭侧边栏
    if (window.innerWidth <= 768) {
        sidebar.classList.remove('show');
    }
    
    messageInput.focus();
}

// 显示错误信息
function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.innerHTML = `
        <div style="background: #ffebee; color: #c62828; padding: 12px; border-radius: 8px; margin: 10px 0;">
            <i class="fas fa-exclamation-circle"></i> ${message}
        </div>
    `;
    chatContainer.appendChild(errorDiv);
    scrollToBottom();
}

// 滚动到底部
function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// 自动调整文本域高度
function setupAutoResize() {
    messageInput.addEventListener('input', adjustTextareaHeight);
}

function adjustTextareaHeight() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
}

// 设置事件监听器
function setupEventListeners() {
    // 发送消息
    sendButton.addEventListener('click', sendMessage);
    
    // 按Enter发送，Shift+Enter换行
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // 新对话按钮
    newChatBtn.addEventListener('click', startNewChat);
    
    // 菜单切换（移动端）
    menuToggle.addEventListener('click', () => {
        sidebar.classList.toggle('show');
    });
    
    // 清空历史按钮
    clearHistoryBtn.addEventListener('click', confirmClearHistory);
    
    // 模态框事件
    modalCancel.addEventListener('click', hideModal);
    
    modalConfirm.addEventListener('click', async () => {
        const action = modalConfirm.dataset.action;
        const sessionId = modalConfirm.dataset.sessionId;
        
        if (action === 'delete-session') {
            await deleteSession(sessionId);
        } else if (action === 'clear-history') {
            await clearHistory();
        }
        
        hideModal();
    });
    
    document.querySelector('.close-modal').addEventListener('click', hideModal);
    confirmModal.addEventListener('click', (e) => {
        if (e.target === confirmModal) {
            hideModal();
        }
    });
    
    // 建议问题点击
    document.querySelectorAll('.suggestion').forEach(suggestion => {
        suggestion.addEventListener('click', () => {
            const question = suggestion.dataset.question;
            messageInput.value = question;
            adjustTextareaHeight();
            messageInput.focus();
        });
    });
    
    // 点击外部关闭侧边栏（移动端）
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768 && 
            !sidebar.contains(e.target) && 
            !menuToggle.contains(e.target) &&
            sidebar.classList.contains('show')) {
            sidebar.classList.remove('show');
        }
    });
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', initApp);