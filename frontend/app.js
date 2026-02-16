const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const chatList = document.getElementById("chat-list");
const newChatBtn = document.getElementById("new-chat-btn");
const chatTitle = document.getElementById("chat-title");

const SESSION_ID = localStorage.getItem("session_id") || crypto.randomUUID();
localStorage.setItem("session_id", SESSION_ID);

let chats = JSON.parse(localStorage.getItem("ai_chats")) || {};
let activeChatId = localStorage.getItem("active_chat") || null;

let isStreaming = false;
let abortController = null;

/* ---------------- storage ---------------- */

function saveState() {
    localStorage.setItem("ai_chats", JSON.stringify(chats));
    localStorage.setItem("active_chat", activeChatId);
}

/* ---------------- UI ---------------- */

function addMessage(text, sender, save = true) {
    const div = document.createElement("div");
    div.className = `message ${sender}`;
    div.textContent = text;
    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;

    if (save) {
        chats[activeChatId].push({ sender, text });
        saveState();
    }
    return div;
}

function loadChat() {
    chatBox.innerHTML = "";
    (chats[activeChatId] || []).forEach(m =>
        addMessage(m.text, m.sender, false)
    );
}

function renderChats() {
    chatList.innerHTML = "";
    Object.keys(chats).forEach(id => {
        const li = document.createElement("li");
        li.textContent = id;
        if (id === activeChatId) li.classList.add("active");
        li.onclick = () => switchChat(id);
        chatList.appendChild(li);
    });
}

/* ---------------- chat control ---------------- */

function createNewChat() {
    const baseName = prompt("Chat name:");
    if (!baseName) return;

    // ✅ ensure uniqueness
    let name = baseName;
    let counter = 2;

    while (chats[name]) {
        name = `${baseName} (${counter})`;
        counter++;
    }

    chats[name] = [];
    activeChatId = name;
    saveState();

    renderChats();
    loadChat();
    chatTitle.textContent = name;
}

function switchChat(chatId) {
    stopGeneration();

    activeChatId = chatId;
    saveState();

    renderChats();
    loadChat();
    chatTitle.textContent = chatId;
}

/* ---------------- finish ---------------- */

function finishStreaming() {
    isStreaming = false;
    sendBtn.textContent = "Send";
}

/* ---------------- stop ---------------- */

function stopGeneration() {
    if (abortController) {
        abortController.abort();
        abortController = null;
    }
    finishStreaming();
}

/* ---------------- messaging ---------------- */

async function sendMessage() {
    if (isStreaming) {
        stopGeneration();
        return;
    }

    if (!activeChatId) return;

    const msg = userInput.value.trim();
    if (!msg) return;

    isStreaming = true;
    sendBtn.textContent = "Stop";

    addMessage(msg, "user");
    userInput.value = "";

    const aiDiv = addMessage("", "assistant", false);

    const typingIndicator = document.createElement("span");
    typingIndicator.className = "typing";
    typingIndicator.innerHTML = "<span></span><span></span><span></span>";
    aiDiv.appendChild(typingIndicator);

    abortController = new AbortController();

    try {
        const res = await fetch("http://127.0.0.1:8000/chat/stream", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                session_id: SESSION_ID,
                chat_id: activeChatId,
                message: msg
            }),
            signal: abortController.signal
        });

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let full = "";

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });

            if (chunk.includes("[[END]]")) {
                finishStreaming();
                break;
            }

            full += chunk;

            const dots = aiDiv.querySelector(".typing");
            if (dots) dots.remove();

            aiDiv.textContent = full;
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        if (full.trim()) {
            chats[activeChatId].push({ sender: "assistant", text: full });
            saveState();
        }

    } catch (err) {
        if (err.name !== "AbortError") {
            aiDiv.textContent = "Error generating response.";
        }
        finishStreaming();
    }
}

/* ---------------- events ---------------- */

sendBtn.onclick = sendMessage;

userInput.onkeydown = e => {
    if (e.key === "Enter") sendMessage();
};

newChatBtn.onclick = createNewChat;

/* ---------------- init ---------------- */

if (!activeChatId) {
    createNewChat();
} else {
    renderChats();
    loadChat();
    chatTitle.textContent = activeChatId;
}
