import React, { useState } from 'react';
import { ArrowDownToLine, ArrowRight, ArrowUpFromLine, Boxes, CalendarClock, FileDown, PackageCheck, Search } from 'lucide-react';
import { Button, ClientSelect, Empty, Field, Metric, Panel, Status, Table } from './components.jsx';
import { ORDER_STATES, clientName, dateKey, dateLabel, dateTimeLabel, money, number, productName } from './lib.js';

const orderColumns = (data, select) => [
  { label: 'Pedido', render: (row) => select
    ? <button type="button" className="table-link" onClick={() => select(row.id)}>{row.external_id}</button>
    : <strong className="reference">{row.external_id}</strong> },
  { label: 'Empresa', render: (row) => clientName(data, row.client_id) },
  { label: 'Comprador', render: (row) => <>{row.buyer}<small className="secondary-line">{row.country}</small></> },
  { label: 'Estado', render: (row) => <Status value={row.status} /> },
  { label: 'Corte', render: (row) => dateLabel(row.cut_date) },
];

export function OrderTable({ data, rows = data.orders, select }) {
  return <Table caption="Pedidos de salida" columns={orderColumns(data, select)} rows={rows} empty="Aún no hay pedidos de salida." />;
}

export function ReceiptTable({ data, rows = data.receipts }) {
  const columns = [
    { label: 'Ingreso', render: (row) => <strong className="reference">{row.reference}</strong> },
    { label: 'Empresa', render: (row) => clientName(data, row.client_id) },
    { label: 'Producto', render: (row) => productName(data, row.product_id) },
    { label: 'Esperadas', align: 'right', render: (row) => number(row.expected) },
    { label: 'Aceptadas', align: 'right', render: (row) => number(row.accepted) },
    { label: 'Dañadas', align: 'right', render: (row) => number(row.damaged) },
    { label: 'Registro', render: (row) => dateTimeLabel(row.occurred_at) },
  ];
  return <Table caption="Ingresos de mercancía" columns={columns} rows={rows} empty="Aún no hay ingresos de mercancía." />;
}

export function InventoryTable({ data, rows = data.products }) {
  const columns = [
    { label: 'Producto', render: (row) => <><strong>{row.name}</strong><small className="secondary-line reference">{row.sku}</small></> },
    { label: 'Empresa', render: (row) => clientName(data, row.client_id) },
    { label: 'En bodega', align: 'right', render: (row) => number(row.physical) },
    { label: 'Reservadas', align: 'right', render: (row) => number(row.reserved) },
    { label: 'Disponibles', align: 'right', render: (row) => <strong className="available">{number(row.available)}</strong> },
  ];
  return <Table caption="Existencias por empresa y producto" columns={columns} rows={rows} empty="No hay productos para esta consulta." />;
}

export function PickupTable({ data, select, rows = data.pickups }) {
  const columns = [
    { label: 'Comprobante', render: (row) => select
      ? <button type="button" className="table-link" onClick={() => select(row.id)}>{row.proof}</button>
      : <strong className="reference">{row.proof}</strong> },
    { label: 'Pedido', render: (row) => data.orders.find((order) => order.id === row.order_id)?.external_id || `#${row.order_id}` },
    { label: 'Transportista', render: (row) => row.carrier },
    { label: 'Bultos', align: 'right', render: (row) => number(row.packages) },
    { label: 'Hora de salida', render: (row) => dateTimeLabel(row.occurred_at) },
  ];
  return <Table caption="Retiros completados" columns={columns} rows={rows} empty="Aún no se ha confirmado ningún retiro." />;
}

export function InvoiceTable({ data, select }) {
  const columns = [
    { label: 'Factura de demostración', render: (row) => select
      ? <button type="button" className="table-link" onClick={() => select(row.id)}>{row.number}</button>
      : <strong className="reference">{row.number}</strong> },
    { label: 'Empresa', render: (row) => clientName(data, row.client_id) },
    { label: 'Período', render: (row) => row.period },
    { label: 'Emisión', render: (row) => dateLabel(row.issued_at) },
    { label: 'Total', align: 'right', render: (row) => <strong>{money(row.total_cents)}</strong> },
  ];
  return <Table caption="Facturas por empresa" columns={columns} rows={data.invoices} empty="Aún no se han generado facturas." />;
}

