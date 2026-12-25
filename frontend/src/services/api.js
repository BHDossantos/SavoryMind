// In production call the backend directly from the browser (no Next.js proxy needed).
// NEXT_PUBLIC_API_URL must be set at build time (Cloud Run / GitHub Actions) → https://api.savorymind.net.
// In local dev the proxy rewrite forwards /backend/* → localhost:8000.
const PROD_API = process.env.NEXT_PUBLIC_API_URL || "https://api.savorymind.net";

function getBaseUrl() {
  if (typeof window === "undefined") return "/backend"; // SSR fallback (unused for auth)
  const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
  return isLocal ? "/backend" : PROD_API;
}

// In-memory access token. Lives only for the lifetime of this JS context, so
// XSS cannot persist a stolen token across page reloads (unlike localStorage).
// AuthContext repopulates this on mount via /api/auth/refresh, which uses the
// httpOnly refresh cookie that JS cannot read.
let _accessToken = null;
let _onUnauthenticated = null;

export function setAccessToken(token) {
  _accessToken = token || null;
}

export function getAccessToken() {
  return _accessToken;
}

// AuthContext registers a callback for when refresh fails (cookie missing or
// rejected). Default = redirect to /login.
export function setUnauthenticatedHandler(fn) {
  _onUnauthenticated = fn;
}

let _refreshInFlight = null;

