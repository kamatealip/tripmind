const tripForm = document.getElementById("tripForm");
const loadSampleBtn = document.getElementById("loadSampleBtn");
const resetBtn = document.getElementById("resetBtn");

const planTitle = document.getElementById("planTitle");
const planSummary = document.getElementById("planSummary");
const statusBadge = document.getElementById("statusBadge");
const highlightList = document.getElementById("highlightList");
const itineraryList = document.getElementById("itineraryList");
const hotelList = document.getElementById("hotelList");
const flightSnapshot = document.getElementById("flightSnapshot");
const researchNotes = document.getElementById("researchNotes");
const savedTripsList = document.getElementById("savedTripsList");
const realSpotsList = document.getElementById("realSpotsList");
const smartRouteText = document.getElementById("smartRouteText");
const tripTipsList = document.getElementById("tripTipsList");
const researchProgressBar = document.getElementById("researchProgressBar");
const researchProgressLabel = document.getElementById("researchProgressLabel");
const agentStateText = document.getElementById("agentStateText");

const routeStat = document.getElementById("routeStat");
const durationStat = document.getElementById("durationStat");
const travelersStat = document.getElementById("travelersStat");
const budgetStat = document.getElementById("budgetStat");

const sampleTrip = {
  origin: "Dhaka",
  destination: "Japan",
  travel_dates: "April 12 - April 20",
  duration_days: 9,
  travelers: 2,
  interests: "culture, food, nature",
  budget: "mid-range",
  style: "balanced",
};

function populateForm(data) {
  document.getElementById("origin").value = data.origin || "";
  document.getElementById("destination").value = data.destination || "";
  document.getElementById("travel_dates").value = data.travel_dates || "";
  document.getElementById("duration_days").value = data.duration_days || 5;
  document.getElementById("travelers").value = data.travelers || 2;
  document.getElementById("interests").value =
    data.interests || "culture, food, nature";
  document.getElementById("budget").value = data.budget || "mid-range";
  document.getElementById("style").value = data.style || "balanced";
}

function renderHighlights(items = []) {
  highlightList.innerHTML = "";
  items.forEach((item) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = item;
    highlightList.appendChild(chip);
  });
}

function renderItinerary(items = []) {
  itineraryList.innerHTML = "";

  if (!items.length) {
    itineraryList.innerHTML =
      '<p class="muted-text">No itinerary available yet.</p>';
    return;
  }

  items.forEach((dayPlan) => {
    const item = document.createElement("article");
    item.className = "itinerary-item";

    const dayTag = document.createElement("div");
    dayTag.className = "day-tag";
    dayTag.textContent = `Day ${dayPlan.day}`;

    const title = document.createElement("h4");
    title.textContent = dayPlan.title;

    const list = document.createElement("ul");
    (dayPlan.activities || []).forEach((activity) => {
      const listItem = document.createElement("li");
      listItem.textContent = activity;
      list.appendChild(listItem);
    });

    item.appendChild(dayTag);
    item.appendChild(title);
    item.appendChild(list);
    itineraryList.appendChild(item);
  });
}

function renderHotels(items = []) {
  hotelList.innerHTML = "";

  if (!items.length) {
    hotelList.innerHTML = '<p class="muted-text">No hotel suggestions yet.</p>';
    return;
  }

  items.forEach((hotel) => {
    const item = document.createElement("article");
    item.className = "hotel-item";

    const title = document.createElement("h4");
    title.textContent = hotel.name;

    const meta = document.createElement("div");
    meta.className = "hotel-meta";
    meta.innerHTML = `<span>${hotel.area}</span><span class="tag">${hotel.tag}</span><strong>${hotel.price}</strong>`;

    item.appendChild(title);
    item.appendChild(meta);
    hotelList.appendChild(item);
  });
}

function renderRealSpots(items = []) {
  realSpotsList.innerHTML = "";

  if (!items.length) {
    realSpotsList.innerHTML =
      '<p class="muted-text">No real spot recommendations yet.</p>';
    return;
  }

  items.forEach((spot) => {
    const item = document.createElement("article");
    item.className = "real-spot-item";

    const heading = document.createElement("h4");
    heading.textContent = spot.name;

    const meta = document.createElement("div");
    meta.className = "spot-meta";
    meta.textContent = `${spot.area} — ${spot.reason}`;

    item.appendChild(heading);
    item.appendChild(meta);
    realSpotsList.appendChild(item);
  });
}

function renderTripTips(items = []) {
  tripTipsList.innerHTML = "";

  if (!items.length) {
    tripTipsList.innerHTML = '<li class="muted-text">No trip tips yet.</li>';
    return;
  }

  items.forEach((tip) => {
    const item = document.createElement("li");
    item.textContent = tip;
    tripTipsList.appendChild(item);
  });
}

function setStatus(label) {
  statusBadge.textContent = label;
}

function setProgress(
  progress = {
    current: 0,
    target: 5,
    percent: 0,
    label: "Waiting for research",
  },
) {
  researchProgressBar.style.width = `${Math.max(0, Math.min(100, progress.percent || 0))}%`;
  researchProgressLabel.textContent = `${progress.current ?? 0} / ${progress.target ?? 5}`;
  agentStateText.textContent =
    progress.label || "Researching the best route and experiences";
}

