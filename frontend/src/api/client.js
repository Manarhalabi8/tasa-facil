import axios from 'axios';

const baseURL = import.meta.env.VITE_API_URL || '/api/v1';

export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const refresh = localStorage.getItem('refresh');

    if (error.response?.status === 401 && !original?._retry && refresh) {
      original._retry = true;
      try {
        refreshPromise =
          refreshPromise ||
          axios.post(`${baseURL}/auth/token/refresh/`, { refresh });

        const { data } = await refreshPromise;
        refreshPromise = null;

        localStorage.setItem('access', data.access);
        if (data.refresh) {
          localStorage.setItem('refresh', data.refresh);
        }

        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch (refreshError) {
        refreshPromise = null;
        localStorage.removeItem('access');
        localStorage.removeItem('refresh');
        localStorage.removeItem('user');
        if (!window.location.pathname.startsWith('/login')) {
          window.location.href = '/login';
        }
      }
    }

    return Promise.reject(error);
  }
);

/** Devuelve la lista cuando la respuesta viene paginada por DRF. */
export function unwrap(data) {
  if (data && Array.isArray(data.results)) {
    return data.results;
  }
  return data;
}

/** Aplana un valor de error de DRF (texto, lista u objeto anidado). */
function flattenError(value) {
  if (value == null) return '';
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) {
    return value.map(flattenError).filter(Boolean).join(' ');
  }
  if (typeof value === 'object') {
    return Object.entries(value)
      .map(([key, nested]) => {
        const text = flattenError(nested);
        return text ? `${key}: ${text}` : '';
      })
      .filter(Boolean)
      .join(' | ');
  }
  return String(value);
}

/** Convierte los errores de DRF en un mensaje legible. */
export function apiError(error) {
  const data = error?.response?.data;
  if (!data) return error?.message || 'Error inesperado';
  if (typeof data === 'string') return data;
  if (data.detail) return flattenError(data.detail);

  return flattenError(data) || 'Error inesperado';
}
