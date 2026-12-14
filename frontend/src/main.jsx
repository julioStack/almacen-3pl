import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowDownToLine, ArrowUpFromLine, BarChart3, Boxes, Building2, CalendarDays,
  ClipboardList, LayoutDashboard, LogOut, Menu, Monitor, PackageCheck, ReceiptText,
  RefreshCw, ShieldAlert, Warehouse, X,
} from 'lucide-react';
import { Button, ClientSelect, Loading, Notice } from './components.jsx';
import { Appointments, Billing, Customers, Incidents, Orders, Pickups, Receipts } from './operations.jsx';
import { Dashboard, Inventory, Portal, Reports } from './screens.jsx';
import { apiErrorMessage, dateKey, dateLabel, DEMO_PASSWORD, request, saveFile } from './lib.js';
import './styles.css';

const SESSION_KEY = 'almacen-3pl.session';
const PAGES = {
  dashboard: { label: 'Dashboard', title: 'Dashboard de bodega', icon: LayoutDashboard, detail: 'Existencias, ritmo de preparación y citas de retiro.' },
  clientes: { label: 'Clientes y productos', title: 'Clientes y productos', icon: Building2, detail: 'Empresas atendidas por la bodega y su catálogo.' },
  ingresos: { label: 'Ingresos de mercancía', title: 'Ingresos de mercancía', icon: ArrowDownToLine, detail: 'Registra las unidades verificadas al recibir mercancía.' },
  inventario: { label: 'Inventario', title: 'Inventario', icon: Boxes, detail: 'Unidades físicas, reservadas y disponibles de cada producto.' },
  pedidos: { label: 'Pedidos y cortes', title: 'Pedidos, cortes y empaque', icon: ClipboardList, detail: 'Gestiona las órdenes del vendedor y prepara la mercancía para retiro.' },
  citas: { label: 'Citas de retiro', title: 'Citas de retiro', icon: CalendarDays, detail: 'Asigna una franja de carga al transportista designado por el comprador.' },
  salidas: { label: 'Salidas', title: 'Salidas y comprobantes', icon: ArrowUpFromLine, detail: 'Confirma la entrega física y consulta los comprobantes de retiro.' },
  portal: { label: 'Portal por cliente', title: 'Portal por cliente', icon: Monitor, detail: 'Consulta los ingresos, existencias, pedidos, retiros y facturas de la empresa.' },
  incidencias: { label: 'Incidencias y trazabilidad', title: 'Incidencias y trazabilidad', icon: ShieldAlert, detail: 'Atiende diferencias de mercancía, incidencias de cita y cambios operativos.' },
  informes: { label: 'Informes', title: 'Informes', icon: BarChart3, detail: 'Consulta y exporta los movimientos de mercancía.' },
  facturacion: { label: 'Facturación', title: 'Facturación', icon: ReceiptText, detail: 'Consulta los cargos por servicios de bodega y sus facturas de demostración.' },
};

const OPERATOR_NAV = [
  { title: 'Operación', routes: ['dashboard', 'clientes', 'ingresos', 'inventario', 'pedidos', 'citas', 'salidas'] },
  { title: 'Seguimiento', routes: ['portal', 'incidencias', 'informes', 'facturacion'] },
];
const CLIENT_NAV = [{ title: 'Mi empresa', routes: ['portal', 'inventario', 'salidas', 'informes', 'facturacion'] }];

function savedSession() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(SESSION_KEY));
    return saved?.token && saved?.user?.role ? saved : null;
  } catch {
    return null;
  }
}

function Brand() {
  return <div className="brand"><span className="brand-symbol"><Warehouse size={25} aria-hidden="true" /></span><span>Almacén <strong>3PL</strong></span></div>;
}

