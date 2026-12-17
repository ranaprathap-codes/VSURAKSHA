import Link from "next/link";
import SiteHeader from "@/components/SiteHeader";
import { SessionProvider } from "@/providers/SessionProvider";
import "./globals.css";

export const metadata = {
  title: "V-SURAKSHA — Intelligence. Collaboration. Protection.",
  description:
    "Collaborative cybersecurity and financial threat intelligence: verified reporting, Scam Solution Exchange, awareness learning, safe simulations and independent V-SEC security assurance.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <SessionProvider>
          <SiteHeader />
          <main className="vs-main">{children}</main>
          <footer className="vs-footer">
            <div>
              <span className="vs-brand-mark"><span>V</span></span>
              <span>V-SURAKSHA · Intelligence. Collaboration. Protection.</span>
            </div>
            <nav aria-label="Footer">
              <Link href="/exchange">Solution Exchange</Link>
              <Link href="/threat-intelligence">Threat Map &amp; Graph</Link>
              <Link href="/certifications">V-SEC Verifier</Link>
              <Link href="/about">About</Link>
              <Link href="/legal/privacy">Privacy</Link>
              <Link href="/legal/terms">Terms</Link>
              <Link href="/status">Status</Link>
            </nav>
          </footer>
        </SessionProvider>
      </body>
    </html>
  );
}
