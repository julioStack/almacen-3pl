import React, { useRef, useState } from 'react';
import { ArrowDownToLine, CalendarClock, Check, Clock3, FileText, PackageCheck, Plus, RotateCw, Truck, X } from 'lucide-react';
import { ActionForm, Button, ClientSelect, Empty, Field, Panel, ProductSelect, Status, Table } from './components.jsx';
import { appointmentValue, clientName, currentSlot, dateKey, dateLabel, dateTimeLabel, money, number, productName } from './lib.js';
import { InventoryTable, InvoiceTable, OrderTable, PickupTable, ReceiptTable, Timeline } from './screens.jsx';

const resolveClient = (clients, scope) => scope || String(clients[0]?.id || '');

function ClientField({ clients, value, setValue }) {
  return <Field label="Empresa"><ClientSelect clients={clients} value={value} onChange={(event) => setValue(event.target.value)} /></Field>;
}

export function Customers({ data, clients, scope, busy, action }) {
  const columns = [
    { label: 'Empresa', render: (row) => <strong>{row.name}</strong> },
    { label: 'Código', render: (row) => <span className="reference">{row.code}</span> },
    { label: 'Correo de avisos', render: (row) => row.email },
  ];
  return (
    <div className="view-stack">
      <div className="two-columns">
        <ActionForm title="Nueva empresa" submitLabel="Registrar empresa" icon={Plus} disabled={busy}
          onSubmit={(body) => action('/clients', body, 'Empresa registrada.')}>
          <Field label="Nombre comercial"><input name="name" required /></Field>
          <Field label="Código de empresa"><input name="code" required /></Field>
          <Field label="Correo de avisos" full><input type="email" name="email" required /></Field>
        </ActionForm>
        <ActionForm title="Nuevo producto" submitLabel="Agregar producto" icon={Plus} disabled={busy || !clients.length}
          onSubmit={(body) => action('/products', { ...body, client_id: Number(body.client_id) }, 'Producto registrado.')}>
          <Field label="Empresa"><ClientSelect clients={clients} defaultValue={resolveClient(clients, scope)} /></Field>
          <Field label="SKU"><input name="sku" required /></Field>
          <Field label="Nombre del producto" full><input name="name" required /></Field>
        </ActionForm>
      </div>
      <Panel title="Empresas registradas"><Table caption="Empresas registradas" columns={columns} rows={data.clients} /></Panel>
      <Panel title="Catálogo"><InventoryTable data={data} /></Panel>
    </div>
  );
}

export function Receipts({ data, clients, scope, busy, action }) {
  const [company, setCompany] = useState(resolveClient(clients, scope));
  const products = data.products.filter((row) => row.client_id === Number(company));

  function submit(values) {
    return action('/receipts', {
      ...values,
      client_id: Number(values.client_id),
      product_id: Number(values.product_id),
      expected: Number(values.expected),
      accepted: Number(values.accepted),
      damaged: Number(values.damaged),
    }, 'Ingreso registrado. Las unidades aceptadas ya están en inventario.');
  }

  return (
    <div className="view-stack">
      <ActionForm title="Registrar ingreso" submitLabel="Confirmar ingreso" onSubmit={submit} disabled={busy || !products.length} icon={ArrowDownToLine}>
        <ClientField clients={clients} value={company} setValue={setCompany} />
        <Field label="Producto"><ProductSelect key={company} products={products} /></Field>
        <Field label="Referencia de recepción"><input name="reference" required placeholder="REC-001" /></Field>
        <Field label="Unidades esperadas"><input type="number" name="expected" min="1" step="1" required /></Field>
        <Field label="Unidades aceptadas"><input type="number" name="accepted" min="0" step="1" required /></Field>
        <Field label="Unidades dañadas"><input type="number" name="damaged" min="0" step="1" defaultValue="0" required /></Field>
      </ActionForm>
      <Panel title="Historial de ingresos"><ReceiptTable data={data} /></Panel>
    </div>
  );
}

