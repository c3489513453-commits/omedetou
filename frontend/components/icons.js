const iconPaths = {
  star: '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-2.9-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z" />',
  exit: '<path d="M14 4h5v16h-5" /><path d="M10 8 6 12l4 4M6 12h9" />',
  layers: '<path d="m12 3-8 4.5 8 4.5 8-4.5L12 3Z" /><path d="m4 12 8 4.5 8-4.5M4 16.5l8 4.5 8-4.5" />',
  arrowLeft: '<path d="m15 18-6-6 6-6" />',
  arrowRight: '<path d="m9 18 6-6-6-6" />',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H11v17H6.5A2.5 2.5 0 0 0 4 22V5.5Z" /><path d="M20 5.5A2.5 2.5 0 0 0 17.5 3H13v17h4.5A2.5 2.5 0 0 1 20 22V5.5Z" />',
  puzzle: '<path d="M8.5 3H4a1 1 0 0 0-1 1v4.5a2.5 2.5 0 1 1 0 5V20a1 1 0 0 0 1 1h6.5a2.5 2.5 0 1 1 5 0H20a1 1 0 0 0 1-1v-4.5a2.5 2.5 0 1 1 0-5V4a1 1 0 0 0-1-1h-6.5a2.5 2.5 0 1 0-5 0Z" />',
  user: '<circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /><path d="m19 5 1-2m1 5 2-1" />',
  "circle-check": '<circle cx="12" cy="12" r="9" /><path d="m8 12 2.5 2.5L16.5 8" />',
  link: '<path d="M10 13a5 5 0 0 0 7.1.1l2-2a5 5 0 0 0-7.1-7.1l-1.1 1.1" /><path d="M14 11a5 5 0 0 0-7.1-.1l-2 2A5 5 0 0 0 12 20l1.1-1.1" />',
  volume: '<path class="audio-speaker" d="M11 5 6.5 9H3v6h3.5l4.5 4V5Z" /><path class="audio-wave audio-wave--near" d="M15 9a4 4 0 0 1 0 6" /><path class="audio-wave audio-wave--far" d="M18 6a8 8 0 0 1 0 12" />'
};

export function icon(name) {
  const path = iconPaths[name];
  if (!path) return "";
  return `<svg aria-hidden="true" data-icon="${name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;
}
