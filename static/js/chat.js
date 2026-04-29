document.addEventListener('DOMContentLoaded', () => {
    const chatbotWidget = document.getElementById('chatbotWidget');
    if (!chatbotWidget) return;

    const toggleBtn = document.getElementById('chatbotToggle');
    const closeBtn = document.getElementById('chatbotClose');
    const windowDiv = document.getElementById('chatbotWindow');
    const inputField = document.getElementById('chatbotInputField');
    const sendBtn = document.getElementById('chatbotSendBtn');
    const messagesDiv = document.getElementById('chatbotMessages');

    // Toggle Chat Window
    toggleBtn.addEventListener('click', () => {
        windowDiv.style.display = 'flex';
        toggleBtn.style.display = 'none';
        inputField.focus();
    });

    closeBtn.addEventListener('click', () => {
        windowDiv.style.display = 'none';
        toggleBtn.style.display = 'block';
    });

    function appendMessage(sender, text) {
        const msgDiv = document.createElement('div');
        msgDiv.classList.add(sender === 'user' ? 'user-msg' : 'bot-msg');
        msgDiv.innerHTML = text; // allow basic HTML like <br> or <strong>
        messagesDiv.appendChild(msgDiv);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }

    async function sendMessage() {
        const msg = inputField.value.trim();
        if (!msg) return;

        appendMessage('user', msg);
        inputField.value = '';

        // Add loading indicator
        const loadingId = 'loading-' + Date.now();
        const loadingDiv = document.createElement('div');
        loadingDiv.id = loadingId;
        loadingDiv.classList.add('bot-msg');
        loadingDiv.innerHTML = '<i class="fa-solid fa-ellipsis fa-fade"></i>';
        messagesDiv.appendChild(loadingDiv);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: msg })
            });
            const data = await response.json();
            
            document.getElementById(loadingId).remove();
            
            if (response.ok) {
                appendMessage('bot', data.response);
            } else {
                appendMessage('bot', `<span style="color:var(--danger)">Error: ${data.error || 'Failed to get response'}</span>`);
            }
        } catch (err) {
            document.getElementById(loadingId).remove();
            appendMessage('bot', `<span style="color:var(--danger)">Connection exacted. Please try again.</span>`);
        }
    }

    sendBtn.addEventListener('click', sendMessage);
    inputField.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
});