function NewOrder({ data, clients, scope, action, busy }) {
  const [company, setCompany] = useState(resolveClient(clients, scope));
  const [items, setItems] = useState([1]);
  const nextItem = useRef(2);
  const products = data.products.filter((row) => row.client_id === Number(company));

  async function submit(values) {
    const result = await action('/orders', {
      client_id: Number(values.client_id),
      external_id: values.external_id,
      buyer: values.buyer,
      country: values.country,
      items: items.map((key) => ({ product_id: Number(values[`product_${key}`]), quantity: Number(values[`quantity_${key}`]) })),
    }, (order) => order.status === 'PENDING_STOCK' ? 'Pedido recibido y pendiente de existencias.' : 'Pedido registrado y unidades reservadas.');
    if (result) setItems([1]);
    return result;
  }

  return (
    <ActionForm title="Registrar orden de salida" submitLabel="Registrar pedido" icon={Plus} onSubmit={submit} disabled={busy || !products.length}>
      <ClientField clients={clients} value={company} setValue={setCompany} />
      <Field label="Referencia externa"><input name="external_id" required placeholder="PED-001" /></Field>
      <Field label="Comprador"><input name="buyer" required /></Field>
      <Field label="País"><input name="country" required placeholder="Costa Rica" /></Field>
      <div className="field-wide item-list">
        {items.map((key, index) => (
          <div className="item-fields" key={key}>
            <Field label={`Producto ${index + 1}`}><ProductSelect key={company} products={products} name={`product_${key}`} /></Field>
            <Field label="Unidades"><input type="number" name={`quantity_${key}`} min="1" step="1" required /></Field>
            <button type="button" className="icon-button remove-line" aria-label={`Quitar producto ${index + 1}`} disabled={items.length === 1} onClick={() => setItems((previous) => previous.filter((item) => item !== key))}><X size={19} aria-hidden="true" /></button>
          </div>
        ))}
        <Button variant="secondary" icon={Plus} className="small-button" onClick={() => setItems((previous) => [...previous, nextItem.current++])} disabled={busy || !products.length}>Agregar otro producto</Button>
      </div>
    </ActionForm>
  );
}

function AppointmentForm({ order, appointment, busy, action, compact = false }) {
  const [slot, setSlot] = useState(appointmentValue(appointment?.starts_at));
  async function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    await action(`/orders/${order.id}/appointment`, {
      carrier: values.carrier,
      starts_at: `${values.slot}:00-05:00`,
    }, 'Cita de retiro confirmada.');
  }

  return (
    <form className={`fields${compact ? ' compact-fields' : ''}`} onSubmit={submit}>
      <Field label="Transportista designado" full={compact}><input name="carrier" required defaultValue={appointment?.carrier || ''} placeholder="Empresa de transporte" /></Field>
      <Field label="Fecha y hora de retiro" full={compact}>
        <input type="datetime-local" name="slot" value={slot} onChange={(event) => setSlot(event.target.value)} step="3600" required />
      </Field>
      <div className="form-actions slot-actions">
        <Button type="submit" icon={CalendarClock} disabled={busy}>{appointment ? 'Actualizar cita' : 'Confirmar cita'}</Button>
        <Button variant="secondary" onClick={() => setSlot(currentSlot())} disabled={busy}>Usar franja en curso</Button>
      </div>
    </form>
  );
}

function PickupForm({ order, appointment, busy, action }) {
  async function submit(event) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    await action(`/orders/${order.id}/pickup`, body, (result) => `Retiro confirmado${result.proof ? ` · ${result.proof}` : ''}.`);
  }

  return (
    <form className="fields compact-fields" onSubmit={submit}>
      <Field label="Transportista que se presenta" full><input name="carrier" required defaultValue={appointment.carrier} /></Field>
      <div className="form-actions"><Button type="submit" icon={Truck} disabled={busy}>Confirmar retiro</Button></div>
    </form>
  );
}

