const BASE_URL = '/api/tasks';


const STATUS_MESSAGES = {
  400: 'Проверьте введённые данные',
  404: 'Задача не найдена — возможно, она уже удалена',
  500: 'Ошибка на сервере. Попробуйте позже',
};

export class ApiError extends Error {
  constructor(status, message, details = []) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

async function request(url, { method = 'GET', body } = {}) {
  let response;
  try {
    response = await fetch(url, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    const message = navigator.onLine
      ? 'Нет связи с сервером. Проверьте, что он запущен'
      : 'Вы офлайн: изменения сохранятся, только когда появится сеть';
    throw new ApiError(0, message);
  }

  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = data?.error ?? {};
    const message = error.message || STATUS_MESSAGES[response.status] || `Ошибка ${response.status}`;
    throw new ApiError(response.status, message, error.details ?? []);
  }
  return data;
}

export const api = {
  list: (filters) => {
    const params = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
    return request(`${BASE_URL}?${params}`);
  },
  stats: () => request(`${BASE_URL}/stats`),
  create: (task) => request(BASE_URL, { method: 'POST', body: task }),
  update: (id, task) => request(`${BASE_URL}/${id}`, { method: 'PUT', body: task }),
  patch: (id, changes) => request(`${BASE_URL}/${id}`, { method: 'PATCH', body: changes }),
  remove: (id) => request(`${BASE_URL}/${id}`, { method: 'DELETE' }),
};
