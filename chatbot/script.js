/* ==================================
   CONFIGURATION
================================== */

const WEBHOOK_URL =
    "http://127.0.0.1:5000/chat";

/* ==================================
   CONVERSATION HISTORY
================================== */

/*
   L'historique est conservé tant que
   la page reste ouverte.

   On garde au maximum les 10 derniers
   messages pour éviter un historique
   trop volumineux.
*/

const conversationHistory = [];

const MAX_HISTORY_MESSAGES = 10;


/* ==================================
   DOM ELEMENTS
================================== */

const chatToggle =
    document.getElementById("chat-toggle");

const chatWindow =
    document.getElementById("chat-window");

const chatClose =
    document.getElementById("chat-close");

const messageInput =
    document.getElementById("message-input");

const sendButton =
    document.getElementById("send-button");

const messagesContainer =
    document.getElementById("chat-messages");

const typing =
    document.getElementById("typing");

const heroChatButton =
    document.getElementById("hero-chat-button");

const supportChatButton =
    document.getElementById("support-chat-button");

const serviceChatButton =
    document.querySelector(".service-chat-button");


/* ==================================
   OPEN CHAT
================================== */

function openChat() {
    chatWindow.classList.add("active");
    setTimeout(() => {
        messageInput.focus();
    }, 300);
}


/* ==================================
   CLOSE CHAT
================================== */

function closeChat() {
    chatWindow.classList.remove("active");
}


/* ==================================
   TOGGLE CHAT
================================== */

chatToggle.addEventListener("click", () => {
    if (chatWindow.classList.contains("active")) {
        closeChat();
    } else {
        openChat();
    }
});

chatClose.addEventListener("click", closeChat);


/* ==================================
   OTHER CHAT BUTTONS
================================== */

if (heroChatButton) {
    heroChatButton.addEventListener("click", openChat);
}

if (supportChatButton) {
    supportChatButton.addEventListener("click", openChat);
}

if (serviceChatButton) {
    serviceChatButton.addEventListener("click", openChat);
}


/* ==================================
   ADD MESSAGE
================================== */

function addMessage(text, sender) {
    const message = document.createElement("div");
    message.classList.add("message");

    /* USER MESSAGE */
    if (sender === "user") {
        message.classList.add("user-message");
        message.innerHTML = `
            <div class="message-content">
                ${escapeHTML(text)}
            </div>
        `;
    }

    /* ERROR MESSAGE */
    else if (sender === "error") {
        message.classList.add("bot-message");
        message.innerHTML = `
            <div class="message-avatar">⚠️</div>
            <div class="message-content">
                ${escapeHTML(text)}
            </div>
        `;
    }

    /* BOT MESSAGE */
    else {
        message.classList.add("bot-message");
        message.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                ${escapeHTML(text)}
            </div>
        `;
    }

    messagesContainer.appendChild(message);
    scrollToBottom();
}


/* ==================================
   ADD EMAIL PROMPT (NOUVEAU)
================================== */

function addEmailPrompt(ticketId) {
    const message = document.createElement("div");
    message.classList.add("message", "bot-message");

    // On n'utilise pas escapeHTML ici car on injecte un vrai formulaire HTML
    message.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <p style="margin-top: 0; margin-bottom: 8px; font-size: 0.9em;">
                🚨 <b>Suivi d'incident :</b> Laissez votre adresse email pour être averti lorsque ce problème (Ticket #${ticketId}) sera résolu :
            </p>
            <div style="display: flex; gap: 5px;">
                <input type="email" id="email-input-${ticketId}" placeholder="votre@email.com" style="flex: 1; padding: 6px; border-radius: 4px; border: 1px solid #ccc; font-family: inherit;">
                <button onclick="submitClientEmail(${ticketId})" style="padding: 6px 12px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; font-family: inherit;">
                    Envoyer
                </button>
            </div>
        </div>
    `;

    messagesContainer.appendChild(message);
    scrollToBottom();
}

async function submitClientEmail(ticketId) {
    const inputField = document.getElementById(`email-input-${ticketId}`);
    const email = inputField ? inputField.value.trim() : "";

    if (!email) {
        addMessage("Veuillez entrer une adresse email valide.", "error");
        return;
    }

    try {
        const response = await fetch(`http://127.0.0.1:5000/tickets/${ticketId}/email`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email: email })
        });

        if (response.ok) {
            addMessage(`✅ Merci ! Votre adresse email a été enregistrée pour le ticket #${ticketId}.`, "bot");
            // Désactiver le champ et le bouton après l'envoi pour éviter les doublons
            inputField.disabled = true;
            inputField.nextElementSibling.disabled = true;
            inputField.nextElementSibling.style.background = "#ccc";
        } else {
            addMessage("❌ Une erreur est survenue lors de l'enregistrement.", "error");
        }
    } catch (error) {
        console.error("Erreur enregistrement email :", error);
        addMessage("⚠️ Impossible de joindre le serveur.", "error");
    }
}


