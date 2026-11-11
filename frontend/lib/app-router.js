const ROUTES = Object.freeze({
  rewards: "#/rewards",
  learning: "#/learning",
  cards: "#/learning/cards",
  'grammar-list': '#/learning/grammar-list',
  comprehensive: "#/learning/comprehensive",
  "meaning-practice": "#/learning/meaning-practice",
  "connection-practice": "#/learning/connection-practice",
  me: "#/me",
  profile: '#/me/profile',
  settings: '#/me/settings',
  security: '#/me/security',
  'clear-learning-data': '#/me/clear-learning-data',
  'delete-account': '#/me/delete-account',
  about: '#/about',
  'confirm-email-change': '#/confirm-email-change',
  login: '#/login',
  register: '#/register',
  'verify-email': '#/verify-email',
  'forgot-password': '#/forgot-password',
  'reset-password': '#/reset-password',
  'account-status': '#/me/account-status'
});

export const ACCOUNT_ROUTES = Object.freeze(['login', 'register', 'verify-email', 'forgot-password', 'reset-password', 'account-status']);

export function routeToken(hash) {
  const path = String(hash ?? '').split('?')[0];
  if (!['#/verify-email', '#/reset-password', '#/confirm-email-change'].includes(path)) return '';
  const token = new URLSearchParams(String(hash).split('?')[1] ?? '').get('token') ?? '';
  return /^[A-Za-z0-9_-]{1,256}$/.test(token) ? token : '';
}

export function resolveRoute(hash) {
  return Object.entries(ROUTES).find(([, path]) => path === String(hash ?? '').split('?')[0])?.[0] ?? "learning";
}

export function canonicalHash(hash) {
  const path = String(hash ?? '').split('?')[0];
  if (!Object.values(ROUTES).includes(path)) return ROUTES.learning;
  const token = routeToken(hash);
  return token ? `${path}?token=${encodeURIComponent(token)}` : path;
}

export function safeIntendedHash(hash) {
  if (typeof hash === 'string' && hash.startsWith('#/confirm-email-change?') && routeToken(hash) && canonicalHash(hash) === hash) return hash;
  return typeof hash === 'string' && Object.entries(ROUTES).some(([route, path]) => !ACCOUNT_ROUTES.includes(route) && path === hash) ? hash : null;
}

export function navigateTo(route, locationLike = globalThis.location) {
  locationLike.hash = ROUTES[route] ?? ROUTES.learning;
}