function renderSavedTrips(trips = []) {
  savedTripsList.innerHTML = "";

  if (!trips.length) {
    savedTripsList.innerHTML = '<p class="muted-text">No saved trips yet.</p>';
    return;
  }

  trips.forEach((trip) => {
    const item = document.createElement("article");
    item.className = "saved-trip-item";

    const header = document.createElement("div");
    header.className = "trip-header";

    const titleWrap = document.createElement("div");
    titleWrap.innerHTML = `<h4>${trip.destination}</h4><p class="muted-text">${trip.travel_dates || "Flexible dates"}</p>`;

    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Load";
    button.addEventListener("click", () => {
      populateForm(trip);
      renderTripState(trip);
    });

    header.appendChild(titleWrap);
    header.appendChild(button);

    item.appendChild(header);
    savedTripsList.appendChild(item);
  });
}

function renderTripState(data) {
  const routeLabel = `${data.origin || "Origin"} → ${data.destination || "Destination"}`;
  planTitle.textContent = data.title || "Your travel plan";
  planSummary.textContent = data.summary || "Your travel plan is ready.";
  routeStat.textContent = routeLabel;
  durationStat.textContent = `${data.duration_days || 0} days`;
  travelersStat.textContent = String(data.travelers || 1);
  budgetStat.textContent = data.budget || "Mid-range";

  renderHighlights(data.highlights || []);
  renderItinerary(data.itinerary || []);
  renderHotels(data.hotel_recommendations || []);
  renderRealSpots(data.real_spots || []);
  renderTripTips(data.trip_tips || []);
  smartRouteText.textContent =
    data.smart_route || "Your best route logic will appear here.";
  flightSnapshot.textContent =
    data.flight_snapshot || "No flight data available.";
  researchNotes.textContent =
    data.research_notes || "No research notes available right now.";
  setProgress(
    data.research_progress || {
      current: 5,
      target: 5,
      percent: 100,
      label: data.agent_state || "Trip plan is ready.",
    },
  );
  setStatus(data.status || "Ready");
}

async function fetchSavedTrips() {
  try {
    const response = await fetch("/api/trips");
    if (!response.ok) return;
    const trips = await response.json();
    renderSavedTrips(trips);
  } catch (error) {
    console.error("Failed to load saved trips", error);
  }
}

async function generatePlan(event) {
  event.preventDefault();

  const payload = {
    origin: document.getElementById("origin").value,
    destination: document.getElementById("destination").value,
    travel_dates: document.getElementById("travel_dates").value,
    duration_days: Number(document.getElementById("duration_days").value || 5),
    travelers: Number(document.getElementById("travelers").value || 2),
    interests: document.getElementById("interests").value,
    budget: document.getElementById("budget").value,
    style: document.getElementById("style").value,
  };

  if (!payload.destination.trim()) {
    setStatus("Missing destination");
    planSummary.textContent = "Please add a destination to build a trip plan.";
    return;
  }

  setStatus("Planning...");
  setProgress({
    current: 1,
    target: 5,
    percent: 20,
    label: "Checking your route, timing, and travel style",
  });

  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Unable to generate a trip plan.");
    }

    setProgress({
      current: 3,
      target: 5,
      percent: 65,
      label: "Comparing stays, neighborhoods, and the best route",
    });
    renderTripState(data);
    fetchSavedTrips();
  } catch (error) {
    setStatus("Error");
    planSummary.textContent =
      error.message || "Something went wrong while generating your trip plan.";
    flightSnapshot.textContent = "No flights fetched yet.";
    researchNotes.textContent =
      "The trip planner could not generate details at this moment.";
  }
}

loadSampleBtn.addEventListener("click", () => {
  populateForm(sampleTrip);
  tripForm.dispatchEvent(new Event("submit"));
});

resetBtn.addEventListener("click", () => {
  tripForm.reset();
  document.getElementById("origin").value = "Dhaka";
  document.getElementById("duration_days").value = 5;
  document.getElementById("travelers").value = 2;
  document.getElementById("budget").value = "mid-range";
  document.getElementById("style").value = "balanced";
  document.getElementById("interests").value = "culture, food, nature";
  setStatus("Ready");
  planTitle.textContent = "Your travel plan";
  planSummary.textContent =
    "Start with a destination and let TripMind map out a balanced, memorable route with practical travel ideas.";
  routeStat.textContent = "—";
  durationStat.textContent = "—";
  travelersStat.textContent = "—";
  budgetStat.textContent = "—";
  renderHighlights([]);
  renderItinerary([]);
  renderHotels([]);
  renderRealSpots([]);
  renderTripTips([]);
  smartRouteText.textContent = "Your best route logic will appear here.";
  flightSnapshot.textContent = "No flights fetched yet.";
  researchNotes.textContent = "Your trip insights will appear here.";
  setProgress({
    current: 0,
    target: 5,
    percent: 0,
    label: "Waiting for your next trip request.",
  });
});

tripForm.addEventListener("submit", generatePlan);
fetchSavedTrips();
