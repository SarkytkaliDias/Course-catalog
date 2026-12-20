import { verifySession } from "@/lib/dal";
import Assistant from "@/components/Assistant";
export default async function AssistantPage() {
  await verifySession("/assistant");
  return (
    <section className="assistant stack">
      <span className="kicker">Learning tools</span>
      <h1>AI Assistant</h1>
      <p>Get course suggestions, search by topic or ask a question about this catalog.</p>
      <Assistant mode={process.env.AI_MODE || "mock"} />
    </section>
  );
}