function StateChart({ orders }) {
  const counts = Object.keys(ORDER_STATES).map((status) => orders.filter((order) => order.status === status).length);
  const max = Math.max(...counts, 1);
  return (
    <div className="status-chart" role="list" aria-label="Cantidad de pedidos por estado">
      {Object.entries(ORDER_STATES).map(([status, state], index) => (
        <div className="bar-row" role="listitem" key={status}>
          <span>{state.label}</span>
          <div className="bar-track" aria-hidden="true">
            <div className={`bar-fill bar-${state.color}`} style={{ width: `${(counts[index] / max) * 100}%` }} />
          </div>
          <strong>{number(counts[index])}</strong>
        </div>
      ))}
    </div>
  );
}

export function MovementChart({ receipts, pickups }) {
  const today = new Date(`${dateKey()}T12:00:00-05:00`);
  const days = Array.from({ length: 7 }, (_, index) => {
    const key = dateKey(new Date(today.getTime() - (6 - index) * 86400000));
    return {
      key,
      inbound: receipts.filter(({ occurred_at }) => occurred_at && dateKey(occurred_at) === key).length,
      outbound: pickups.filter(({ occurred_at }) => occurred_at && dateKey(occurred_at) === key).length,
    };
  });
  const max = Math.max(...days.map(({ inbound, outbound }) => Math.max(inbound, outbound)), 1);

  return (
    <div className="movements-chart">
      <div className="movement-legend"><span><i className="chart-key inbound" />Ingresos</span><span><i className="chart-key outbound" />Retiros</span></div>
      <div className="columns-chart" role="list" aria-label="Movimientos de los últimos siete días">
        {days.map(({ key, inbound, outbound }) => (
          <div className="chart-day" key={key} role="listitem" aria-label={`${dateLabel(key)}, ${inbound} ingresos y ${outbound} retiros`}>
            <div className="chart-day-bars" aria-hidden="true" title={`${dateLabel(key)} · ${inbound} ingresos · ${outbound} retiros`}>
              <span className="day-bar inbound" style={{ height: `${(inbound / max) * 100}%` }} />
              <span className="day-bar outbound" style={{ height: `${(outbound / max) * 100}%` }} />
            </div>
            <small>{key.slice(-2)}/{key.slice(5, 7)}</small>
          </div>
        ))}
      </div>
    </div>
  );
}

export function Dashboard({ data }) {
  const today = dateKey();
  const ready = data.orders.filter((order) => order.status === 'READY').length;
  const slots = data.appointments.filter((row) => row.starts_at && dateKey(row.starts_at) === today && row.status === 'CONFIRMED');
  const physical = data.products.reduce((sum, row) => sum + row.physical, 0);
  const reserved = data.products.reduce((sum, row) => sum + row.reserved, 0);
  const receiptsToday = data.receipts.filter((row) => row.occurred_at && dateKey(row.occurred_at) === today).length;

  return (
    <div className="view-stack">
      <div className="metrics">
        <Metric title="Unidades en bodega" value={physical} icon={Boxes} tone="teal">{number(reserved)} reservadas</Metric>
        <Metric title="Ingresos de hoy" value={receiptsToday} icon={ArrowDownToLine} tone="blue">{number(data.receipts.length)} en el historial</Metric>
        <Metric title="Listos para retiro" value={ready} icon={PackageCheck} tone="amber">Pedidos empacados</Metric>
        <Metric title="Citas confirmadas hoy" value={slots.length} icon={CalendarClock} tone="purple">Horario de Panamá</Metric>
      </div>
      <div className="dashboard-grid">
        <Panel title="Pedidos por estado"><StateChart orders={data.orders} /></Panel>
        <Panel title="Movimientos de los últimos 7 días"><MovementChart receipts={data.receipts} pickups={data.pickups} /></Panel>
      </div>
      <Panel title="Pedidos recientes" action={<a href="#pedidos" className="inline-link">Ver pedidos <ArrowRight size={16} aria-hidden="true" /></a>}>
        <OrderTable data={data} rows={data.orders.slice(0, 6)} />
      </Panel>
    </div>
  );
}

