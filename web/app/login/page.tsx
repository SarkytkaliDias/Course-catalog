import { redirect } from "next/navigation";
import Auth from "@/components/Auth";
import { current, safeNext } from "@/lib/dal";
export default async function Sign({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  if (await current()) redirect("/my-courses");
  const { next } = await searchParams;
  return <Auth next={safeNext(next)} register={false} expired={true && !!next} />;
}
