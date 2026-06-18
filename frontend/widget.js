// Booking Agent AI Chat Widget
(function () {
    const API_HOST = ""; // Same host by default
    let sessionId = localStorage.getItem("booking_agent_session_id");
    if (!sessionId) {
        sessionId = `sess-guest-${Math.random().toString(36).substring(2, 9).toUpperCase()}`;
        localStorage.setItem("booking_agent_session_id", sessionId);
    }

    let isChatOpen = false;
    let isHumanMode = false;
    let pollInterval = null;
    let lastHistoryLength = 0;

    // Inject Widget HTML
    document.addEventListener("DOMContentLoaded", () => {
        const widgetContainer = document.createElement("div");
        widgetContainer.id = "booking-agent-widget-root";
        widgetContainer.innerHTML = `
            <!-- Floating Button -->
            <button id="widget-toggle-btn" class="booking-widget-toggle">
                <i class="fa-solid fa-comments"></i>
                <span id="widget-unread-badge" class="badge-unread" style="display: none;">1</span>
            </button>

            <!-- Chat Window -->
            <div id="widget-chat-window" class="booking-chat-window">
                <div class="chat-header">
                    <div class="chat-header-info">
                        <div class="chat-avatar-wrapper">
                            <div class="chat-avatar">
                                <i class="fa-solid fa-robot" id="header-avatar-icon"></i>
                            </div>
                            <span class="status-indicator" id="header-status-indicator"></span>
                        </div>
                        <div class="chat-header-text">
                            <h4 id="header-title">Aether Concierge</h4>
                            <span id="header-subtitle"><i class="fa-solid fa-circle" style="font-size: 8px; color: #10b981;"></i> AI Booking Assistant</span>
                        </div>
                    </div>
                    <div class="chat-header-actions">
                        <button id="widget-close-btn" style="border:none;background:none;cursor:pointer;"><i class="fa-solid fa-xmark"></i></button>
                    </div>
                </div>

                <div class="chat-messages" id="widget-messages-container">
                    <!-- Welcomes -->
                </div>

                <div class="chat-footer">
                    <div class="chat-input-wrapper">
                        <input type="text" id="widget-input-field" placeholder="Ask about hotels, upgrades, cancels...">
                    </div>
                    <button id="widget-send-btn" class="btn-send">
                        <i class="fa-solid fa-paper-plane"></i>
                    </button>
                </div>
            </div>
        `;
        document.body.appendChild(widgetContainer);

        // Bind events
        document.getElementById("widget-toggle-btn").addEventListener("click", toggleChat);
        document.getElementById("widget-close-btn").addEventListener("click", toggleChat);
        document.getElementById("widget-send-btn").addEventListener("click", handleUserSend);
        document.getElementById("widget-input-field").addEventListener("keypress", (e) => {
            if (e.key === "Enter") handleUserSend();
        });

        // Add Initial Bot Welcome Message
        appendMessage("bot", "Hello! I am Aether's AI Stay Planner. 🏨\n\nSearch luxury hotels, book rooms securely, handle upgrades or cancellations instantly.\n\nType **'list hotels'** to see our premium destinations, or request a **'human'** agent at any time!");
    });

    function toggleChat() {
        const chatWindow = document.getElementById("widget-chat-window");
        const toggleBtn = document.getElementById("widget-toggle-btn");
        const unreadBadge = document.getElementById("widget-unread-badge");

        isChatOpen = !isChatOpen;
        if (isChatOpen) {
            chatWindow.classList.add("open");
            toggleBtn.classList.add("active");
            unreadBadge.style.display = "none";
            document.getElementById("widget-input-field").focus();
        } else {
            chatWindow.classList.remove("open");
            toggleBtn.classList.remove("active");
        }
    }

    function openChat() {
        if (!isChatOpen) toggleChat();
    }

    function appendMessage(sender, text, isHtml = false) {
        const container = document.getElementById("widget-messages-container");
        if (!container) return;

        const bubbleWrapper = document.createElement("div");
        bubbleWrapper.classList.add("chat-bubble-wrapper", sender);

        const nameLabel = document.createElement("span");
        nameLabel.classList.add("chat-sender-name");
        nameLabel.innerText = sender === "user" ? "You" : (sender === "human" ? "Concierge Support" : "AETHER Bot");
        bubbleWrapper.appendChild(nameLabel);

        const bubble = document.createElement("div");
        bubble.classList.add("chat-bubble");

        if (isHtml) {
            bubble.innerHTML = text;
        } else {
            // Replace markdown bold, linebreaks
            let formatted = text
                .replace(/\n/g, "<br>")
                .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
                .replace(/_(.*?)_/g, "<em>$1</em>");
            bubble.innerHTML = formatted;
        }

        bubbleWrapper.appendChild(bubble);
        container.appendChild(bubbleWrapper);
        
        // Auto Scroll
        container.scrollTop = container.scrollHeight;

        // Sound / Alert if widget is closed and message is from bot/human
        if (!isChatOpen && sender !== "user") {
            const unreadBadge = document.getElementById("widget-unread-badge");
            if (unreadBadge) {
                unreadBadge.innerText = "1";
                unreadBadge.style.display = "flex";
            }
        }
    }

    function showTypingIndicator() {
        const container = document.getElementById("widget-messages-container");
        if (document.getElementById("widget-typing-indicator")) return;

        const indicator = document.createElement("div");
        indicator.id = "widget-typing-indicator";
        indicator.classList.add("chat-bubble-wrapper", "bot");
        indicator.innerHTML = `
            <span class="chat-sender-name">Thinking...</span>
            <div class="chat-bubble" style="padding: 10px 16px;">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        `;
        container.appendChild(indicator);
        container.scrollTop = container.scrollHeight;
    }

    function hideTypingIndicator() {
        const indicator = document.getElementById("widget-typing-indicator");
        if (indicator) indicator.remove();
    }

    async function handleUserSend() {
        const input = document.getElementById("widget-input-field");
        const msg = input.value.trim();
        if (!msg) return;

        input.value = "";
        appendMessage("user", msg);
        await sendMessageToAgent(msg);
    }

    async function sendMessageToAgent(messageText) {
        showTypingIndicator();
        try {
            const res = await fetch(`${API_HOST}/api/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ session_id: sessionId, message: messageText })
            });

            if (!res.ok) throw new Error("API Network error");
            const data = await res.json();
            
            hideTypingIndicator();
            appendMessage(data.session_status === "human" ? "human" : "bot", data.response);

            // Set Human state
            setSessionStatus(data.session_status);

            // Handle Agent Structured Actions
            if (data.action) {
                handleAgentAction(data.action, data.payload);
            }
        } catch (error) {
            console.error("Widget chat error:", error);
            hideTypingIndicator();
            appendMessage("bot", "⚠️ Connection issue. I couldn't reach the Stay Planner backend. Please confirm the server is active.");
        }
    }

    function setSessionStatus(status) {
        const title = document.getElementById("header-title");
        const subtitle = document.getElementById("header-subtitle");
        const indicator = document.getElementById("header-status-indicator");
        const avatarIcon = document.getElementById("header-avatar-icon");

        if (status === "human") {
            isHumanMode = true;
            title.innerText = "Live Support";
            subtitle.innerHTML = `<i class="fa-solid fa-circle" style="font-size: 8px; color: #6366f1;"></i> Human Representative`;
            indicator.className = "status-indicator human";
            avatarIcon.className = "fa-solid fa-headset";
            
            // Start Human Polling
            startHumanSessionPolling();
        } else {
            isHumanMode = false;
            title.innerText = "Aether Concierge";
            subtitle.innerHTML = `<i class="fa-solid fa-circle" style="font-size: 8px; color: #10b981;"></i> AI Booking Assistant`;
            indicator.className = "status-indicator";
            avatarIcon.className = "fa-solid fa-robot";
            
            // Stop Human Polling
            stopHumanSessionPolling();
        }
    }

    // Polling when under Human Representative control
    function startHumanSessionPolling() {
        if (pollInterval) return;
        
        pollInterval = setInterval(async () => {
            try {
                const res = await fetch(`${API_HOST}/api/admin/sessions/${sessionId}`);
                if (!res.ok) return;
                const data = await res.json();
                
                // If status changed back to bot, resolve it client side
                if (data.status === "bot" && isHumanMode) {
                    setSessionStatus("bot");
                    appendMessage("bot", "Live agent has left the chat. Control returned to AETHER AI Concierge.");
                    return;
                }

                // Append any new messages from the human agent
                const history = data.history;
                if (history.length > lastHistoryLength) {
                    // Find new messages since last length
                    for (let i = lastHistoryLength; i < history.length; i++) {
                        const msg = history[i];
                        if (msg.sender !== "user") {
                            appendMessage(msg.sender, msg.message);
                        }
                    }
                    lastHistoryLength = history.length;
                }
            } catch (err) {
                console.error("Handoff polling error:", err);
            }
        }, 3000);
    }

    function stopHumanSessionPolling() {
        if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
        }
    }

    function handleAgentAction(action, payload) {
        if (action === "booking_form") {
            renderBookingFormCard();
        } else if (action === "ask_booking_id") {
            renderBookingIdInputCard(payload.action_type);
        } else if (action === "upgrade_applied") {
            renderReceiptCard(payload.booking, "upgrade");
        } else if (action === "cancellation_applied") {
            renderReceiptCard(payload.booking, "cancel");
        }
    }

    // Render an interactive card for rooms checkout
    async function renderBookingFormCard() {
        const container = document.getElementById("widget-messages-container");
        
        // Fetch hotels list for dropdown
        let hotels = [];
        try {
            const res = await fetch(`${API_HOST}/api/hotels`);
            if (res.ok) hotels = await res.json();
        } catch (e) {
            console.error(e);
        }

        const card = document.createElement("div");
        card.className = "chat-form-card";
        
        let hotelsDropdownOptions = hotels.map(h => `<option value="${h.id}">${h.name}</option>`).join('');
        
        card.innerHTML = `
            <h5><i class="fa-solid fa-file-invoice-dollar"></i> Stay Reservation</h5>
            <form id="chat-booking-form">
                <div class="chat-form-group">
                    <label>Select Hotel</label>
                    <select id="form-hotel-select" required>
                        <option value="" disabled selected>Choose a property...</option>
                        ${hotelsDropdownOptions}
                    </select>
                </div>
                <div class="chat-form-group">
                    <label>Room Category</label>
                    <select id="form-room-select" disabled required>
                        <option value="" disabled selected>Select hotel first...</option>
                    </select>
                </div>
                <div class="chat-form-row">
                    <div class="chat-form-group">
                        <label>Check In</label>
                        <input type="date" id="form-check-in" required min="${new Date().toISOString().split('T')[0]}">
                    </div>
                    <div class="chat-form-group">
                        <label>Check Out</label>
                        <input type="date" id="form-check-out" required>
                    </div>
                </div>
                <div class="chat-form-group">
                    <label>Guest Full Name</label>
                    <input type="text" id="form-guest-name" placeholder="John Doe" required>
                </div>
                <div class="chat-form-group">
                    <label>Email Address</label>
                    <input type="email" id="form-guest-email" placeholder="john@example.com" required>
                </div>
                
                <h6 style="font-size: 11px; text-transform: uppercase; color: var(--accent); margin: 12px 0 6px 0; font-weight: 700; display:flex; align-items:center; gap: 5px;"><i class="fa-solid fa-lock"></i> Secured Payment Gateway</h6>
                <div class="chat-form-group">
                    <label>Card Number</label>
                    <input type="text" id="form-card-num" placeholder="4111 2222 3333 4444" required maxlength="19">
                </div>
                <div class="chat-form-row">
                    <div class="chat-form-group">
                        <label>Expiry Date</label>
                        <input type="text" id="form-card-exp" placeholder="MM/YY" required maxlength="5">
                    </div>
                    <div class="chat-form-group">
                        <label>CVV / CVC</label>
                        <input type="text" id="form-card-cvv" placeholder="123" required maxlength="4">
                    </div>
                </div>

                <div class="price-breakdown" id="form-price-breakdown" style="display: none;">
                    <div class="price-row">
                        <span>Rate / Night:</span>
                        <span id="lbl-rate">$0.00</span>
                    </div>
                    <div class="price-row">
                        <span>Total Nights:</span>
                        <span id="lbl-nights">0</span>
                    </div>
                    <div class="price-row total">
                        <span>Total Amount (USD):</span>
                        <span id="lbl-total">$0.00</span>
                    </div>
                </div>

                <button type="submit" class="btn-form-submit" id="btn-submit-booking">
                    <i class="fa-solid fa-credit-card"></i> Pay & Confirm Reservation
                </button>
            </form>
        `;

        container.appendChild(card);
        container.scrollTop = container.scrollHeight;

        // Form Logic
        const hotelSelect = card.querySelector("#form-hotel-select");
        const roomSelect = card.querySelector("#form-room-select");
        const checkInInput = card.querySelector("#form-check-in");
        const checkOutInput = card.querySelector("#form-check-out");
        const priceDiv = card.querySelector("#form-price-breakdown");
        const lblRate = card.querySelector("#lbl-rate");
        const lblNights = card.querySelector("#lbl-nights");
        const lblTotal = card.querySelector("#lbl-total");

        let currentHotel = null;
        let selectedRoomRate = 0;

        hotelSelect.addEventListener("change", () => {
            const hId = hotelSelect.value;
            currentHotel = hotels.find(h => h.id === hId);
            if (!currentHotel) return;

            roomSelect.disabled = false;
            roomSelect.innerHTML = `<option value="" disabled selected>Choose room tier...</option>` + 
                currentHotel.rooms.map(r => `
                    <option value="${r.type}" data-price="${r.price}" ${r.available === 0 ? 'disabled' : ''}>
                        ${r.type} ($${r.price}/night) ${r.available === 0 ? '- SOLD OUT' : ''}
                    </option>
                `).join('');
            
            recalculatePrice();
        });

        roomSelect.addEventListener("change", () => {
            const option = roomSelect.options[roomSelect.selectedIndex];
            selectedRoomRate = parseFloat(option.getAttribute("data-price")) || 0;
            recalculatePrice();
        });

        checkInInput.addEventListener("change", () => {
            checkOutInput.min = checkInInput.value;
            recalculatePrice();
        });
        checkOutInput.addEventListener("change", recalculatePrice);

        function recalculatePrice() {
            const inDate = new Date(checkInInput.value);
            const outDate = new Date(checkOutInput.value);
            
            if (selectedRoomRate > 0 && checkInInput.value && checkOutInput.value && outDate > inDate) {
                const diffTime = Math.abs(outDate - inDate);
                const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
                const total = diffDays * selectedRoomRate;

                lblRate.innerText = `$${selectedRoomRate.toFixed(2)}`;
                lblNights.innerText = diffDays;
                lblTotal.innerText = `$${total.toFixed(2)}`;
                priceDiv.style.display = "block";
            } else {
                priceDiv.style.display = "none";
            }
        }

        // Submitting checkout securely
        card.querySelector("#chat-booking-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const submitBtn = card.querySelector("#btn-submit-booking");
            submitBtn.disabled = true;
            submitBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Processing Secure Payment...`;

            // Dates check
            const inDate = new Date(checkInInput.value);
            const outDate = new Date(checkOutInput.value);
            const diffDays = Math.ceil(Math.abs(outDate - inDate) / (1000 * 60 * 60 * 24));
            const total = diffDays * selectedRoomRate;

            const payload = {
                hotel_id: hotelSelect.value,
                room_type: roomSelect.value,
                guest_name: card.querySelector("#form-guest-name").value,
                guest_email: card.querySelector("#form-guest-email").value,
                check_in: checkInInput.value,
                check_out: checkOutInput.value,
                card_number: card.querySelector("#form-card-num").value,
                card_expiry: card.querySelector("#form-card-exp").value,
                cvv: card.querySelector("#form-card-cvv").value,
                amount: total
            };

            try {
                const res = await fetch(`${API_HOST}/api/booking`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });

                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || "Payment Failed");
                }

                // Success
                card.remove(); // Remove active form card
                appendMessage("bot", `✅ **Reservation Confirmed!** Ref: **${data.booking.id}**`);
                renderReceiptCard(data.booking, "success");
            } catch (err) {
                console.error("Booking failed:", err);
                appendMessage("bot", `❌ **Booking Error:** ${err.message}. Please verify card details and retry.`);
                submitBtn.disabled = false;
                submitBtn.innerHTML = `<i class="fa-solid fa-credit-card"></i> Pay & Confirm Reservation`;
            }
        });
    }

    function renderBookingIdInputCard(actionType) {
        const container = document.getElementById("widget-messages-container");
        const card = document.createElement("div");
        card.className = "chat-form-card";
        card.innerHTML = `
            <h5><i class="fa-solid fa-file-signature"></i> Verification Required</h5>
            <form id="chat-booking-id-form">
                <div class="chat-form-group">
                    <label>Booking Reference (BK-XXXXXX)</label>
                    <input type="text" placeholder="BK-8F32A1" id="form-booking-ref" required style="text-transform: uppercase;">
                </div>
                <button type="submit" class="btn-form-submit">
                    ${actionType === "upgrade" ? '<i class="fa-solid fa-circle-arrow-up"></i> Apply Room Upgrade' : '<i class="fa-solid fa-ban"></i> Request Cancellation'}
                </button>
            </form>
        `;
        container.appendChild(card);
        container.scrollTop = container.scrollHeight;

        card.querySelector("#chat-booking-id-form").addEventListener("submit", (e) => {
            e.preventDefault();
            const ref = card.querySelector("#form-booking-ref").value.trim().toUpperCase();
            card.remove();
            
            if (actionType === "upgrade") {
                sendMessageToAgent(`Apply upgrade to ${ref}`);
            } else {
                sendMessageToAgent(`Cancel booking ${ref}`);
            }
        });
    }

    function renderReceiptCard(booking, type) {
        const container = document.getElementById("widget-messages-container");
        const card = document.createElement("div");
        
        if (type === "success" || type === "upgrade") {
            card.className = "action-receipt";
            const isUpgrade = type === "upgrade";
            card.innerHTML = `
                <div class="receipt-header success">
                    <i class="fa-solid fa-circle-check"></i> ${isUpgrade ? 'Upgraded Stay Receipt' : 'Stay Confirmed'}
                </div>
                <div class="receipt-details">
                    <div><strong>Booking ID:</strong> ${booking.id}</div>
                    <div><strong>Guest:</strong> ${booking.guest_name}</div>
                    <div><strong>Hotel:</strong> ${booking.hotel_name}</div>
                    <div><strong>Room Tier:</strong> ${booking.room_type} ${booking.upgrade ? '<span style="color:#cfa15c; font-weight:700;">(Free Upgrade!)</span>' : ''}</div>
                    <div><strong>Period:</strong> ${booking.check_in} to ${booking.check_out}</div>
                    <div><strong>Total Paid:</strong> $${booking.price.toFixed(2)}</div>
                </div>
                <a href="/api/admin/download-ics/${booking.id}" class="btn-receipt-action" target="_blank">
                    <i class="fa-solid fa-calendar-arrow-down"></i> Add to Calendar (.ics)
                </a>
            `;
        } else {
            card.className = "action-receipt cancelled";
            card.innerHTML = `
                <div class="receipt-header cancelled">
                    <i class="fa-solid fa-circle-xmark"></i> Reservation Cancelled
                </div>
                <div class="receipt-details">
                    <div><strong>Booking ID:</strong> ${booking.id}</div>
                    <div><strong>Guest:</strong> ${booking.guest_name}</div>
                    <div><strong>Hotel:</strong> ${booking.hotel_name}</div>
                    <div><strong>Status:</strong> Cancelled & Refunded</div>
                </div>
            `;
        }
        
        container.appendChild(card);
        container.scrollTop = container.scrollHeight;
    }

    // Expose control global functions
    window.bookingWidget = {
        openChat: openChat,
        sendMessageToAgent: sendMessageToAgent
    };
})();
