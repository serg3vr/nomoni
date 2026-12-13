import { defineBoot } from "#q-app";
import axios from "axios";

export const api = axios.create({
  // Vite dev: /api -> proxy hacia localhost:8000.
  // Netlify: /api -> proxy hacia el Linode (public/_redirects).
  // Con dominio propio de API: configurar QCLI_API_URL en .env.production.
  baseURL: import.meta.env.QCLI_API_URL || "/api"
});

api.interceptors.request.use(config => {
  const token = localStorage.getItem("nomoni_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default defineBoot(({ app }) => {
  app.config.globalProperties.$axios = axios;
  api.interceptors.response.use(
    response => response,
    error => {
      if (
        error.response?.status === 401 &&
        !error.config?.url?.includes("/auth/")
      ) {
        localStorage.removeItem("nomoni_token");
        window.location.replace("/auth/login");
      }
      return Promise.reject(error);
    }
  );
  app.provide("api", api);
});
