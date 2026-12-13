
import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8000";

function getCookie(name: string): string | null {
  const prefix = `${name}=`;

  const cookie = document.cookie
    .split(";")
    .map((item) => item.trim())
    .find((item) => item.startsWith(prefix));

  if (!cookie) {
    return null;
  }

  return decodeURIComponent(
    cookie.substring(prefix.length),
  );
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

api.interceptors.request.use((config) => {
  const method = (
    config.method || "get"
  ).toUpperCase();

  const safeMethods = [
    "GET",
    "HEAD",
    "OPTIONS",
  ];

  if (!safeMethods.includes(method)) {
    const csrfToken = getCookie("mrc_csrf");

    if (csrfToken) {
      config.headers.set(
        "X-CSRF-Token",
        csrfToken,
      );
    }
  }

  return config;
});

export function getApiError(
  error: unknown,
): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const detail = error.response?.data?.detail;

    if (status === 422) {
      return "Please check the entered information.";
    }

    if (typeof detail === "string") {
      return detail;
    }

    if (!error.response) {
      return "Unable to connect to the server.";
    }
  }

  return "Something went wrong. Please try again.";
}

export default api;
