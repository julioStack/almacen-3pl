import React from 'react';
import { AlertCircle, CheckCircle2, Inbox, LoaderCircle } from 'lucide-react';
import { ORDER_STATES, number } from './lib.js';

const STATES = {
  ...ORDER_STATES,
  CONFIRMED: { label: 'Confirmada', color: 'blue' },
  COMPLETED: { label: 'Completada', color: 'green' },
  CANCELLED: { label: 'Cancelada', color: 'amber' },
  OPEN: { label: 'Abierta', color: 'amber' },
  RESOLVED: { label: 'Resuelta', color: 'green' },
};

export function Status({ value }) {
  const state = STATES[value] || { label: value ?? '—', color: 'neutral' };
  return <span className={`status status-${state.color}`}><span className="status-dot" aria-hidden="true" />{state.label}</span>;
}

export function Button({ icon: Icon, variant = 'primary', children, type = 'button', className = '', ...props }) {
  return (
    <button type={type} className={`button button-${variant} ${className}`} {...props}>
      {Icon && <Icon size={17} strokeWidth={2} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Empty({ children = 'Aún no hay registros.' }) {
  return <div className="empty"><Inbox size={27} aria-hidden="true" /><p>{children}</p></div>;
}

export function Table({ columns, rows, empty, caption }) {
  if (!rows.length) return <Empty>{empty}</Empty>;
  return (
    <div className="table-scroll">
      <table>
        {caption && <caption className="visually-hidden">{caption}</caption>}
        <thead>
          <tr>{columns.map(({ label, align }) => <th key={label} scope="col" className={align === 'right' ? 'number-cell' : undefined}>{label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id ?? index}>
              {columns.map(({ label, align, render }) => (
                <td key={label} className={align === 'right' ? 'number-cell' : undefined}>{render(row)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Panel({ title, action, children, className = '' }) {
  return (
    <section className={`panel ${className}`}>
      {title && <header className="panel-header"><h2>{title}</h2>{action}</header>}
      {children}
    </section>
  );
}

export function Field({ label, hint, children, full }) {
  return (
    <label className={`field${full ? ' field-wide' : ''}`}>
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function ClientSelect({ clients, value, defaultValue, onChange, all = false, name = 'client_id', required = true }) {
  return (
    <select name={name} value={value} defaultValue={defaultValue} onChange={onChange} required={required}>
      {all && <option value="">Todas las empresas</option>}
      {!all && <option value="">Selecciona una empresa</option>}
      {clients.map((client) => <option key={client.id} value={client.id}>{client.name}</option>)}
    </select>
  );
}

export function ProductSelect({ products, name = 'product_id' }) {
  return (
    <select name={name} required defaultValue="">
      <option value="">Selecciona un producto</option>
      {products.map((product) => <option key={product.id} value={product.id}>{product.sku} · {product.name}</option>)}
    </select>
  );
}

export function ActionForm({ title, children, onSubmit, disabled, submitLabel, icon }) {
  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const result = await onSubmit(Object.fromEntries(new FormData(form)));
    if (result) form.reset();
  }

  return (
    <Panel title={title} className="form-panel">
      <form className="fields" onSubmit={submit}>
        {children}
        <div className="form-actions">
          <Button type="submit" icon={icon} disabled={disabled}>{submitLabel}</Button>
        </div>
      </form>
    </Panel>
  );
}

export function Metric({ icon: Icon, tone, title, value, children }) {
  return (
    <article className="metric">
      <span className={`icon-tile icon-${tone}`}><Icon size={21} aria-hidden="true" /></span>
      <p className="metric-title">{title}</p>
      <strong>{typeof value === 'number' ? number(value) : value}</strong>
      {children && <small>{children}</small>}
    </article>
  );
}

export function Notice({ variant, children }) {
  const Icon = variant === 'error' ? AlertCircle : CheckCircle2;
  return <div className={`notice notice-${variant}`} role={variant === 'error' ? 'alert' : 'status'}><Icon size={19} aria-hidden="true" /><span>{children}</span></div>;
}

export function Loading() {
  return <div className="loading" role="status"><LoaderCircle size={23} className="spinning" aria-hidden="true" /> Cargando operación…</div>;
}
