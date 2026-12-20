import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";
import { Cards } from "@/components/Cards";
import { current, read, favorites } from "@/lib/dal";
import type { Course } from "@/lib/types";
export default async function Home() {
  const [rows, user] = await Promise.all([read<Course[]>("/courses?page_size=3"), current()]);
  return (
    <>
      <section className="hero">
        <div className="orbit" aria-hidden="true" />
        <div className="heroCopy">
          <span className="kicker">Creative technology & computer science</span>
          <h1>
            Build your next <br />
            <em>skill.</em>
          </h1>
          <p>
            Explore animation, game development, software engineering and AI. Pick a course and learn at
            your own pace.
          </p>
          <div className="row">
            <Link href="/courses" className="btn white">
              Explore courses <ArrowRight size={18} />
            </Link>
            <Link href="/chat" className="btn glass">
              <Sparkles size={17} />
              Ask AI Tutor
            </Link>
          </div>
        </div>
      </section>
      <div className="between section">
        <h2>Popular courses</h2>
        <Link className="textlink" href="/courses">
          View all <ArrowRight size={16} />
        </Link>
      </div>
      <Cards
        rows={rows}
        saved={user?.role === "student" ? (await favorites(user)).map((c) => c.id) : undefined}
      />
    </>
  );
}
