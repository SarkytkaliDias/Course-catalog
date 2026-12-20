import Link from "next/link";
import { Clock3, Heart, Video, ArrowUpRight } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Favorite } from "./Actions";
import { art } from "@/lib/art";
import { clock, type Course, type Progress } from "@/lib/types";

export function Cover({ id }: { id: string }) {
  return (
    <div aria-hidden="true" className="cover" style={{ backgroundImage: "url(" + art(id) + ")" }} />
  );
}
export function Cards({ rows, saved }: { rows: Course[]; saved?: string[] }) {
  if (!rows.length) return <Empty />;
  return (
    <div className="tiles">
      {rows.map((c) => (
        <Card key={c.id} className="course">
          <Cover id={c.id} />
          {saved && (
            <div className="pin">
              <Favorite id={c.id} saved={saved.includes(c.id)} />
            </div>
          )}
          <div className="copy">
            <div className="row muted tiny">
              <span className={"level " + c.level}>{c.level}</span>
              <span>{c.credits} credits</span>
              {c.isElective && <span>Elective</span>}
            </div>
            <h3>
              <Link href={"/courses/" + c.id}>
                {c.title}
                <ArrowUpRight size={18} />
              </Link>
            </h3>
            <p className="line-clamp-2">{c.description}</p>
            <div className="meta row">
              <Video />
              {c.lessonsCount} lessons <Clock3 />
              {clock(c.durationSeconds)}
              <Heart className="push" />
              {c.likes}
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
export function Empty({ text = "No courses here yet." }: { text?: string }) {
  return (
    <div className="panel stack">
      <h2>{text}</h2>
      <Link href="/courses" className="textlink">
        Browse all courses →
      </Link>
    </div>
  );
}
export function Meter({ p }: { p: Progress }) {
  return (
    <div className="meter">
      <div className="between">
        <span>
          {p.completedLessons} of {p.totalLessons} lessons complete
        </span>
        <b>{p.percent}%</b>
      </div>
      <progress aria-label="Course progress" max="100" value={p.percent} />
    </div>
  );
}
