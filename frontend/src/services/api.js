const TOKEN_KEY = "anpr_auth_token";
const USER_KEY = "anpr_auth_user";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function setAuthSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(path, { ...options, headers });
  if (res.status === 401 && path !== "/api/auth/login") {
    clearAuthSession();
    window.location.href = "/login";
    throw new Error("Session expired. Redirecting to login.");
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData.detail) message = errData.detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(message);
  }

  return res.json();
}

export async function downloadProtectedFile(path, filename) {
  const token = getStoredToken();
  const res = await fetch(path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  login: (username, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  getMe: () => request("/api/auth/me"),
  changePassword: (current_password, new_password) =>
    request("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password, new_password }),
    }),

  getDashboardStats: () => request("/api/dashboard/stats"),
  getMonitoringLive: () => request("/api/monitoring/live"),

  getSamples: () => request("/api/detection/samples"),
  analyzeUpload: (formData) =>
    request("/api/detection/analyze", { method: "POST", body: formData }),
  analyzeSample: (filename, formData) =>
    request(`/api/detection/analyze-sample/${encodeURIComponent(filename)}`, {
      method: "POST",
      body: formData,
    }),
  manualVerify: (payload) =>
    request("/api/detection/manual-verify", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  correctOcr: (transactionId, payload) =>
    request(`/api/detection/correct/${encodeURIComponent(transactionId)}`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getVerifications: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set("status", params.status);
    if (params.search) qs.set("search", params.search);
    if (params.limit) qs.set("limit", String(params.limit));
    return request(`/api/verifications?${qs.toString()}`);
  },
  getVerificationById: (txnId) => request(`/api/verifications/${encodeURIComponent(txnId)}`),

  getVehicles: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.reg_status) qs.set("reg_status", params.reg_status);
    if (params.vehicle_type) qs.set("vehicle_type", params.vehicle_type);
    return request(`/api/vehicles?${qs.toString()}`);
  },
  createVehicle: (payload) =>
    request("/api/vehicles", { method: "POST", body: JSON.stringify(payload) }),
  updateVehicle: (reg, payload) =>
    request(`/api/vehicles/${encodeURIComponent(reg)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteVehicle: (reg) =>
    request(`/api/vehicles/${encodeURIComponent(reg)}`, { method: "DELETE" }),

  getBlockchainBlocks: (limit = 100) => request(`/api/blockchain/blocks?limit=${limit}`),
  verifyBlockchain: () => request("/api/blockchain/verify"),
  simulateTamper: (payload) =>
    request("/api/blockchain/demo-tamper", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  restoreTamper: () => request("/api/blockchain/demo-restore", { method: "POST" }),

  getSettings: () => request("/api/settings"),
  updateSettings: (payload) =>
    request("/api/settings", { method: "PUT", body: JSON.stringify(payload) }),
};
