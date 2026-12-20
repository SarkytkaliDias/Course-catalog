import Link from "next/link";
export default function Missing() {
  return (
    <section className="panel stack">
      <span className="kicker">404</span>
      <h1>Page not found</h1>
      <p>This link may be outdated.</p>
      <Link className="btn" href="/courses">
        Back to catalog
      </Link>
    </section>
  );
}