function OrderDetail({ data, order, busy, action }) {
  const appointment = data.appointments.find((row) => row.order_id === order.id);
  const receipt = data.pickups.find((row) => row.order_id === order.id);
  const events = data.events.filter((row) => row.order_id === order.id);

  function pack(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    action(`/orders/${order.id}/pack`, { packages: Number(values.packages) }, 'Pedido empacado y listo para retiro.');
  }

  return (
    <Panel title={order.external_id} action={<Status value={order.status} />}>
      <div className="detail-body">
        <dl className="detail-facts">
          <div><dt>Empresa cliente</dt><dd>{clientName(data, order.client_id)}</dd></div>
          <div><dt>Comprador</dt><dd>{order.buyer} · {order.country}</dd></div>
          <div><dt>Corte asignado</dt><dd>{dateLabel(order.cut_date)}</dd></div>
          <div><dt>Bultos preparados</dt><dd>{order.packages ? number(order.packages) : '—'}</dd></div>
        </dl>
        <ul className="order-items" aria-label="Productos solicitados">
          {order.items.map((item) => <li key={item.product_id}><span>{productName(data, item.product_id)}</span><strong>{number(item.quantity)}</strong></li>)}
        </ul>
        {order.status === 'PENDING_STOCK' && <Button icon={RotateCw} disabled={busy} onClick={() => action(`/orders/${order.id}/reserve`, {}, 'Solicitud de reserva procesada.')}>Reintentar reserva</Button>}
        {order.status === 'IN_PREPARATION' && (
          <section className="detail-section">
            <h3>Empaque</h3>
            <form className="fields compact-fields" onSubmit={pack}>
              <Field label="Número de bultos" full><input type="number" name="packages" min="1" step="1" defaultValue="2" required /></Field>
              <div className="form-actions"><Button type="submit" icon={PackageCheck} disabled={busy}>Registrar empaque</Button></div>
            </form>
          </section>
        )}
        {order.status === 'READY' && (
          <section className="detail-section">
            <h3>Cita de retiro</h3>
            {appointment && <p className="appointment-summary"><Status value={appointment.status} /> {dateTimeLabel(appointment.starts_at)}</p>}
            <AppointmentForm key={`${order.id}-${appointment?.starts_at || ''}`} order={order} appointment={appointment} busy={busy} action={action} compact />
          </section>
        )}
        {order.status === 'READY' && appointment?.status === 'CONFIRMED' && (
          <section className="detail-section"><h3>Salida de mercancía</h3><PickupForm order={order} appointment={appointment} busy={busy} action={action} /></section>
        )}
        {receipt && <div className="document-note"><FileText size={20} aria-hidden="true" /><div><strong>{receipt.proof}</strong><span>{receipt.carrier} · {dateTimeLabel(receipt.occurred_at)}</span></div></div>}
        {events.length > 0 && <section className="detail-section"><h3>Historial del pedido</h3><Timeline events={events} /></section>}
      </div>
    </Panel>
  );
}

export function Orders({ data, clients, scope, busy, action }) {
  const [selection, setSelection] = useState(null);
  const [creating, setCreating] = useState(false);
  const order = data.orders.find((row) => row.id === selection) || data.orders[0];
  return (
    <div className="view-stack">
      <div className="actions-bar">
        <span><Clock3 size={17} aria-hidden="true" /> Corte diario a las 15:00, hora de Panamá</span>
        <div><Button variant="secondary" icon={Plus} aria-expanded={creating} onClick={() => setCreating(!creating)}>{creating ? 'Cerrar formulario' : 'Nueva orden'}</Button>
          <Button icon={Clock3} disabled={busy} onClick={() => action('/cuts/run', {}, 'Corte procesado. Consulta los pedidos en preparación.')}>Ejecutar corte</Button></div>
      </div>
      {creating && <NewOrder data={data} clients={clients} scope={scope} action={action} busy={busy} />}
      <div className="operations-grid">
        <Panel title="Órdenes de salida"><OrderTable data={data} select={setSelection} /></Panel>
        {order && <OrderDetail key={order.id} data={data} order={order} busy={busy} action={action} />}
      </div>
    </div>
  );
}

function EligibleOrderSelect({ orders, selected, onChange }) {
  return (
    <Field label="Pedido" full>
      <select name="order_id" value={selected || ''} onChange={(event) => onChange(Number(event.target.value))} required>
        {orders.map((row) => <option key={row.id} value={row.id}>{row.external_id} · {row.buyer}</option>)}
      </select>
    </Field>
  );
}

