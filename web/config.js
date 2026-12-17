// Configuración pública de la web (nada secreto: la key de API-Football vive solo en el Worker).
export const CONFIG = {
  // URL del proxy de Cloudflare (Etapa 2). TODO(pendiente-hideki): completar tras `wrangler deploy`
  // (ver docs/PENDIENTES.md). Vacía = el modo en vivo funciona solo con estado manual.
  PROXY_URL: '',
  // TODO(pendiente-hideki): poner true cuando exista public/img/statsbomb.png (logo del Media Pack).
  LOGO_STATSBOMB: false,
  REPO: 'https://github.com/hideki-ft/Simulador_Champions',
  RAMA_DOCS: 'main',
};
