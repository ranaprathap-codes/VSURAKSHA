"use client";

import Link from "next/link";
import { useState } from "react";
import { useSession } from "@/providers/SessionProvider";
import ApiHealth from "./ApiHealth";
import { SessionBar } from "./exchange/SessionBar";
import { Icon } from "./Icon";

const navigation = [
  { href: "/exchange", label: "Solution Exchange", icon: "shield" },
  { href: "/threat-intelligence", label: "Intelligence", icon: "brain" },
  { href: "/awareness", label: "Awareness", icon: "book" },
  { href: "/security-lab", label: "Cyber Lab", icon: "lab" },
  { href: "/enterprise", label: "Enterprise", icon: "building" },
  { href: "/assurance", label: "Assurance", icon: "check" },
];

export default function SiteHeader() {
  const [open, setOpen] = useState(false);
  const { actor } = useSession();

  return (
    <header className="vs-header">
      <div className="vs-header-inner">
        <Link className="vs-brand" href="/" aria-label="V-SURAKSHA home" onClick={() => setOpen(false)}>
          <span className="vs-brand-mark"><Icon name="shield" size={20} /></span>
          <span>V<strong>SURAKSHA</strong></span>
        </Link>
        <nav className="vs-desktop-nav" aria-label="Primary">
          {navigation.map((item) => (
            <Link href={item.href} key={item.href}>{item.label}</Link>
          ))}
        </nav>
        <div className="vs-header-actions">
          <ApiHealth />
          <SessionBar />
          {!actor ? (
            <Link className="vs-button vs-button-secondary vs-sign-in" href="/sign-in">Sign in</Link>
          ) : (
            <Link className="vs-button vs-button-secondary vs-sign-in" href="/account">Account</Link>
          )}
          <button
            className="vs-menu-button"
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={open}
            onClick={() => setOpen((value) => !value)}
          >
            <span />
            <span />
          </button>
        </div>
      </div>
      {open && (
        <nav className="vs-mobile-nav" aria-label="Mobile navigation">
          {navigation.map((item) => (
            <Link href={item.href} key={item.href} onClick={() => setOpen(false)}>
              <Icon name={item.icon} /> {item.label}
            </Link>
          ))}
          <Link href="/reports" onClick={() => setOpen(false)}>Report &amp; Trace</Link>
          <Link href="/verification" onClick={() => setOpen(false)}>Verification</Link>
          <Link href="/community" onClick={() => setOpen(false)}>Community</Link>
          <Link href="/certifications" onClick={() => setOpen(false)}>Certifications</Link>
          <Link href="/admin/system" onClick={() => setOpen(false)}>Administration</Link>
          <Link href={actor ? "/account" : "/sign-in"} onClick={() => setOpen(false)}>
            {actor ? "Account & Profile" : "Sign in"}
          </Link>
        </nav>
      )}
    </header>
  );
}
