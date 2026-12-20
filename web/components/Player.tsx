"use client";
import { useEffect, useRef, useState } from "react";
import { request } from "@/lib/client";

export default function Player({
  id,
  start,
  save,
  duration,
}: {
  id: number;
  start: number;
  save: boolean;
  duration: number;
}) {
  const last = useRef(0),
    [err, error] = useState("");
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const element = video.current;
    if (!element) return;
    // Metadata may already be available when React hydrates the element.
    const restore = () => {
      last.current = Date.now();
      if (start > 0 && start < element.duration && element.currentTime < 0.1) {
        element.currentTime = start;
      }
    };
    if (element.readyState >= 1) restore();
    else element.addEventListener("loadedmetadata", restore, { once: true });
    return () => element.removeEventListener("loadedmetadata", restore);
  }, [id, start]);
  function report(v: HTMLVideoElement, paused: boolean) {
    if ((!paused && v.paused) || !save || !Number.isFinite(v.currentTime) || v.readyState === 0) return;
    const now = Date.now();
    if (!paused && now - last.current < 15000) return;
    last.current = now;
    void request(
      "/lessons/" + id + "/position",
      "PUT",
      { positionSeconds: Math.min(duration, Math.floor(v.currentTime)) },
      true
    ).catch(() => error("Your place couldn’t be saved. Pause to retry."));
  }
  return (
    <>
      <video
        controls
        preload="metadata"
        playsInline
        aria-label="Lesson video"
        src={"/api/lessons/" + id + "/video"}
        ref={video}
        onTimeUpdate={(e) => report(e.currentTarget, false)}
        onPause={(e) => report(e.currentTarget, true)}
        onError={() => error("This video couldn’t load. Refresh the page or check your sign-in.")}
      />
      {err && <p role="alert">{err}</p>}
    </>
  );
}
