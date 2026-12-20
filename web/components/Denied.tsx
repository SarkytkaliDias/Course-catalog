import Link from "next/link";
export function Denied() {
  return (
    <div className="panel stack">
      <h1>Insufficient permissions</h1>
      <p>Your account does not have access to this page.</p>
      <Link href="/courses" className="textlink">
        Back to catalog
      </Link>
    </div>
  );
}
