const paths = {
  console:
    '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
  reports: '<path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6M9 16h6"/>',
  lab: '<ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-38 12 12)"/><ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(38 12 12)"/><circle cx="12" cy="12" r="1"/>',
  agents: '<path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
  book: '<path d="M3 4q5-1 9 2 4-3 9-2v15q-5-1-9 2-4-3-9-2zM12 6v15"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  up: '<path d="M6 18 18 6M7 6h11v11"/>',
  chev: '<path d="m9 6 6 6-6 6"/>',
  scan: '<path d="M8 3H4v4m12-4h4v4M4 17v4h4m12-4v4h-4M3 12h18"/>',
  link: '<path d="m10 14 4-4m-5 6-1 1a4 4 0 0 1-6-6l4-4a4 4 0 0 1 6 0m0 10a4 4 0 0 0 6 0l4-4a4 4 0 0 0-6-6l-1 1" transform="translate(0 -1) scale(.95)"/>',
  globe:
    '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
  shield: '<path d="m12 2 8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6"/>',
  headers:
    '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 9h18m-14 4h4m-4 3h8"/>',
  cookie:
    '<path d="M20.5 13.2A8.8 8.8 0 1 1 10.8 3q-.8 5 4.2 5-.3 4.5 5.5 5.2Z"/><path d="M8 10h.01M8 15h.01M13 16h.01" stroke-width="3"/>',
  cube: '<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>',
  pulse: '<path d="M2 12h5l3-7 4 14 3-7h5"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  pause: '<path d="M9 6v12m6-12v12"/>',
  play: '<path d="m8 5 11 7-11 7z"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  code: '<path d="m7 7-5 5 5 5m10-10 5 5-5 5m-4-14-3 18"/>',
  down: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6l4 2"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  mark: '<path d="m3 18 8-14q1-2 2 0l8 14m-14 1 5-9 5 9"/>',
  flask: '<path d="M9 3h6m-5 0v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M7 15h10"/>',
  folder: '<path d="M3 6h6l2 2h10v11H3z"/>',
  file: '<path d="M6 3h8l5 5v13H6zM14 3v6h5"/>',
  x: '<path d="m6 6 12 12M18 6 6 18"/>',
};
export const icon = (name, size = 18) =>
  '<svg aria-hidden="true" width="' +
  size +
  '" height="' +
  size +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">' +
  (paths[name] || "") +
  "</svg>";