function Login({ onLogin, busy, error }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  function submit(event) {
    event.preventDefault();
    onLogin(email, password);
  }

  return (
    <main className="login-layout">
      <section className="login-intro">
        <Brand />
        <div className="login-heading">
          <span className="login-overline">Operación logística en Panamá</span>
          <h1>Gestión de almacén</h1>
          <p>Controla la recepción, el inventario y los retiros programados de las empresas que atiende la bodega.</p>
          <div className="login-flow" aria-label="Flujo de almacén">
            <div><ArrowDownToLine size={23} aria-hidden="true" /><span>Ingreso</span></div>
            <div><Boxes size={23} aria-hidden="true" /><span>Inventario</span></div>
            <div><PackageCheck size={23} aria-hidden="true" /><span>Retiro</span></div>
          </div>
        </div>
      </section>
      <section className="login-right">
        <div className="login-card">
          <h2>Iniciar sesión</h2>
          <form onSubmit={submit}>
            <label className="field"><span>Correo electrónico</span><input type="email" name="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
            <label className="field"><span>Contraseña</span><input type="password" name="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
            {error && <Notice variant="error">{error}</Notice>}
            <Button type="submit" disabled={busy}>{busy ? 'Ingresando…' : 'Entrar'}</Button>
          </form>
          <div className="login-demo">
            <p>Accesos de demostración</p>
            <div className="demo-buttons">
              {[
                ['Operador', 'operador@demo.test'],
                ['Cliente Andina', 'andina@demo.test'],
                ['Cliente Istmo', 'istmo@demo.test'],
              ].map(([label, account]) => <Button key={account} variant="secondary" disabled={busy} onClick={() => onLogin(account, DEMO_PASSWORD)}>{label}</Button>)}
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}

function Sidebar({ nav, active, user, visible, open, logout }) {
  return (
    <aside className={`sidebar${visible ? ' sidebar-visible' : ''}`}>
      <div className="sidebar-brand"><Brand /><button className="icon-button sidebar-close" type="button" onClick={open} aria-label="Cerrar menú"><X size={21} aria-hidden="true" /></button></div>
      <nav aria-label="Módulos del almacén">
        {nav.map((group) => (
          <div className="nav-group" key={group.title}>
            <p>{group.title}</p>
            {group.routes.map((id) => {
              const page = PAGES[id];
              const Icon = page.icon;
              return <a key={id} href={`#${id}`} aria-current={active === id ? 'page' : undefined} onClick={visible ? open : undefined}><Icon size={19} aria-hidden="true" /><span>{page.label}</span></a>;
            })}
          </div>
        ))}
      </nav>
      <div className="sidebar-account">
        <div className="account-badge" aria-hidden="true">{user.name?.slice(0, 1) || user.email.slice(0, 1).toUpperCase()}</div>
        <div className="account-name"><strong>{user.name || user.email}</strong><small>{user.role === 'OPERATOR' ? 'Operador de bodega' : 'Empresa cliente'}</small></div>
        <button className="icon-button logout" type="button" aria-label="Cerrar sesión" title="Cerrar sesión" onClick={logout}><LogOut size={20} aria-hidden="true" /></button>
      </div>
    </aside>
  );
}

function usePage() {
  const [route, setRoute] = useState(window.location.hash.slice(1));

  useEffect(() => {
    function navigate() {
      setRoute(window.location.hash.slice(1));
      window.scrollTo(0, 0);
    }
    window.addEventListener('hashchange', navigate);
    return () => window.removeEventListener('hashchange', navigate);
  }, []);

  return route;
}

function App() {
  const [session, setSession] = useState(savedSession);
  const [scope, setScope] = useState('');
  const [data, setData] = useState(null);
  const [clients, setClients] = useState([]);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [menuOpen, setMenuOpen] = useState(false);
  const route = usePage();
  const operator = session?.user.role === 'OPERATOR';
  const nav = operator ? OPERATOR_NAV : CLIENT_NAV;
  const page = nav.some((group) => group.routes.includes(route)) ? route : operator ? 'dashboard' : 'portal';

  function clearSession() {
    sessionStorage.removeItem(SESSION_KEY);
    setSession(null);
    setScope('');
    setData(null);
    setClients([]);
    setMenuOpen(false);
    setLoadError('');
    setNotice(null);
  }

  useEffect(() => {
    if (!session) return undefined;
    const controller = new AbortController();
    const path = scope ? `/workspace?client_id=${encodeURIComponent(scope)}` : '/workspace';
    setLoading(true);
    setLoadError('');
    request(path, { token: session.token, signal: controller.signal })
      .then((next) => {
        if (controller.signal.aborted) return;
        setData(next);
        if (!scope) setClients(next.clients);
      })
      .catch((error) => {
        if (controller.signal.aborted) return;
        if (error.status === 401) {
          clearSession();
          setNotice({ type: 'error', text: 'La sesión venció. Vuelve a ingresar.' });
        } else {
          setLoadError(apiErrorMessage(error));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [scope, session, revision]);

  async function login(email, password) {
    setBusy(true);
    setNotice(null);
    try {
      const account = await request('/auth/login', { body: { email, password } });
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(account));
      setLoading(true);
      setSession(account);
      window.location.hash = account.user.role === 'OPERATOR' ? 'dashboard' : 'portal';
    } catch (error) {
      setNotice({ type: 'error', text: apiErrorMessage(error) });
    } finally {
      setBusy(false);
    }
  }

  async function action(path, body, success) {
    setBusy(true);
    setNotice(null);
    try {
      const result = await request(path, { token: session.token, body });
      setNotice({ type: 'success', text: typeof success === 'function' ? success(result) : success });
      setRevision((value) => value + 1);
      return result;
    } catch (error) {
      if (error.status === 401) clearSession();
      setNotice({ type: 'error', text: apiErrorMessage(error) });
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function download(fields) {
    setNotice(null);
    if (fields.from_date && fields.to_date && fields.from_date > fields.to_date) {
      setNotice({ type: 'error', text: 'La fecha desde debe ser anterior o igual a la fecha hasta.' });
      return;
    }
    const query = new URLSearchParams();
    for (const [name, value] of Object.entries(fields)) if (value) query.set(name, value);
    setBusy(true);
    try {
      const file = await request(`/reports/movements.csv?${query}`, { token: session.token, format: 'blob' });
      saveFile(file, `movimientos-almacen-${dateKey()}.csv`);
      setNotice({ type: 'success', text: 'Informe de movimientos descargado.' });
    } catch (error) {
      if (error.status === 401) clearSession();
      setNotice({ type: 'error', text: apiErrorMessage(error) });
    } finally {
      setBusy(false);
    }
  }

  if (!session) return <Login onLogin={login} busy={busy} error={notice?.text} />;

  const pageComponents = {
    dashboard: Dashboard, clientes: Customers, ingresos: Receipts, inventario: Inventory,
    pedidos: Orders, citas: Appointments, salidas: Pickups, portal: Portal,
    incidencias: Incidents, informes: Reports, facturacion: Billing,
  };
  const View = pageComponents[page];
  const formClients = scope && page !== 'informes' ? clients.filter(({ id }) => String(id) === scope) : clients;

  return (
    <div className="app-shell">
      <Sidebar nav={nav} visible={menuOpen} active={page} user={session.user} open={() => setMenuOpen(!menuOpen)} logout={clearSession} />
      {menuOpen && <button className="nav-overlay" type="button" aria-label="Cerrar menú" onClick={() => setMenuOpen(false)} />}
      <main className="workspace" id="contenido">
        <div className="workspace-inner">
          <header className="workspace-header">
            <div className="header-row">
              <div className="heading-title"><button className="icon-button mobile-menu" type="button" onClick={() => setMenuOpen(true)} aria-label="Abrir módulos" aria-expanded={menuOpen}><Menu size={24} aria-hidden="true" /></button><h1>{PAGES[page].title}</h1></div>
              <span className="today"><CalendarDays size={17} aria-hidden="true" />{dateLabel(new Date())}</span>
            </div>
            <div className="header-row header-tools">
              <p>{PAGES[page].detail}</p>
              <div className="header-actions">
                {operator && <label className="scope"><span>Empresa</span><ClientSelect clients={clients} value={scope} all required={false} onChange={(event) => {
                  setScope(event.target.value);
                  setData(null);
                  setNotice(null);
                  setLoading(true);
                }} /></label>}
                <button className="icon-button refresh" type="button" title="Actualizar datos" aria-label="Actualizar datos" disabled={loading || busy} onClick={() => setRevision((value) => value + 1)}><RefreshCw size={18} aria-hidden="true" /></button>
              </div>
            </div>
          </header>
          {notice && <Notice variant={notice.type}>{notice.text}</Notice>}
          {loadError && <Notice variant="error">{loadError}</Notice>}
          {data ? <View key={`${page}-${scope}`} data={data} clients={formClients} scope={scope} busy={busy || loading} action={action} operator={operator} onDownload={download} /> : loading && <Loading />}
        </div>
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