export function Appointments({ data, busy, action }) {
  const [selected, setSelected] = useState(null);
  const eligible = data.orders.filter((row) => ['RESERVED', 'IN_PREPARATION', 'READY'].includes(row.status));
  const order = eligible.find((row) => row.id === selected) || eligible[0];
  const appointment = order && data.appointments.find((row) => row.order_id === order.id);
  const columns = [
    { label: 'Pedido', render: (row) => <strong className="reference">{data.orders.find((item) => item.id === row.order_id)?.external_id || `#${row.order_id}`}</strong> },
    { label: 'Transportista', render: (row) => row.carrier },
    { label: 'Franja · Panamá', render: (row) => dateTimeLabel(row.starts_at) },
    { label: 'Estado', render: (row) => <Status value={row.status} /> },
  ];

  return (
    <div className="view-stack">
      <Panel title="Programar cita" className="form-panel">
        {order ? <>
          <div className="form-inset"><EligibleOrderSelect orders={eligible} selected={order.id} onChange={setSelected} /></div>
          <AppointmentForm key={`${order.id}-${appointment?.starts_at || ''}`} order={order} appointment={appointment} busy={busy} action={action} />
        </> : <Empty>No hay pedidos disponibles para programar.</Empty>}
      </Panel>
      <Panel title="Agenda de retiros"><Table caption="Agenda de retiros" columns={columns} rows={data.appointments} /></Panel>
    </div>
  );
}

export function Pickups({ data, busy, action, operator }) {
  const [selected, setSelected] = useState(null);
  const [selectedProof, setSelectedProof] = useState(null);
  const eligible = data.orders.filter((row) => row.status === 'READY' && data.appointments.some((item) => item.order_id === row.id && item.status === 'CONFIRMED'));
  const order = eligible.find((row) => row.id === selected) || eligible[0];
  const appointment = order && data.appointments.find((row) => row.order_id === order.id);
  const receipt = data.pickups.find((row) => row.id === selectedProof) || data.pickups[0];
  const orderRetired = receipt && data.orders.find((row) => row.id === receipt.order_id);

  return (
    <div className="view-stack">
      {operator && <Panel title="Registrar salida física" className="form-panel">
        {order ? <>
          <div className="form-inset"><EligibleOrderSelect orders={eligible} selected={order.id} onChange={setSelected} /></div>
          <PickupForm key={order.id} order={order} appointment={appointment} busy={busy} action={action} />
        </> : <Empty>No hay pedidos listos con cita confirmada.</Empty>}
      </Panel>}
      <Panel title="Retiros completados"><PickupTable data={data} select={setSelectedProof} /></Panel>
      {receipt && (
        <Panel title={`Comprobante de retiro ${receipt.proof}`}>
          <dl className="detail-facts document-facts">
            <div><dt>Pedido</dt><dd>{orderRetired?.external_id || `#${receipt.order_id}`}</dd></div>
            <div><dt>Transportista</dt><dd>{receipt.carrier}</dd></div>
            <div><dt>Salida registrada</dt><dd>{dateTimeLabel(receipt.occurred_at)}</dd></div>
            <div><dt>Bultos entregados</dt><dd>{number(receipt.packages)}</dd></div>
          </dl>
        </Panel>
      )}
    </div>
  );
}

const INCIDENTS = {
  DAMAGED_GOODS: 'Mercancía dañada',
  RECEIPT_VARIANCE: 'Diferencia de recepción',
  STOCK_SHORTAGE: 'Faltante de inventario',
  MISSED_APPOINTMENT: 'Cita perdida',
  OTHER: 'Otra incidencia',
};

