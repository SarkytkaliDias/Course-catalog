"use client";
export default function ErrorPage({ retry }: { retry: () => void }) {
  return (
    <section className="panel stack">
      <h1>Connection interrupted</h1>
      <p role="alert">We couldn’t load this page. Check the course service and try again.</p>
      <button className="btn" onClick={retry}>
        Retry
      </button>
    </section>
  );
}
