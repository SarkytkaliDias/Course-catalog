import Link from "next/link";
import { BookOpen, CircleCheck, PlayCircle, Award, ArrowUpRight } from "lucide-react";
import { logout } from "../actions";
import { SignOut } from "@/components/SignOut";
import { verifySession, read } from "@/lib/dal";
import type { Profile, Receipt } from "@/lib/types";
import { CertificateRow } from "@/components/Certificates";
import ProfileCard from "@/components/ProfileCard";
import "./account.css";

export default async function Account() {
  const user = await verifySession("/account");
  const student = user.role === "student";
  const [profile, certificates] = await Promise.all([
    read<Profile>("/account"),
    student ? read<Receipt[]>("/account/certificates") : [],
  ]);
  return (
    <div className="account">
      <div className="between acctTitle">
        <h1>My account</h1>
        <form action={logout}>
          <SignOut />
        </form>
      </div>
      <div className="acctGrid">
        <ProfileCard key={user.id} user={user} data={profile} />
        {student ? (
          <div className="acctLearning">
            <section className="panel">
              <div className="between">
                <h2>Learning progress</h2>
                <Link href="/my-courses" className="textlink">
                  My courses <ArrowUpRight size={15} />
                </Link>
              </div>
              <div className="acctStats">
                <div>
                  <BookOpen />
                  <strong>{profile.activeCourses}</strong>
                  <span>Active courses</span>
                </div>
                <div>
                  <CircleCheck />
                  <strong>{profile.completedCourses}</strong>
                  <span>Completed courses</span>
                </div>
                <div>
                  <PlayCircle />
                  <strong>{profile.completedLessons}</strong>
                  <span>Lessons completed</span>
                </div>
              </div>
              <div className="between acctPercent">
                <b>Overall progress</b>
                <b>{profile.percent}%</b>
              </div>
              <progress value={profile.percent} max={100} aria-label="Overall progress" />
              <p className="acctFoot">
                {profile.totalLessons
                  ? profile.completedLessons +
                    " of " +
                    profile.totalLessons +
                    " published lessons in your enrolled courses"
                  : "Enroll in a course with lessons to start tracking your progress."}
              </p>
            </section>
            <section className="panel">
              <div className="between">
                <h2>Certificates</h2>
                <span className="acctCount">{certificates.filter((c) => !c.revoked).length} earned</span>
              </div>
              {certificates.length ? (
                <div className="acctList">
                  {certificates.map((item) => (
                    <CertificateRow key={item.code} item={item} />
                  ))}
                </div>
              ) : (
                <div className="acctEmpty">
                  <div className="emptyAward">
                    <Award size={31} />
                  </div>
                  <div>
                    <h3>Earn your first certificate</h3>
                    <p>Complete every lesson in a course to unlock your PDF certificate.</p>
                  </div>
                </div>
              )}
            </section>
          </div>
        ) : (
          <div className="acctLearning">
            <section className="panel stack">
              <h2>Administrator workspace</h2>
              <Link href="/admin/courses" className="textlink">
                Manage courses <ArrowUpRight size={16} />
              </Link>
              <Link href="/admin/certificates" className="textlink">
                Manage certificates <ArrowUpRight size={16} />
              </Link>
            </section>
          </div>
        )}
      </div>
    </div>
  );
}
