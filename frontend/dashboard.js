// Aether Staff Operations Dashboard Controller
const API_HOST = "";
let allSessions = [];
let activeSessionId = null;
let activeSessionTimer = null;
let mainPollInterval = null;

document.addEventListener("DOMContentLoaded", () => {
    // Start main dashboard poll
    pollDashboardData();
    mainPollInterval = setInterval(pollDashboardData, 3000);
    
    // Setup enter key listener on reply input
    document.getElementById("workspace-panel").addEventListener("keypress", (e) => {
        if (e.target.id === "active-reply-input" && e.key === "Enter") {
            sendHumanReply();
        }
    });
});

async function pollDashboardData() {
    try {
        // 1. Fetch Sessions
        const res = await fetch(`${API_HOST}/api/admin/sessions`);
        if (!res.ok) throw new Error("Could not fetch sessions");
        allSessions = await res.json();
        
        // 2. Fetch Hotels for Inventory
        const hotelsRes = await fetch(`${API_HOST}/api/hotels`);
        let hotels = [];
        if (hotelsRes.ok) {
            hotels = await hotelsRes.json();
            renderInventory(hotels);
        }

        renderSessionsLists();
        updateStats(hotels);
    } catch (err) {
        console.error("Dashboard poll error:", err);
    }
}

function updateStats(hotels) {
    // Calculate total bookings (we can count from sessions or aggregate)
    let bookingsCount = 0;
    
    // Extract unique booking IDs from all chat logs to estimate total bookings
    const uniqueBookings = new Set();
    allSessions.forEach(s => {
        s.history.forEach(h => {
            const matches = h.message.match(/BK-[A-Z0-9]{6}/g);
            if (matches) matches.forEach(m => uniqueBookings.add(m));
        });
    });
    bookingsCount = uniqueBookings.size;
    document.getElementById("stat-total-bookings").innerText = bookingsCount;

    // Handoff Queue Count
    const handoffQueue = allSessions.filter(s => s.status === "human");
    const handoffCount = handoffQueue.length;
    
    const countElement = document.getElementById("stat-handoff-count");
    const indicatorCard = document.getElementById("queue-indicator-card");
    
    countElement.innerText = handoffCount;
    if (handoffCount > 0) {
        indicatorCard.classList.add("active-alert");
    } else {
        indicatorCard.classList.remove("active-alert");
    }
}

function renderInventory(hotels) {
    const tbody = document.getElementById("inventory-tbody");
    if (!tbody) return;

    tbody.innerHTML = hotels.map(hotel => {
        return hotel.rooms.map(room => `
            <tr>
                <td><strong>${hotel.name}</strong></td>
                <td>${room.type}</td>
                <td>$${room.price}</td>
                <td>
                    <span class="status-badge" style="background: ${room.available > 0 ? 'rgba(16,185,129,0.1)' : 'rgba(239,68,68,0.1)'}; color: ${room.available > 0 ? '#10b981' : '#ef4444'};">
                        ${room.available} available
                    </span>
                </td>
            </tr>
        `).join('');
    }).join('');
}