export function Inventory({ data }) {
  const [search, setSearch] = useState('');
  const query = search.trim().toLowerCase();
  const products = data.products.filter((row) => `${row.name} ${row.sku}`.toLowerCase().includes(query));
  return (
    <Panel title="Existencias" action={
      <label className="search"><Search size={17} aria-hidden="true" /><span className="visually-hidden">Buscar producto</span><input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar por SKU o nombre" /></label>
    }>
      <InventoryTable data={data} rows={products} />
    </Panel>
  );
}

export function Timeline({ events }) {
  if (!events.length) return <Empty>No se han registrado cambios.</Empty>;
  return (
    <ol className="timeline">
      {events.map((entry, index) => (
        <li key={`${entry.occurred_at}-${index}`}>
          <span className="timeline-dot" aria-hidden="true" />
          <div><strong>{entry.detail || entry.event}</strong><small>{dateTimeLabel(entry.occurred_at)}</small></div>
        </li>
      ))}
    </ol>
  );
}

export function Portal({ data }) {
  const [selected, setSelected] = useState(null);
  const order = data.orders.find(({ id }) => selected === id);
  const physical = data.products.reduce((sum, row) => sum + row.physical, 0);
  const ready = data.orders.filter((row) => row.status === 'READY').length;
  const events = order ? data.events.filter((row) => row.order_id === order.id) : [];

  return (
    <div className="view-stack">
      <div className="metrics">
        <Metric title="Unidades en bodega" value={physical} icon={Boxes} tone="teal" />
        <Metric title="Ingresos registrados" value={data.receipts.length} icon={ArrowDownToLine} tone="blue" />
        <Metric title="Listos para retiro" value={ready} icon={PackageCheck} tone="amber" />
        <Metric title="Retiros completados" value={data.pickups.length} icon={ArrowUpFromLine} tone="purple" />
      </div>
      <Panel title="Inventario por producto"><InventoryTable data={data} /></Panel>
      <Panel title="Ingresos de mercancía"><ReceiptTable data={data} /></Panel>
      <Panel title="Estado de pedidos"><OrderTable data={data} select={setSelected} /></Panel>
      {order && <Panel title={`Historial de ${order.external_id}`}><Timeline events={events} /></Panel>}
      <Panel title="Despachos y retiros confirmados"><PickupTable data={data} /></Panel>
      <Panel title="Facturación de servicios"><InvoiceTable data={data} /></Panel>
    </div>
  );
}

export function Reports({ data, clients, scope, operator, onDownload, busy }) {
  function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    onDownload(fields);
  }

  return (
    <div className="view-stack">
      <Panel title="Informe de movimientos" className="form-panel">
        <form className="fields report-fields" onSubmit={submit}>
          {operator && <Field label="Empresa"><ClientSelect key={scope} clients={clients} all required={false} defaultValue={scope} /></Field>}
          <Field label="Desde"><input type="date" name="from_date" /></Field>
          <Field label="Hasta"><input type="date" name="to_date" /></Field>
          <div className="form-actions"><Button type="submit" icon={FileDown} disabled={busy}>Descargar CSV</Button></div>
        </form>
      </Panel>
      <div className="dashboard-grid">
        <Panel title="Pedidos por estado"><StateChart orders={data.orders} /></Panel>
        <Panel title="Movimientos de los últimos 7 días"><MovementChart receipts={data.receipts} pickups={data.pickups} /></Panel>
      </div>
      <Panel title="Ingresos de mercancía"><ReceiptTable data={data} /></Panel>
      <Panel title="Retiros confirmados"><PickupTable data={data} /></Panel>
    </div>
  );
}
