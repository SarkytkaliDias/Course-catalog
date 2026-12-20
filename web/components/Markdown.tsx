"use client";
import Link from "next/link";
import { useState } from "react";
import { Check, Copy, ExternalLink } from "lucide-react";

export function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [state, set] = useState(label);
  return (
    <button
      type="button"
      className="copyText"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          set("Copied");
        } catch {
          set("Select text to copy");
        }
        setTimeout(() => set(label), 2000);
      }}
    >
      {state === "Copied" ? <Check size={15} /> : <Copy size={15} />}
      {state}
    </button>
  );
}

// Render an explicit Markdown subset as React text nodes. No raw HTML, images or arbitrary URLs.
function inline(text: string) {
  return text
    .split(
      /(\*\*[^*\n]+\*\*|\x60[^\x60\n]+\x60|\[[^\]\n]{1,160}\]\(\/courses\/[a-z0-9-]{1,64}\)|\*[^*\n]+\*)/g
    )
    .map((v, i) => {
      if (i % 2 === 0) return v;
      if (v.startsWith("**")) return <strong key={i}>{v.slice(2, -2)}</strong>;
      if (v.startsWith("*")) return <em key={i}>{v.slice(1, -1)}</em>;
      if (v.startsWith("[")) {
        const at = v.indexOf("](");
        return (
          <Link key={i} className="tLink" href={v.slice(at + 2, -1)}>
            {v.slice(1, at)} <ExternalLink size={13} />
          </Link>
        );
      }
      return <code key={i}>{v.slice(1, -1)}</code>;
    });
}
export default function Markdown({ text }: { text: string }) {
  return (
    <div className="md">
      {text.split("```").map((s, i) => {
        if (i % 2) {
          const split = s.indexOf("\n");
          const code = (split < 0 ? s : s.slice(split + 1)).trimEnd(),
            lang = split < 0 ? "" : s.slice(0, split).trim().slice(0, 25);
          return (
            <div className="snippet" key={i}>
              <div className="between">
                <span>{lang || "Code"}</span>
                <CopyButton label="Copy code" text={code} />
              </div>
              <pre>
                <code>{code}</code>
              </pre>
            </div>
          );
        }
        return (
          <div key={i}>
            {s
              .trim()
              .split("\n")
              .map((line, j) => {
                if (!line.trim()) return <div key={j} className="tGap" />;
                if (/^#{1,6} /.test(line)) return <h3 key={j}>{inline(line.replace(/^#+ /, ""))}</h3>;
                if (/^[-*] /.test(line))
                  return (
                    <div className="tList" key={j}>
                      {inline(line.slice(2))}
                    </div>
                  );
                if (line.startsWith("> "))
                  return <blockquote key={j}>{inline(line.slice(2))}</blockquote>;
                return <p key={j}>{inline(line)}</p>;
              })}
          </div>
        );
      })}
    </div>
  );
}
