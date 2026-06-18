// Aether Homepage Controller
let hotelsData = [];

document.addEventListener("DOMContentLoaded", () => {
    fetchHotels();
});

async function fetchHotels() {
    const container = document.getElementById("hotels-container");
    try {
        const res = await fetch("/api/hotels");
        if (!res.ok) throw new Error("Failed to fetch hotels");
        hotelsData = await res.json();
        renderHotels(hotelsData);
    } catch (error) {
        console.error("Error loading hotels:", error);
        container.innerHTML = `
            <div class="loader-container">
                <i class="fa-solid fa-circle-exclamation" style="font-size: 40px; color: #ef4444;"></i>
                <p>Unable to load luxury properties. Please check if the backend server is running.</p>
            </div>
        `;
    }
}

function renderHotels(hotels) {
    const container = document.getElementById("hotels-container");
    if (hotels.length === 0) {
        container.innerHTML = `
            <div class="loader-container">
                <p>No luxury properties found matching your search.</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = hotels.map(hotel => {
        const roomsHtml = hotel.rooms.map(room => `
            <div class="room-row">
                <span class="room-name">${room.type} <span style="font-size: 11px; color: #64748b;">(Cap: ${room.capacity})</span></span>
                <span class="room-price">$${room.price} <span>/ night</span></span>
            </div>
        `).join('');
        
        return `
            <div class="hotel-card" id="hotel-${hotel.id}">
                <div class="card-img-wrapper">
                    <img src="${hotel.image}" alt="${hotel.name}">
                    <div class="hotel-rating"><i class="fa-solid fa-star"></i> ${hotel.rating}</div>
                </div>
                <div class="card-body">
                    <div class="card-location"><i class="fa-solid fa-location-dot"></i> ${hotel.location}</div>
                    <h3>${hotel.name}</h3>
                    <p>${hotel.description}</p>
                    <div class="rooms-list">
                        <h4 style="font-size: 12px; text-transform: uppercase; color: #cfa15c; margin-bottom: 8px; font-weight: 700; letter-spacing: 1px;">Rates & Categories</h4>
                        ${roomsHtml}
                    </div>
                </div>
                <div class="card-footer">
                    <button class="btn-card" onclick="startBookingWidget('${hotel.id}', '${hotel.name}')">
                        <i class="fa-solid fa-calendar-plus"></i> Reserve via AI Assistant
                    </button>
                </div>
            </div>
        `;
    }).join('');
}

function searchDestinations() {
    const query = document.getElementById("search-destination").value.toLowerCase().trim();
    if (!query) {
        renderHotels(hotelsData);
        return;
    }
    
    const filtered = hotelsData.filter(hotel => 
        hotel.name.toLowerCase().includes(query) || 
        hotel.location.toLowerCase().includes(query) ||
        hotel.description.toLowerCase().includes(query)
    );
    renderHotels(filtered);
    
    // Smooth scroll to destinations
    document.getElementById("destinations").scrollIntoView({ behavior: 'smooth' });
}

// Triggers the widget and formats the booking prompt
function startBookingWidget(hotelId, hotelName) {
    if (window.bookingWidget) {
        window.bookingWidget.openChat();
        window.bookingWidget.sendMessageToAgent(`I would like to book a stay at ${hotelName}`);
    }
}
