/**
 * API Client for LexAI Backend
 * Handles authentication, requests, and token management
 */

const API_BASE = "http://localhost:8000";

class APIClient {
  constructor(baseURL = API_BASE) {
    this.baseURL = baseURL;
    this.accessToken = localStorage.getItem("access_token");
    this.refreshToken = localStorage.getItem("refresh_token");
  }

  setAccessToken(token) {
    this.accessToken = token;
    localStorage.setItem("access_token", token);
  }

  setRefreshToken(token) {
    this.refreshToken = token;
    localStorage.setItem("refresh_token", token);
  }

  getHeaders() {
    const headers = {
      "Content-Type": "application/json",
    };
    if (this.accessToken) {
      headers["Authorization"] = `Bearer ${this.accessToken}`;
    }
    return headers;
  }

  async request(method, endpoint, body = null, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const config = {
      method,
      headers: this.getHeaders(),
      ...options,
    };

    if (body) {
      config.body = JSON.stringify(body);
    }

    try {
      let response = await fetch(url, config);

      // Handle token expiration
      if (response.status === 401) {
        const tokenRefreshed = await this.refreshAccessToken();
        if (tokenRefreshed) {
          // Retry request with new token
          config.headers = this.getHeaders();
          response = await fetch(url, config);
        } else {
          // Redirect to login
          window.location.href = "/pages/login.html";
          throw new Error("Session expired");
        }
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || data.error?.detail || "Request failed");
      }

      return data;
    } catch (error) {
      console.error(`API Error [${method} ${endpoint}]:`, error);
      throw error;
    }
  }

  async refreshAccessToken() {
    if (!this.refreshToken) return false;

    try {
      const response = await fetch(`${this.baseURL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: this.refreshToken }),
      });

      if (!response.ok) return false;

      const data = await response.json();
      this.setAccessToken(data.access_token);
      return true;
    } catch (error) {
      console.error("Token refresh failed:", error);
      return false;
    }
  }

  logout() {
    this.accessToken = null;
    this.refreshToken = null;
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    window.location.href = "/pages/login.html";
  }

  // Auth endpoints
  async register(username, email, password, fullName) {
    return this.request("POST", "/auth/register", {
      username,
      email,
      password,
      full_name: fullName,
    });
  }

  async login(email, password) {
    const data = await this.request("POST", "/auth/login", { email, password });
    this.setAccessToken(data.access_token);
    this.setRefreshToken(data.refresh_token);
    return data;
  }

  async getCurrentUser() {
    return this.request("GET", "/auth/me");
  }

  // Query endpoints
  async ask(query, topK = 3, documentIds = null) {
    return this.request("POST", "/queries", {
      query,
      top_k: topK,
      document_ids: documentIds,
    });
  }

  async getQueryHistory(skip = 0, limit = 20) {
    return this.request("GET", `/queries/history?skip=${skip}&limit=${limit}`);
  }

  async toggleBookmark(queryId) {
    return this.request("POST", `/queries/${queryId}/bookmark`);
  }

  async submitFeedback(queryId, isHelpful) {
    return this.request("POST", `/queries/${queryId}/feedback`, { is_helpful: isHelpful });
  }

  // Document endpoints
  async listDocuments(skip = 0, limit = 20) {
    return this.request("GET", `/documents?skip=${skip}&limit=${limit}`);
  }

  async getDocument(docId) {
    return this.request("GET", `/documents/${docId}`);
  }

  async uploadDocument(file) {
    const formData = new FormData();
    formData.append("file", file);

    return fetch(`${this.baseURL}/documents`, {
      method: "POST",
      headers: { Authorization: `Bearer ${this.accessToken}` },
      body: formData,
    }).then(res => res.json());
  }

  async deleteDocument(docId) {
    return this.request("DELETE", `/documents/${docId}`);
  }

  // Admin endpoints
  async getSystemStats() {
    return this.request("GET", "/admin/stats");
  }

  async listAllUsers(skip = 0, limit = 50) {
    return this.request("GET", `/admin/users?skip=${skip}&limit=${limit}`);
  }

  async toggleAdminStatus(userId) {
    return this.request("POST", `/admin/users/${userId}/toggle-admin`);
  }

  async listAllDocuments(skip = 0, limit = 50) {
    return this.request("GET", `/admin/documents?skip=${skip}&limit=${limit}`);
  }

  async getAuditLogs(skip = 0, limit = 100) {
    return this.request("GET", `/admin/audit-logs?skip=${skip}&limit=${limit}`);
  }

  // Health check
  async getStatus() {
    try {
      return await this.request("GET", "/status");
    } catch {
      return null;
    }
  }
}

// Global API client instance
const apiClient = new APIClient();
