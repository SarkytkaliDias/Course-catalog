import Link from "next/link";
import Nav from "@/components/Nav";
import { current } from "@/lib/dal";
import "./globals.css";
export const dynamic = "force-dynamic";
export const metadata = {
  title: "NEXUS Academy • Course Catalog",
  description: "Explore computer science courses and track your progress.",
};
export default async function Layout({ children }: { children: React.ReactNode }) {
  const user = await current().catch(() => null);
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#content">
          Skip to content
        </a>
        <Nav user={user} />
        <main className="frame" id="content">
          {children}
        </main>
        <footer className="frame between">
          <span>NEXUS Academy</span>
          <Link href="/about">About the academy ↗</Link>
        </footer>
      </body>
    </html>
  );
}
