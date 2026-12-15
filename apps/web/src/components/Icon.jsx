export function Icon({ name, size = 20, className = "" }) {
  const paths = {
    shield: <path d="M12 3l7 3v5c0 4.8-2.9 8.2-7 10-4.1-1.8-7-5.2-7-10V6l7-3zm0 4v10m-4-6h8" />,
    globe: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></>,
    brain: <><path d="M9 5a3 3 0 00-4 4 3 3 0 00-1 5 3 3 0 004 4h1V5zm6 0a3 3 0 014 4 3 3 0 011 5 3 3 0 01-4 4h-1V5z"/><path d="M9 9h6M9 14h6"/></>,
    book: <><path d="M4 5.5A2.5 2.5 0 016.5 3H11v16H6.5A2.5 2.5 0 004 21.5v-16zM20 5.5A2.5 2.5 0 0017.5 3H13v16h4.5a2.5 2.5 0 012.5 2.5v-16z"/></>,
    lab: <><path d="M9 3h6M10 3v6l-5 9a2 2 0 002 3h10a2 2 0 002-3l-5-9V3"/><path d="M7 15h10"/></>,
    building: <><path d="M4 21V7l8-4 8 4v14M8 9h2m4 0h2M8 13h2m4 0h2M8 17h2m4 0h2M3 21h18"/></>,
    check: <path d="M5 12l4 4L19 6"/>,
    chart: <><path d="M4 20V10m6 10V4m6 16v-7m6 7H2"/><path d="M3 14l5-4 5 2 7-7"/></>,
    users: <><circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0112 0v2M16 5a3 3 0 010 6m1 3a5 5 0 014 5v1"/></>,
    report: <><path d="M6 3h9l3 3v15H6z"/><path d="M15 3v4h4M9 11h6m-6 4h6"/></>,
    bolt: <path d="M13 2L5 14h7l-1 8 8-12h-7l1-8z"/>,
    search: <><circle cx="11" cy="11" r="7"/><path d="M16 16l5 5"/></>,
    arrow: <path d="M5 12h14m-5-5l5 5-5 5"/>,
  };
  return (
    <svg aria-hidden="true" className={className} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      {paths[name] || paths.shield}
    </svg>
  );
}
