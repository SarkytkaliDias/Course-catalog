import Link from "next/link";
export default function About() {
  return (
    <article className="narrow stack">
      <span className="kicker">About NEXUS Academy</span>
      <h1>Learn by building.</h1>
      <p>
        Follow a computer science course from its first concept to a practical exercise. You can browse
        the curriculum before signing up.
      </p>
      <h2>Choose a course</h2>
      <p>
        Filter by level, compare credits and preview a lesson after signing in. Enroll to unlock the rest
        of the videos.
      </p>
      <h2>Pick up where you stopped</h2>
      <p>
        Pause to save your place, mark finished lessons and revisit them from My courses. Your completed
        lessons stay on record if you cancel.
      </p>
      <Link className="btn" href="/courses">
        Explore the catalog →
      </Link>
    </article>
  );
}
