const envApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();

// Default to localhost for desktop preview, but allow local env overrides for
// LAN real-device debugging or a deployed backend.
export const API_BASE_URL = envApiBaseUrl || 'http://127.0.0.1:8000';