export function Incidents({ data, clients, scope, busy, action }) {
  const [company, setCompany] = useState(resolveClient(clients, scope));
  const orders = data.orders.filter((row) => row.client_id === Number(company));
  const columns = [
    { label: 'Incidencia', render: (row) => <><strong>{INCIDENTS[row.kind] || row.kind}</strong><small className="secondary-line">{row.detail}</small></> },
    { label: 'Empresa', render: (row) => clientName(data, row.client_id) },
    { label: 'Registro', render: (row) => dateTimeLabel(row.created_at) },
    { label: 'Estado', render: (row) => <Status value={row.status} /> },
    { label: 'Acción', render: (row) => row.status === 'OPEN' && <Button variant="secondary" className="small-button" icon={Check} disabled={busy} onClick={() => action(`/incidents/${row.id}/resolve`, {}, 'Incidencia resuelta.')}>Resolver</Button> },
  ];
  return (
    <div className="view-stack">
      <ActionForm title="Registrar incidencia" submitLabel="Guardar incidencia" icon={Plus} disabled={busy || !clients.length}
        onSubmit={(body) => action('/incidents', { ...body, client_id: Number(body.client_id), order_id: body.order_id ? Number(body.order_id) : null }, 'Incidencia registrada.')}>
        <ClientField clients={clients} value={company} setValue={setCompany} />
        <Field label="Pedido asociado"><select name="order_id" key={company} defaultValue=""><option value="">Sin pedido asociado</option>{orders.map((row) => <option value={row.id} key={row.id}>{row.external_id}</option>)}</select></Field>
        <Field label="Tipo de incidencia"><select name="kind" defaultValue="MISSED_APPOINTMENT">{Object.entries(INCIDENTS).map(([key, label]) => <option value={key} key={key}>{label}</option>)}</select></Field>
        <Field label="Detalle" full><textarea name="detail" rows="2" required /></Field>
      </ActionForm>
      <Panel title="Registro de incidencias"><Table caption="Incidencias de almacén" columns={columns} rows={data.incidents} /></Panel>
      <Panel title="Trazabilidad de operaciones"><Timeline events={data.events} /></Panel>
    </div>
  );
}

export function Billing({ data, clients, scope, busy, action, operator }) {
  const [selected, setSelected] = useState(null);
  const invoice = data.invoices.find((row) => row.id === selected) || data.invoices[0];
  const lineColumns = [
    { label: 'Servicio', render: (row) => row.description },
    { label: 'Cantidad', align: 'right', render: (row) => number(row.quantity) },
    { label: 'Tarifa', align: 'right', render: (row) => money(row.unit_cents) },
    { label: 'Importe', align: 'right', render: (row) => money(row.total_cents) },
  ];

  return (
    <div className="view-stack">
      {operator && <div className="two-columns">
        <ActionForm title="Registrar almacenaje" submitLabel="Registrar cargo" icon={Plus} disabled={busy || !clients.length}
          onSubmit={(body) => action('/billing/storage', { ...body, client_id: Number(body.client_id), pallet_days: Number(body.pallet_days) }, 'Cargo por almacenaje registrado.')}>
          <Field label="Empresa"><ClientSelect clients={clients} defaultValue={resolveClient(clients, scope)} /></Field>
          <Field label="Palés-día"><input type="number" name="pallet_days" min="1" step="1" required /></Field>
          <Field label="Referencia del cargo" full><input name="reference" required placeholder="ALM-001" /></Field>
        </ActionForm>
        <ActionForm title="Facturar servicios" submitLabel="Generar factura" icon={FileText} disabled={busy || !clients.length}
          onSubmit={(body) => action('/invoices', { ...body, client_id: Number(body.client_id) }, (result) => `Factura ${result.number || 'de demostración'} generada.`)}>
          <Field label="Empresa"><ClientSelect clients={clients} defaultValue={resolveClient(clients, scope)} /></Field>
          <Field label="Período"><input type="month" name="period" defaultValue={dateKey().slice(0, 7)} required /></Field>
        </ActionForm>
      </div>}
      <Panel title="Facturas de servicios"><InvoiceTable data={data} select={setSelected} /></Panel>
      {invoice && <Panel title={`Detalle de ${invoice.number}`}>
        <Table caption="Servicios facturados" columns={lineColumns} rows={invoice.lines} />
        <div className="invoice-total"><span>Total facturado</span><strong>{money(invoice.total_cents)}</strong></div>
      </Panel>}
    </div>
  );
}
