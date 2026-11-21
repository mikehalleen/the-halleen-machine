import { useEffect, useRef, type ReactNode } from "react";
import { useCommand, useProject } from "../api/client";
import type { FeedEntry } from "../api/types";

/**
 * The agent stopped with its goal reached: what it achieved and why it stopped, as a card with
 * nothing to press. While it waits on the user it counts in the yellow badges (the bar, Home,
 * the panel toggle); having it on screen -- the card in view, the window in front -- is seeing
 * it (`ack_report`), and the yellow goes. A note to the agent answers it the same way.
 */
export function ReportCard({ slug, entry, attachments, files }: { slug: string; entry: FeedEntry; attachments: ReactNode; files: ReactNode }) {
  const m = entry.message;
  const project = useProject(slug);
  const waiting = project.data?.report?.id === m.id;
  const command = useCommand(slug);
  const ref = useRef<HTMLDivElement>(null);
  const sent = useRef(false);
  const { mutate } = command;
  useEffect(() => {
    const el = ref.current;
    if (!waiting || !el) return;
    let inView = false;
    const ack = () => {
      if (sent.current || !inView || document.visibilityState !== "visible" || !document.hasFocus()) return;
      sent.current = true;
      mutate({ name: "ack_report", body: { message: m.id } }, { onError: () => (sent.current = false) });
    };
    const io = new IntersectionObserver(
      ([e]) => {
        inView = e.isIntersecting;
        ack();
      },
      { threshold: 0.5 },
    );
    io.observe(el);
    window.addEventListener("focus", ack);
    document.addEventListener("visibilitychange", ack);
    return () => {
      io.disconnect();
      window.removeEventListener("focus", ack);
      document.removeEventListener("visibilitychange", ack);
    };
  }, [waiting, m.id, mutate]);

  return (
    <div ref={ref} className={`change-card report-card ${waiting ? "is-waiting" : ""}`}>
      <div className="row change-head">
        <span className="tag">REPORT</span>
        <span className="spacer" />
        <span className="change-status">{waiting ? "NEW" : "STOPPED"}</span>
      </div>
      <div className="change-question">Goal reached</div>
      <div className="report-text">{m.text}</div>
      {attachments}
      {files}
      {m.note && (
        <div className="report-why">
          <span className="report-why-head">why I stopped</span>
          {m.note}
        </div>
      )}
    </div>
  );
}
