const ids = [
  "modern-frontend",
  "backend-fastapi",
  "databases-postgresql",
  "api-design",
  "web-security",
  "ai-integration",
  "design-systems",
  "machine-learning",
  "cloud-systems",
  "algorithms",
  "creative-coding",
  "data-visualization",
  "anime-sakuga",
  "ai-filmmaking",
  "ai-video",
  "character-design",
  "digital-art",
  "godot-game",
  "video-editing",
  "web-development",
  "ai-ml",
  "cybersecurity",
];
export const tracks = ids.slice(12);
export function art(id: string) {
  const i = ids.indexOf(id);
  return "/art/" + (i < 0 ? id.length % 12 : i) + ".webp";
}
