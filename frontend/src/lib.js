export const PANAMA = 'America/Panama';
export const DEMO_PASSWORD = 'AlmacenDemo2026!';

export const ORDER_STATES = {
  PENDING_STOCK: { label: 'Pendiente de stock', color: 'amber' },
  RESERVED: { label: 'Reservado', color: 'blue' },
  IN_PREPARATION: { label: 'En preparación', color: 'purple' },
  READY: { label: 'Listo para retiro', color: 'teal' },
  PICKED_UP: { label: 'Retirado', color: 'green' },
};

const dateKeyFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: PANAMA, year: 'numeric', month: '2-digit', day: '2-digit',
});
const dateFormatter = new Intl.DateTimeFormat('es-PA', {
  timeZone: PANAMA, day: '2-digit', month: 'short', year: 'numeric',
});
const timeFormatter = new Intl.DateTimeFormat('es-PA', {
  timeZone: PANAMA, hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});
const pad = new Intl.NumberFormat('es-PA');
const dollars = new Intl.NumberFormat('es-PA', { style: 'currency', currency: 'USD' });

export function dateKey(value = new Date()) {
  const parts = Object.fromEntries(dateKeyFormatter.formatToParts(new Date(value)).map(({ type, value }) => [type, value]));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

export function dateLabel(value) {
  if (!value) return '—';
  const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T12:00:00-05:00` : value);
  return dateFormatter.format(date);
}

export function timeLabel(value) {
  return value ? timeFormatter.format(new Date(value)) : '—';
}

export function dateTimeLabel(value) {
  return value ? `${dateLabel(value)} · ${timeLabel(value)}` : '—';
}

export function currentSlot() {
  const hour = timeLabel(new Date()).split(':')[0];
  return `${dateKey()}T${hour}:00`;
}

export function appointmentValue(instant) {
  return instant ? `${dateKey(instant)}T${timeLabel(instant)}` : currentSlot();
}

export function money(cents) {
  return dollars.format((cents || 0) / 100);
}

export function number(value) {
  return pad.format(value ?? 0);
}

export function clientName(data, id) {
  return data.clients.find((row) => row.id === id)?.name || `Cliente ${id}`;
}

export function productName(data, id) {
  return data.products.find((row) => row.id === id)?.name || `Producto ${id}`;
}

export function apiErrorMessage(error) {
  if (error instanceof TypeError) return 'No se pudo conectar con el servidor. Comprueba que la aplicación esté iniciada.';
  return error?.message || 'Ocurrió un error al procesar la solicitud.';
}

export async function request(path, { token, body, signal, format = 'json' } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  const response = await fetch(`/api${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });

  if (!response.ok) {
    let message = `La solicitud no se pudo completar (HTTP ${response.status}).`;
    try {
      const { detail } = await response.json();
      if (typeof detail === 'string') message = detail;
      if (Array.isArray(detail)) {
        message = `Revisa los campos ${detail.map((item) => item.loc?.slice(1).join('.') || 'del formulario').join(', ')}.`;
      }
    } catch {
      if (response.status === 502 || response.status === 503) message = 'El servidor aún está iniciando. Intenta de nuevo en unos segundos.';
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  if (response.status === 204) return {};
  if (format === 'blob') return response.blob();
  return response.json();
}

export function saveFile(file, name) {
  const url = URL.createObjectURL(file);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