function renderSessionsLists() {
    const queueContainer = document.getElementById("queue-container");
    const allSessionsContainer = document.getElementById("all-sessions-container");

    const handoffSessions = allSessions.filter(s => s.status === "human");
    const botSessions = allSessions.filter(s => s.status !== "human");

    // Render Handoff Queue
    if (handoffSessions.length === 0) {
        queueContainer.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-circle-check" style="color: #10b981;"></i>
                <p>All quiet. AI is handling all guest sessions.</p>
            </div>
        `;
    } else {
        queueContainer.innerHTML = handoffSessions.map(s => {
            const lastMessage = s.history.length > 0 ? s.history[s.history.length - 1].message : "No messages";
            const lastActiveTime = new Date(s.last_active).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            const isActive = s.session_id === activeSessionId ? "active" : "";
            
            return `
                <div class="queue-item urgent ${isActive}" onclick="selectSession('${s.session_id}')">
                    <div class="queue-item-header">
                        <span class="queue-item-title">${s.session_id}</span>
                        <span class="queue-badge wait">HELP REQUIRED</span>
                    </div>
                    <div class="queue-item-reason">${lastMessage}</div>
                    <span class="queue-item-time">${lastActiveTime}</span>
                </div>
            `;
        }).join('');
    }

    // Render Active AI monitored list
    if (botSessions.length === 0) {
        allSessionsContainer.innerHTML = `
            <p style="font-size:12px; color: var(--text-muted); text-align:center;">No other active sessions.</p>
        `;
    } else {
        allSessionsContainer.innerHTML = botSessions.map(s => {
            const lastMessage = s.history.length > 0 ? s.history[s.history.length - 1].message : "No messages";
            const lastActiveTime = new Date(s.last_active).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            const isActive = s.session_id === activeSessionId ? "active" : "";
            
            return `
                <div class="queue-item ${isActive}" onclick="selectSession('${s.session_id}')">
                    <div class="queue-item-header">
                        <span class="queue-item-title">${s.session_id}</span>
                        <span class="queue-badge ai">AI ASSISTANT</span>
                    </div>
                    <div class="queue-item-reason">${lastMessage}</div>
                    <span class="queue-item-time">${lastActiveTime}</span>
                </div>
            `;
        }).join('');
    }
}

async function selectSession(sessionId) {
    activeSessionId = sessionId;
    
    // Toggle Viewports
    document.getElementById("workspace-empty-view").style.display = "none";
    document.getElementById("workspace-active-view").style.display = "grid";
    
    // Refresh Sidebar highlights
    renderSessionsLists();
    
    // Fetch individual details
    await refreshActiveChatWorkspace();
    
    // Trigger loop to refresh chat panel quickly
    if (activeSessionTimer) clearInterval(activeSessionTimer);
    activeSessionTimer = setInterval(refreshActiveChatWorkspace, 2000);
}

async function refreshActiveChatWorkspace() {
    if (!activeSessionId) return;
    
    try {
        const res = await fetch(`${API_HOST}/api/admin/sessions/${activeSessionId}`);
        if (!res.ok) throw new Error("Could not load session details");
        const session = await res.json();
        
        // Update Title & Meta
        document.getElementById("active-session-title").innerText = `Guest Workspace`;
        document.getElementById("active-session-meta").innerText = `Session ID: ${session.session_id}`;
        
        // Update Handoff reason
        const reasonBox = document.getElementById("active-handoff-reason");
        if (session.status === "human") {
            reasonBox.innerText = `Flagged for human assistance: User requested support or query is complex.`;
            reasonBox.style.background = "rgba(99, 102, 241, 0.1)";
            reasonBox.style.color = "#a5b4fc";
        } else {
            reasonBox.innerText = "Monitoring: AI Agent is handling this conversation.";
            reasonBox.style.background = "rgba(16, 185, 129, 0.1)";
            reasonBox.style.color = "#a7f3d0";
        }
        
        // Render history logs
        const msgContainer = document.getElementById("active-messages-container");
        const isAtBottom = msgContainer.scrollHeight - msgContainer.clientHeight <= msgContainer.scrollTop + 50;
        
        msgContainer.innerHTML = session.history.map(msg => {
            const senderName = msg.sender === "user" ? "GUEST" : (msg.sender === "human" ? "YOU (Human)" : "AETHER AI");
            return `
                <div class="db-bubble-wrapper ${msg.sender}">
                    <span class="db-bubble-sender">${senderName}</span>
                    <div class="db-bubble">
                        ${msg.message.replace(/\n/g, "<br>")}
                    </div>
                </div>
            `;
        }).join('');
        
        if (isAtBottom) {
            msgContainer.scrollTop = msgContainer.scrollHeight;
        }

        // Try to scan for Booking Reference BK-XXXXXX in this chat session
        let foundBookingId = null;
        for (let i = session.history.length - 1; i >= 0; i--) {
            const matches = session.history[i].message.match(/BK-[A-Z0-9]{6}/);
            if (matches) {
                foundBookingId = matches[0];
                break;
            }
        }
        
        if (foundBookingId) {
            loadAssociatedBooking(foundBookingId);
        } else {
            document.getElementById("associated-booking-box").style.display = "none";
            document.getElementById("no-booking-box").style.display = "block";
        }
        
    } catch (err) {
        console.error("Workspace refresh error:", err);
    }
}

let loadedBookingId = null;
async function loadAssociatedBooking(bookingId) {
    if (loadedBookingId === bookingId) return; // Prevent redrawing same details
    
    try {
        const res = await fetch(`${API_HOST}/api/booking/${bookingId}`);
        if (!res.ok) return;
        const booking = await res.json();
        
        loadedBookingId = bookingId;
        
        document.getElementById("lbl-bk-name").innerText = booking.guest_name;
        document.getElementById("lbl-bk-hotel").innerText = booking.hotel_name;
        document.getElementById("lbl-bk-room").innerText = booking.room_type;
        document.getElementById("lbl-bk-price").innerText = `$${booking.price.toFixed(2)}`;
        document.getElementById("lbl-bk-dates").innerText = `${booking.check_in} to ${booking.check_out}`;
        
        const statusLbl = document.getElementById("lbl-bk-status");
        statusLbl.innerText = booking.status.toUpperCase();
        if (booking.status === "cancelled") {
            statusLbl.className = "status-badge cancelled";
            document.getElementById("btn-manual-upgrade").disabled = true;
            document.getElementById("btn-manual-cancel").disabled = true;
        } else {
            statusLbl.className = "status-badge";
            document.getElementById("btn-manual-upgrade").disabled = false;
            document.getElementById("btn-manual-cancel").disabled = false;
        }
        
        // Show panel
        document.getElementById("associated-booking-box").style.display = "block";
        document.getElementById("no-booking-box").style.display = "none";
    } catch (e) {
        console.error(e);
    }
}

async function sendHumanReply() {
    const input = document.getElementById("active-reply-input");
    const text = input.value.trim();
    if (!text || !activeSessionId) return;
    
    input.value = "";
    
    try {
        const res = await fetch(`${API_HOST}/api/admin/sessions/${activeSessionId}/message`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text })
        });
        
        if (res.ok) {
            refreshActiveChatWorkspace();
        }
    } catch (e) {
        console.error(e);
    }
}

async function resolveActiveSession() {
    if (!activeSessionId) return;
    
    try {
        const res = await fetch(`${API_HOST}/api/admin/sessions/${activeSessionId}/resolve`, {
            method: "POST"
        });
        
        if (res.ok) {
            if (activeSessionTimer) clearInterval(activeSessionTimer);
            activeSessionId = null;
            loadedBookingId = null;
            
            document.getElementById("workspace-empty-view").style.display = "flex";
            document.getElementById("workspace-active-view").style.display = "none";
            
            pollDashboardData();
        }
    } catch (e) {
        console.error(e);
    }
}

async function manualUpgrade() {
    if (!loadedBookingId) return;
    
    if (confirm(`Are you sure you want to execute a room upgrade for Booking ${loadedBookingId}?`)) {
        try {
            const res = await fetch(`${API_HOST}/api/booking/${loadedBookingId}/upgrade`, {
                method: "POST"
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Upgrade failed");
            
            alert(`🎉 Success! Booking upgraded to ${data.booking.room_type}`);
            loadedBookingId = null; // Force reload details
            refreshActiveChatWorkspace();
        } catch (err) {
            alert(`Error: ${err.message}`);
        }
    }
}

async function manualCancel() {
    if (!loadedBookingId) return;
    
    if (confirm(`Are you sure you want to CANCEL Booking ${loadedBookingId}?`)) {
        try {
            const res = await fetch(`${API_HOST}/api/booking/${loadedBookingId}/cancel`, {
                method: "POST"
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Cancellation failed");
            
            alert(`⚠️ Booking ${loadedBookingId} has been cancelled.`);
            loadedBookingId = null; // Force reload details
            refreshActiveChatWorkspace();
        } catch (err) {
            alert(`Error: ${err.message}`);
        }
    }
}
