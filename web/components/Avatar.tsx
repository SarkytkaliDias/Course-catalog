export const animals = ["fox", "owl", "frog", "bear", "cat", "rabbit"];
export function Avatar({
  name,
  avatar,
  version = 0,
}: {
  name: string;
  avatar: string;
  version?: number;
}) {
  const src =
    avatar === "custom"
      ? "/api/account/avatar?v=" + version
      : animals.includes(avatar)
      ? "/avatars/" + avatar + ".webp"
      : null;
  const initials = name.includes(" ")
    ? name
        .split(/\s+/)
        .slice(0, 2)
        .map((s) => s[0])
        .join("")
    : name.slice(0, 2);
  return (
    <span
      aria-hidden
      className="portrait"
      style={src ? { backgroundImage: "url(" + src + ")" } : undefined}
    >
      {!src && initials.toUpperCase()}
    </span>
  );
}
