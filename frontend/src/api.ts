const TOKEN_KEY = 'careersync_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

async function parseErrorMessage(res: Response): Promise<{ message: string; detail: unknown }> {
  try {
    const data = await res.json();
    const detail = data?.detail;
    if (typeof detail === 'string') return { message: detail, detail };
    if (detail && typeof detail === 'object') {
      if ('message' in detail && typeof detail.message === 'string') {
        return { message: detail.message, detail };
      }
      if (Array.isArray(detail) && detail[0]?.msg) {
        return { message: detail.map((d: { msg: string }) => d.msg).join('; '), detail };
      }
    }
    return { message: res.statusText || 'Request failed', detail: data };
  } catch {
    return { message: `Request failed (${res.status})`, detail: null };
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const { message, detail } = await parseErrorMessage(res);
    throw new ApiError(res.status, message, detail);
  }
  return res.json();
}

export async function apiDownload(path: string, filename: string): Promise<void> {
  const token = getToken();
  const res = await fetch(path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    const { message } = await parseErrorMessage(res);
    throw new ApiError(res.status, message);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