async function tryRefresh() {
  // Coalesce concurrent 401s — if 5 requests fail at once, only one /refresh
  // call is made and they all wait on the same promise.
  if (_refreshInFlight) return _refreshInFlight;

  const BASE_URL = getBaseUrl();
  _refreshInFlight = (async () => {
    try {
      const res = await fetch(`${BASE_URL}/api/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
      });
      if (!res.ok) return null;
      const data = await res.json();
      _accessToken = data.access_token;
      return data;
    } catch {
      return null;
    } finally {
      _refreshInFlight = null;
    }
  })();
  return _refreshInFlight;
}

async function request(path, options = {}, _attempt = 0, _didRefresh = false) {
  const BASE_URL = getBaseUrl();
  const headers = { "Content-Type": "application/json", ...options.headers };
  if (_accessToken) headers["Authorization"] = `Bearer ${_accessToken}`;

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers,
      // Send the refresh cookie on every request so /auth/refresh works and
      // the browser keeps it across navigations. Required by the
      // allow_credentials=True backend CORS policy.
      credentials: "include",
    });
  } catch (networkErr) {
    // A network failure can occur after the server commits a write. Replaying
    // it may create another booking, checkout, or message. Only retry reads;
    // writes need server-backed idempotency before they can be retried safely.
    const isRead = ["GET", "HEAD"].includes((options.method || "GET").toUpperCase());
    if (isRead && _attempt < 3) {
      await new Promise((r) => setTimeout(r, [3000, 6000, 12000][_attempt]));
      return request(path, options, _attempt + 1, _didRefresh);
    }
    if (!isRead) {
      throw new Error("We couldn't confirm the result. Check whether your change completed before trying again.");
    }
    throw new Error("Server is unreachable. It may still be starting up — please wait a moment and try again.");
  }

  // 401 = expired/invalid access token. Try to refresh once via the httpOnly
  // refresh cookie, then retry the original request. If refresh fails, the
  // user really is logged out.
  // Auth endpoints are excluded — refreshing on a failed login would mask the
  // real "wrong password" error.
  const isAuthEndpoint =
    path.startsWith("/api/auth/login") ||
    path.startsWith("/api/auth/register") ||
    path.startsWith("/api/auth/social") ||
    path.startsWith("/api/auth/google") ||
    path.startsWith("/api/auth/refresh") ||
    path.startsWith("/api/auth/logout");

  if (res.status === 401 && !isAuthEndpoint && !_didRefresh) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return request(path, options, _attempt, true);
    }
    // Refresh failed → user is logged out
    _accessToken = null;
    if (_onUnauthenticated) {
      _onUnauthenticated();
    } else if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw new Error("Session expired. Please log in again.");
  }

  if (res.status === 204) return null;

  if (!res.ok) {
    let errMsg = `Request failed: ${res.status}`;
    try {
      const text = await res.text();
      if (text) {
        try { errMsg = JSON.parse(text).detail || errMsg; } catch { errMsg = text || errMsg; }
      }
    } catch {}
    throw new Error(errMsg);
  }
  return res.json();
}

export const api = {
  // Auth
  register: (data) => request("/api/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data) => request("/api/auth/login", { method: "POST", body: JSON.stringify(data) }),
  refresh: () => request("/api/auth/refresh", { method: "POST" }),
  logout: () => request("/api/auth/logout", { method: "POST" }),
  getMe: () => request("/api/auth/me"),
  updateProfile: (data) => request("/api/auth/profile", { method: "PATCH", body: JSON.stringify(data) }),
  getMenuBroadcastStats: () => request("/api/restaurant/menu-broadcasts/stats"),
  getActionPlan: () => request("/api/restaurant/action-plan"),
  getTrending: () => request("/api/restaurant/trending"),
  // AI-OS surfaces
  getCommandCenter: () => request("/api/restaurant/command-center"),
  getHealthScore: () => request("/api/restaurant/health-score"),
  getDigitalTwin: () => request("/api/restaurant/digital-twin"),
  getReservationsForecast: () => request("/api/restaurant/forecast/reservations"),
  getInventoryForecast: () => request("/api/restaurant/forecast/inventory"),
  getMarketingTriggers: () => request("/api/restaurant/marketing/triggers"),
  markMarketingTrigger: (id, status) => request(`/api/restaurant/marketing/triggers/${id}/${status}`, { method: "POST" }),
  getMlSuggestions: () => request("/api/consumer/ml-suggestions"),
  generateCampaign: (body) => request("/api/restaurant/campaigns/generate", { method: "POST", body: JSON.stringify(body) }),
  draftReviewResponse: (id) => request(`/api/reviews/${id}/draft-response`, { method: "POST" }),
  saveReviewResponse: (id, response) => request(`/api/reviews/${id}/response`, { method: "PATCH", body: JSON.stringify({ response }) }),
  getCRMSegments: () => request("/api/restaurant/crm/segments"),
  getAtRiskGuests: () => request("/api/restaurant/crm/at-risk"),
  getCustomerTimeline: (id) => request(`/api/restaurant/crm/${id}/timeline`),
  draftWinback: (id, body) => request(`/api/restaurant/crm/${id}/winback`, { method: "POST", body: JSON.stringify(body) }),
  getLoyaltyRewards: () => request("/api/restaurant/loyalty/rewards"),
  createLoyaltyReward: (body) => request("/api/restaurant/loyalty/rewards", { method: "POST", body: JSON.stringify(body) }),
  updateLoyaltyReward: (id, body) => request(`/api/restaurant/loyalty/rewards/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteLoyaltyReward: (id) => request(`/api/restaurant/loyalty/rewards/${id}`, { method: "DELETE" }),
  getCustomerRewards: (customerId) => request(`/api/restaurant/loyalty/customers/${customerId}/available`),
  redeemReward: (customerId, rewardId) => request(`/api/restaurant/loyalty/customers/${customerId}/redeem`, { method: "POST", body: JSON.stringify({ reward_id: rewardId }) }),
  listSavedRestaurants: () => request("/api/consumer/saved-restaurants"),
  saveRestaurant: (id) => request(`/api/consumer/saved-restaurants/${id}`, { method: "POST" }),
  unsaveRestaurant: (id) => request(`/api/consumer/saved-restaurants/${id}`, { method: "DELETE" }),

  // Billing — consumer Premium subscription (Stripe)
  getBillingStatus: () => request("/api/billing/status"),
  createCheckout: () => request("/api/billing/checkout", { method: "POST" }),
  createBillingPortal: () => request("/api/billing/portal", { method: "POST" }),

  // Feature-flag entitlements — { tier, features: {feature: bool}, overrides: {} }.
  // Drives the sidebar "Altri strumenti" locks. Callers default to UNLOCKED on
  // failure so a fetch error never hard-blocks the owner.
  getEntitlements: () => request("/api/billing/entitlements"),

  // Restaurant €99/mo subscription
  getRestaurantBillingStatus: () => request("/api/billing/restaurant/status"),
  createRestaurantCheckout: (plan = "monthly") => request("/api/billing/restaurant/checkout", { method: "POST", body: JSON.stringify({ plan }) }),
  createRestaurantPortal: () => request("/api/billing/restaurant/portal", { method: "POST" }),

  // OAuth — Spotify (real Authorization Code flow)
  startSpotifyAuth: () => request("/api/oauth/spotify/start"),
  disconnectSpotify: () => request("/api/oauth/spotify/disconnect", { method: "POST" }),
  searchSpotify: (query, limit = 12) => request("/api/oauth/spotify/search", { method: "POST", body: JSON.stringify({ query, limit }) }),

  // Restaurant — Menu
  getDashboardStats: () => request("/api/menu/stats"),
  getMenuItems: (category) => request(`/api/menu/${category ? `?category=${category}` : ""}`),
  createMenuItem: (data) => request("/api/menu/", { method: "POST", body: JSON.stringify(data) }),
  updateMenuItem: (id, data) => request(`/api/menu/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteMenuItem: (id) => request(`/api/menu/${id}`, { method: "DELETE" }),
  getRecommendations: () => request("/api/menu/recommendations/all"),

  // Restaurant — Reviews
  getReviews: () => request("/api/reviews/"),
  getSentimentSummary: () => request("/api/reviews/summary"),
  // Aggregated theme summary across a restaurant's reviews — top
  // complaints / praise / themes / tone breakdown derived from Claude's
  // per-review extraction (sentiment_service.extract_themes). Empty
  // top_* lists when ANTHROPIC_API_KEY isn't set on the backend or no
  // reviews have been enriched yet.
  getReviewThemes: () => request("/api/reviews/themes"),
  createReview: (data) => request("/api/reviews/", { method: "POST", body: JSON.stringify(data) }),
  deleteReview: (id) => request(`/api/reviews/${id}`, { method: "DELETE" }),

  // Restaurant — Reports
  getReportsSummary: () => request("/api/reports/summary"),

  // Restaurant — Bookings
  getTodaySummary: () => request("/api/restaurant/bookings/today"),
  getBookings: (date) => request(`/api/restaurant/bookings${date ? `?filter_date=${date}` : ""}`),
  createBooking: (data) => request("/api/restaurant/bookings", { method: "POST", body: JSON.stringify(data) }),
  updateBooking: (id, data) => request(`/api/restaurant/bookings/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteBooking: (id) => request(`/api/restaurant/bookings/${id}`, { method: "DELETE" }),
  confirmBooking: (id) => request(`/api/restaurant/bookings/${id}/confirm`, { method: "PATCH" }),
  declineBooking: (id) => request(`/api/restaurant/bookings/${id}/decline`, { method: "PATCH" }),

  // Restaurant — Availability (for online bookings)
  getMyAvailability: () => request("/api/discover/my-availability"),
  updateMyAvailability: (data) => request("/api/discover/my-availability", { method: "PATCH", body: JSON.stringify(data) }),

  // Restaurant — CRM
  getCRMSummary: () => request("/api/restaurant/crm/summary"),
  getCustomers: (search) => request(`/api/restaurant/crm${search ? `?search=${encodeURIComponent(search)}` : ""}`),
  createCustomer: (data) => request("/api/restaurant/crm", { method: "POST", body: JSON.stringify(data) }),
  updateCustomer: (id, data) => request(`/api/restaurant/crm/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteCustomer: (id) => request(`/api/restaurant/crm/${id}`, { method: "DELETE" }),
  recordVisit: (id, spend) => request(`/api/restaurant/crm/${id}/visit?spend=${spend}`, { method: "POST" }),

  // Restaurant — Staff
  getStaffSummary: () => request("/api/restaurant/staff/summary"),
  getStaff: () => request("/api/restaurant/staff"),
  getStaffIntelligence: () => request("/api/restaurant/staff/intelligence"),
  getSchedule: (weekStart) => request(`/api/restaurant/schedule${weekStart ? `?week_start=${weekStart}` : ""}`),
  createShift: (body) => request("/api/restaurant/schedule/shifts", { method: "POST", body: JSON.stringify(body) }),
  deleteShift: (id) => request(`/api/restaurant/schedule/shifts/${id}`, { method: "DELETE" }),
  // Restaurant-side time clock (owner punches staff in/out). Distinct names
  // from the staff-portal self-service trio below — a duplicate key would let
  // the later definition silently shadow this one and break the schedule page.
  getRestaurantClockStatus: () => request("/api/restaurant/clock/status"),
  restaurantClockIn: (staffId) => request("/api/restaurant/clock/in", { method: "POST", body: JSON.stringify({ staff_id: staffId }) }),
  restaurantClockOut: (staffId, breakMinutes = 0) => request("/api/restaurant/clock/out", { method: "POST", body: JSON.stringify({ staff_id: staffId, break_minutes: breakMinutes }) }),
  getOpsTasks: () => request("/api/restaurant/operations/tasks"),
  createOpsTask: (body) => request("/api/restaurant/operations/tasks", { method: "POST", body: JSON.stringify(body) }),
  toggleOpsTask: (id, done) => request(`/api/restaurant/operations/tasks/${id}?done=${done}`, { method: "PATCH" }),
  deleteOpsTask: (id) => request(`/api/restaurant/operations/tasks/${id}`, { method: "DELETE" }),
  getChecklists: () => request("/api/restaurant/operations/checklists"),
  createChecklist: (body) => request("/api/restaurant/operations/checklists", { method: "POST", body: JSON.stringify(body) }),
  deleteChecklist: (id) => request(`/api/restaurant/operations/checklists/${id}`, { method: "DELETE" }),
  instantiateChecklist: (id) => request(`/api/restaurant/operations/checklists/${id}/instantiate`, { method: "POST" }),
  getPosStatus: () => request("/api/restaurant/pos/status"),
  startSquareConnect: () => request("/api/restaurant/pos/square/start"),
  syncPos: () => request("/api/restaurant/pos/sync", { method: "POST" }),
  disconnectPos: () => request("/api/restaurant/pos/disconnect", { method: "DELETE" }),
  createStaff: (data) => request("/api/restaurant/staff", { method: "POST", body: JSON.stringify(data) }),
  updateStaff: (id, data) => request(`/api/restaurant/staff/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteStaff: (id) => request(`/api/restaurant/staff/${id}`, { method: "DELETE" }),

  // Restaurant — Predictions
  getPredictions: () => request("/api/restaurant/predictions"),

  // Restaurant — Staff Coaching Engine (P2). Incidents are the primary data
  // source (quick-logged during service); plans are LLM/rule-generated,
  // owner-approved, and delivered. Restaurant JWT is auto-attached by request().
  logIncident: (body) => request("/api/coaching/incidents", { method: "POST", body: JSON.stringify(body) }),
  getIncidents: (staffId, days = 30) =>
    request(`/api/coaching/incidents?staff_id=${encodeURIComponent(staffId)}&days=${days}`),
  generateCoachingPlans: (staffId) =>
    request(`/api/coaching/plans/generate${staffId ? `?staff_id=${encodeURIComponent(staffId)}` : ""}`, { method: "POST" }),
  getCoachingPlans: (status) =>
    request(`/api/coaching/plans${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  approveCoachingPlan: (id) => request(`/api/coaching/plans/${id}/approve`, { method: "POST" }),
  approveAllCoachingPlans: () => request("/api/coaching/plans/approve-all", { method: "POST" }),
  getRecovered: () => request("/api/coaching/recovered"),
  updateStaffCoaching: (id, body) => request(`/api/coaching/staff/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  setStaffWhatsapp: (id, number) =>
    request(`/api/coaching/staff/${id}/whatsapp`, { method: "POST", body: JSON.stringify({ whatsapp_number: number }) }),

  // Restaurant — Loss Discovery ("money number in 15 minutes", P1)
  getLossAuditQuestions: () => request("/api/loss/audit-questions"),
  runLossEstimate: (body = {}) => request("/api/loss/estimate", { method: "POST", body: JSON.stringify(body) }),
  getLatestLoss: () => request("/api/loss/latest"),
  // Public, no-auth waste calculator (marketing lead magnet). Bare fetch —
  // this endpoint needs no token and must work for anonymous visitors.
  submitPublicEstimate: (body) =>
    fetch(`${getBaseUrl()}/api/loss/public-estimate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => {
      if (!r.ok) throw new Error("estimate_failed");
      return r.json();
    }),
  // Public lead capture from the calculator — bare fetch, no token.
  submitLead: (body) =>
    fetch(`${getBaseUrl()}/api/loss/lead`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => {
      if (!r.ok) throw new Error("lead_failed");
      return r.json();
    }),
  // Sales export upload (Path A). Multipart: the browser MUST set the
  // Content-Type (with the multipart boundary) itself, so we never set it
  // by hand here — same pattern as snapMenu. `formData` carries `file`
  // plus optional `overrides` / `audit` JSON-string fields.
  importSales: async (formData) => {
    const headers = {};
    if (_accessToken) headers["Authorization"] = `Bearer ${_accessToken}`;
    const res = await fetch(`${getBaseUrl()}/api/loss/import`, {
      method: "POST", headers, body: formData, credentials: "include",
    });
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try { const j = await res.json(); detail = j.detail || detail; } catch {}
      throw new Error(detail);
    }
    return res.json();
  },

  // Consumer — Wine Pairing
  createWinePairing: (data) => request("/api/consumer/wine-pairing", { method: "POST", body: JSON.stringify(data) }),
  getWinePairings: () => request("/api/consumer/wine-pairing"),

  // Consumer — Music Mood
  createMusicMood: (data) => request("/api/consumer/music-mood", { method: "POST", body: JSON.stringify(data) }),
  getMusicMoods: () => request("/api/consumer/music-mood"),

  // Consumer — Social connections
  getConnections: () => request("/api/consumer/connections"),
  updateConnection: (platform, data) => request(`/api/consumer/connections/${platform}`, { method: "PATCH", body: JSON.stringify(data) }),

  // Consumer — Profile (use updateAuthProfile for onboarding completion)
  updateConsumerProfile: (data) => request("/api/consumer/profile", { method: "PATCH", body: JSON.stringify(data) }),

  // Consumer — AI recommendations
  getConsumerRecommendations: () => request("/api/consumer/recommendations"),

  // Consumer — Beverages (beer & spirits)
  getBeerPairing: (dish) => request(`/api/consumer/beverages/beer?dish=${encodeURIComponent(dish)}`),
  getSpiritsPairing: (dish) => request(`/api/consumer/beverages/spirits?dish=${encodeURIComponent(dish)}`),

  // Consumer — Recipes
  getRecipes: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/consumer/recipes${qs ? `?${qs}` : ""}`);
  },
  getRecipe: (id) => request(`/api/consumer/recipes/${id}`),

  // Consumer — Pantry
  getPantry: () => request("/api/consumer/pantry"),
  addPantryItem: (data) => request("/api/consumer/pantry", { method: "POST", body: JSON.stringify(data) }),
  deletePantryItem: (id) => request(`/api/consumer/pantry/${id}`, { method: "DELETE" }),
  clearPantry: () => request("/api/consumer/pantry", { method: "DELETE" }),
  getPantryRecipes: () => request("/api/consumer/pantry/recipes"),

  // Consumer — Delivery
  getDeliveryDishes: (craving, budget = "") => request(`/api/consumer/delivery/dishes?craving=${craving}&budget=${budget}`),
  getDeliveryRestaurants: (cuisine) => request(`/api/consumer/delivery/restaurants?cuisine=${encodeURIComponent(cuisine)}`),

  // Consumer — Meal Memories (journal)
  getMemories: () => request("/api/consumer/memories"),
  createMemory: (data) => request("/api/consumer/memories", { method: "POST", body: JSON.stringify(data) }),
  deleteMemory: (id) => request(`/api/consumer/memories/${id}`, { method: "DELETE" }),

  // Restaurant Owner — Food Waste
  getWasteLogs: () => request("/api/owner/waste"),
  getWasteSummary: () => request("/api/owner/waste/summary"),
  createWasteLog: (data) => request("/api/owner/waste", { method: "POST", body: JSON.stringify(data) }),
  deleteWasteLog: (id) => request(`/api/owner/waste/${id}`, { method: "DELETE" }),

  // Restaurant Owner — Kitchen Times
  getDishTimes: () => request("/api/owner/kitchen"),
  getKitchenSummary: () => request("/api/owner/kitchen/summary"),
  createDishTime: (data) => request("/api/owner/kitchen", { method: "POST", body: JSON.stringify(data) }),
  deleteDishTime: (id) => request(`/api/owner/kitchen/${id}`, { method: "DELETE" }),

  // Restaurant Owner — Training
  getTrainingRecommendations: () => request("/api/owner/training"),

  // Restaurant Owner — Staff Time Tracking
  getStaffTimeLogs: () => request("/api/owner/staff-time"),
  getStaffTimeSummary: () => request("/api/owner/staff-time/summary"),
  createStaffTimeLog: (data) => request("/api/owner/staff-time", { method: "POST", body: JSON.stringify(data) }),
  deleteStaffTimeLog: (id) => request(`/api/owner/staff-time/${id}`, { method: "DELETE" }),

  // Diner — Bookings
  getDinerBookings: () => request("/api/diner/bookings"),
  createDinerBooking: (data) => request("/api/diner/bookings", { method: "POST", body: JSON.stringify(data) }),
  cancelDinerBooking: (id) => request(`/api/diner/bookings/${id}/cancel`, { method: "PATCH" }),

  // Diner — Visits
  getDinerVisits: () => request("/api/diner/visits"),
  createDinerVisit: (data) => request("/api/diner/visits", { method: "POST", body: JSON.stringify(data) }),
  deleteDinerVisit: (id) => request(`/api/diner/visits/${id}`, { method: "DELETE" }),

  // Diner — Summary
  getDinerSummary: () => request("/api/diner/summary"),

  // Diner — Recommendations (ML engine)
  getDinerRecommendations: () => request("/api/diner/recommendations"),

  // Diner — Discovery (real registered restaurants)
  discoverRestaurants: (params = {}) => request(`/api/discover/restaurants?${new URLSearchParams(params).toString()}`),
  getRestaurant: (id) => request(`/api/discover/restaurants/${id}`),
  getRestaurantMenu: (id) => request(`/api/discover/restaurants/${id}/menu`),
  getRestaurantReviews: (id) => request(`/api/discover/restaurants/${id}/reviews`),
  getAvailability: (id, date) => request(`/api/discover/availability/${id}?check_date=${date}`),
  requestBooking: (data) => request("/api/discover/book", { method: "POST", body: JSON.stringify(data) }),
  getExperiencePlan: (params = {}) => request(`/api/diner/experience-plan?${new URLSearchParams(params).toString()}`),

  // Consumer — Meal Planner
  getMealPlan: (dietary = "", maxCook = 120) => request(`/api/consumer/meal-plan?dietary=${dietary}&max_cook_minutes=${maxCook}`),
  getShoppingList: (dietary = "") => request(`/api/consumer/shopping-list?dietary=${dietary}`),
  getDailySuggestion: (mood = "") => request(`/api/consumer/daily-suggestion?mood=${mood}`),

  // Consumer — Culinary Assistant
  // Phase 14 — conversation persistence. Pass the conversation_id
  // returned by a prior turn to continue that thread; omit it to
  // start fresh. The server owns the history now.
  askAssistant: (question, conversationId = null) => request("/api/consumer/assistant", {
    method: "POST",
    body: JSON.stringify(conversationId ? { question, conversation_id: conversationId } : { question }),
  }),
  listConversations:  () => request("/api/consumer/assistant/conversations"),
  getConversation:    (id) => request(`/api/consumer/assistant/conversations/${id}`),
  deleteConversation: (id) => request(`/api/consumer/assistant/conversations/${id}`, { method: "DELETE" }),

  // Phase 8 — catalog browse endpoints. Catalog is small enough we
  // fetch the whole thing once and let the page filter client-side.
  getWineCatalog:    () => request("/api/consumer/catalog/wines"),
  getBeerCatalog:    () => request("/api/consumer/catalog/beers"),
  getSpiritsCatalog: () => request("/api/consumer/catalog/spirits"),

  // Restaurant — Trends & Marketing
  getMenuTrends: () => request("/api/restaurant/trends"),
  getMarketingInsights: () => request("/api/restaurant/marketing"),

  // Restaurant — Employee account management
  getEmployees: () => request("/api/staff/employees"),
  createEmployee: (data) => request("/api/staff/employees", { method: "POST", body: JSON.stringify(data) }),
  deleteEmployee: (id) => request(`/api/staff/employees/${id}`, { method: "DELETE" }),

  // Restaurant — Employee QR survey (owner-side endpoints)
  getEmployeeQRCodes: () => request("/api/employee-survey/owner/employees"),
  getEmployeeSurveyResults: (id) => request(`/api/employee-survey/owner/employees/${id}/results`),

  // Staff portal — self-service clock in/out
  getClockStatus: () => request("/api/staff/status"),
  clockIn: (data) => request("/api/staff/clock-in", { method: "POST", body: JSON.stringify(data) }),
  clockOut: (data) => request("/api/staff/clock-out", { method: "POST", body: JSON.stringify(data) }),
  getMyLogs: () => request("/api/staff/my-logs"),

  // Notifications
  getNotifications: () => request("/api/notifications"),
  markNotificationsRead: () => request("/api/notifications/read", { method: "PATCH" }),

  // Diner — Reviews
  createDinerReview: (data) => request("/api/diner/reviews", { method: "POST", body: JSON.stringify(data) }),
  getMyDinerReviews: () => request("/api/diner/reviews"),

  // Restaurant — Diner reviews from customers
  getDinerReviews: () => request("/api/restaurant/diner-reviews"),

  // Restaurant — Inventory tracking
  getInventory: (category) =>
    request(`/api/inventory${category ? `?category=${encodeURIComponent(category)}` : ""}`),
  createInventoryItem: (data) =>
    request("/api/inventory", { method: "POST", body: JSON.stringify(data) }),
  updateInventoryItem: (id, patch) =>
    request(`/api/inventory/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),
  archiveInventoryItem: (id) =>
    request(`/api/inventory/${id}`, { method: "DELETE" }),
  adjustInventoryItem: (id, data) =>
    request(`/api/inventory/${id}/adjust`, { method: "POST", body: JSON.stringify(data) }),
  categorizeInventoryItem: (name) =>
    request("/api/inventory/categorize", { method: "POST", body: JSON.stringify({ name }) }),

  // ── Public (no auth) ────────────────────────────────────────────────────
  // Backs the guest booking page at /r/[slug]. Uses a raw fetch instead of
  // the auth-aware `request` so an expired/missing token doesn't bounce the
  // visitor to /login.
  getPublicRestaurant: async (slug) => {
    const res = await fetch(`${getBaseUrl()}/api/public/restaurants/${encodeURIComponent(slug)}`);
    if (!res.ok) throw new Error(res.status === 404 ? "not_found" : `failed_${res.status}`);
    return res.json();
  },
  // Fire-and-forget click tracker for the /r/{slug}?b={id} link in the daily
  // menu SMS. Caller ignores the result — the page render must not block on it.
  trackMenuBroadcastClick: async (broadcastId) => {
    await fetch(
      `${getBaseUrl()}/api/public/restaurants/menu-broadcasts/${broadcastId}/click`,
      { method: "POST" },
    ).catch(() => {});
  },
  createGuestBooking: async (slug, data) => {
    const res = await fetch(
      `${getBaseUrl()}/api/public/restaurants/${encodeURIComponent(slug)}/book`,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) },
    );
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try { const j = await res.json(); detail = j.detail || detail; } catch {}
      throw new Error(detail);
    }
    return res.json();
  },

  // Mood-to-Meal. Public — works without an account. If we have an access
  // token in memory (a returning logged-in user), forward it so the backend
  // can mix in their stored taste profile for sharper personalisation.
  moodToMeal: async (data) => {
    const headers = { "Content-Type": "application/json" };
    if (_accessToken) headers["Authorization"] = `Bearer ${_accessToken}`;
    const res = await fetch(`${getBaseUrl()}/api/discover/mood-to-meal`, {
      method: "POST", headers, body: JSON.stringify(data),
    });
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try { const j = await res.json(); detail = j.detail || detail; } catch {}
      throw new Error(detail);
    }
    return res.json();
  },

  // Snap-a-Menu. Multipart: image blob + taste profile fields. Image is
  // already downscaled client-side (see utils/image.js) so the request
  // typically stays under 1MB even on phone photos.
  snapMenu: async (imageBlob, { language, cuisines, dietary, spice, budget } = {}) => {
    const form = new FormData();
    form.append("image", imageBlob, "menu.jpg");
    if (language) form.append("language", language);
    if (cuisines && cuisines.length) form.append("cuisines", cuisines.join(","));
    if (dietary && dietary.length)   form.append("dietary",  dietary.join(","));
    if (spice)  form.append("spice",  spice);
    if (budget) form.append("budget", budget);
    const headers = {};
    if (_accessToken) headers["Authorization"] = `Bearer ${_accessToken}`;
    const res = await fetch(`${getBaseUrl()}/api/discover/snap-menu`, {
      method: "POST", headers, body: form,
    });
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try { const j = await res.json(); detail = j.detail || detail; } catch {}
      throw new Error(detail);
    }
    return res.json();
  },
};
