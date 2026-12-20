export type User = {
  avatar: string;
  avatarVersion: number;
  id: number;
  email: string;
  role: "admin" | "student";
  studentId: number | null;
};
export type Course = {
  id: string;
  title: string;
  description: string;
  level: string;
  credits: number;
  isElective: boolean;
  likes: number;
  enrolledCount: number;
  durationSeconds: number;
  lessonsCount: number;
};
export type Lesson = {
  id: number;
  title: string;
  description?: string;
  durationSeconds: number;
  isPreview: boolean;
  position: number;
  courseId?: string;
  courseTitle?: string;
  hasVideo?: boolean;
  videoSize?: number;
  videoType?: string;
  resources?: string[];
};
export type Progress = {
  completedLessonIds: number[];
  completedLessons: number;
  totalLessons: number;
  percent: number;
  nextLessonId: number | null;
  resumeLessonId: number | null;
  positionSeconds: number;
};
export type Hit = { courseId: string; title: string; score: number };
export type Issue = { field: string; message: string };
export type Failure = { detail?: string; errors?: Issue[] };
export const clock = (s: number) =>
  [Math.floor(s / 60), s % 60].map((n) => String(n).padStart(2, "0")).join(":");
export function reason(e: unknown) {
  return e instanceof Error ? e.message : "Something went wrong. Please try again.";
}

export type Profile = {
  name: string;
  bio: string;
  avatar: string;
  avatarVersion: number;
  activeCourses: number;
  completedCourses: number;
  completedLessons: number;
  totalLessons: number;
  percent: number;
};
export type Proof = { studentName: string; courseTitle: string; issuedOn: string };
export type Receipt = Proof & { code: string; courseId: string | null; revoked: boolean };