/* ==================================
   ESCAPE HTML
================================== */

function escapeHTML(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}


/* ==================================
   SCROLL
================================== */

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}


/* ==================================
   ADD TO HISTORY
================================== */

function addToHistory(role, content) {
    conversationHistory.push({
        role: role,
        content: content
    });

    if (conversationHistory.length > MAX_HISTORY_MESSAGES) {
        conversationHistory.splice(0, conversationHistory.length - MAX_HISTORY_MESSAGES);
    }
}


/* ==================================
   SEND MESSAGE
================================== */

async function sendMessage() {
    const message = messageInput.value.trim();

    if (!message) {
        return;
    }

    /* USER MESSAGE */
    addMessage(message, "user");
    addToHistory("user", message);
    messageInput.value = "";
    sendButton.disabled = true;

    /* SHOW TYPING */
    typing.classList.remove("hidden");
    scrollToBottom();

    try {
        const historyForN8n = conversationHistory.slice(0, -1);

        const response = await fetch(WEBHOOK_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                history: historyForN8n,
                source: "vala-bleu-widget"
            })
        });

        /* HIDE TYPING */
        typing.classList.add("hidden");

        /* HTTP ERROR */
        if (!response.ok) {
            addMessage("Désolé, notre assistant rencontre actuellement un problème. Veuillez réessayer dans quelques instants.", "error");
            return;
        }

        /* READ N8N RESPONSE */
        const data = await response.json();

        if (!data.reponse) {
            addMessage("Désolé, notre assistant rencontre actuellement un problème. Veuillez réessayer dans quelques instants.", "error");
            return;
        }

        /* ==============================
           DISPLAY BOT RESPONSE
        ============================== */
        addMessage(data.reponse, "bot");
        addToHistory("assistant", data.reponse);

        /* ==============================
           CHECK FOR HIGH PRIORITY (NOUVEAU)
        ============================== */
        if (data.priorite === "haute" && data.ticket_id) {
            // Petit délai pour simuler une deuxième bulle de message naturelle
            setTimeout(() => {
                addEmailPrompt(data.ticket_id);
            }, 800);
        }

    } catch (error) {
        typing.classList.add("hidden");
        addMessage("Désolé, notre assistant rencontre actuellement un problème. Veuillez réessayer dans quelques instants.", "error");
        console.error("Erreur chatbot :", error);
    } finally {
        sendButton.disabled = false;
    }
}


/* ==================================
   SEND BUTTON
================================== */

sendButton.addEventListener("click", sendMessage);


/* ==================================
   ENTER KEY
================================== */

messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }
});


/* ==================================
   NAVBAR ACTIVE LINK
================================== */

const navLinks = document.querySelectorAll(".nav-links a");

navLinks.forEach(link => {
    link.addEventListener("click", () => {
        navLinks.forEach(navLink => {
            navLink.classList.remove("active");
        });
        link.classList.add("active");
    });
});