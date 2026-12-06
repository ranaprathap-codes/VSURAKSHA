import "./globals.css";

export const metadata = {
  title: "V-SURAKSHA — Intelligence. Collaboration. Protection.",
  description:
    "Collaborative cybersecurity and financial threat intelligence: verified reporting, awareness learning, safe simulations and independent assessment.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <header className="border-b border-[var(--vs-border)] bg-[var(--vs-bg-surface)]">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
            <span className="text-lg font-semibold tracking-tight">
              V<strong>SURAKSHA</strong>
            </span>
            <nav aria-label="Primary" className="hidden gap-6 text-sm text-[var(--vs-text-secondary)] sm:flex">
              <a href="/">Home</a>
              <a href="/threat-intelligence">Threat Intelligence</a>
              <a href="/awareness">Awareness</a>
              <a href="/about">About</a>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-10">{children}</main>
        <footer className="border-t border-[var(--vs-border)] py-6 text-center text-xs text-[var(--vs-text-secondary)]">
          Planning baseline — no features are implemented or verified yet.
        </footer>
      </body>
    </html>
  );
}
