import { writeFileSync } from 'node:fs';

const automationKey = process.env.AUTOMATION_KEY;
if (!automationKey) throw new Error('Falta AUTOMATION_KEY para inicializar n8n.');

const smtpPort = Number(process.env.ALMACEN_SMTP_PORT || '1025');
if (!Number.isInteger(smtpPort) || smtpPort < 1 || smtpPort > 65535) {
  throw new Error('ALMACEN_SMTP_PORT debe ser un puerto TCP válido.');
}

const credentials = [
  {
    id: 'AlmacenApiAuth01',
    name: 'Almacén · API interna',
    type: 'httpHeaderAuth',
    data: { name: 'X-Automation-Key', value: automationKey },
  },
  {
    id: 'AlmacenMailpit01',
    name: 'Almacén · SMTP de demostración',
    type: 'smtp',
    data: {
      host: process.env.ALMACEN_SMTP_HOST || 'mailpit',
      port: smtpPort,
      secure: false,
      disableStartTls: true,
      user: '',
      password: '',
    },
  },
];

writeFileSync(process.argv[2], JSON.stringify(credentials), { mode: 0o600 });
