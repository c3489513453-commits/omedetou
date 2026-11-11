export function updateAdminNavigation(nav, hash = '') {
  if (!nav) return;
  const links = [...nav.querySelectorAll('a[href^="#/"]')];
  let path = String(hash).replace(/^#/, '').split('?')[0] || '/dashboard';
  if (path === '/sources' || path.startsWith('/sources/')) path = '/processing';
  const current = links.find(link => {
    const target = link.getAttribute('href').slice(1);
    return path === target || path.startsWith(target + '/');
  }) ?? links.find(link => link.getAttribute('href') === '#/dashboard');
  for (const link of links) {
    const selected = link === current;
    link.classList.toggle('is-active', selected);
    if (selected) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}
