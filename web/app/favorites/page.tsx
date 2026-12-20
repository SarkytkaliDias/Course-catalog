import { Cards, Empty } from "@/components/Cards";
import { Denied } from "@/components/Denied";
import { favorites, verifySession } from "@/lib/dal";
export default async function Favorites() {
  const u = await verifySession("/favorites");
  if (u.role !== "student") return <Denied />;
  const items = await favorites(u);
  return (
    <>
      <h1 className="title">Favorites</h1>
      {items.length ? (
        <Cards rows={items} saved={items.map((c) => c.id)} />
      ) : (
        <Empty text="Bookmark a course to save it here." />
      )}
    </>
  );
}
