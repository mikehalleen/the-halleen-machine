import { useSyncExternalStore } from "react";

/**
 * A note on its way to the agent, per project: from the composer or a card's reply. The panel's
 * activity row reads it to say so at once ("sending note…", then "note sent · waiting for the
 * agent"), until the agent shows it has moved since. `at` is the browser's clock at the send.
 */
export interface HandedNote {
  phase: "sending" | "sent";
  at: number;
}

const notes = new Map<string, HandedNote>();
const listeners = new Set<() => void>();

function set(slug: string, note: HandedNote | null) {
  if (note) notes.set(slug, note);
  else notes.delete(slug);
  for (const l of listeners) l();
}

export function noteSending(slug: string) {
  set(slug, { phase: "sending", at: Date.now() });
}

/** Landed (the row waits for the agent) or refused (the row goes back to its own word). */
export function noteSent(slug: string, ok: boolean) {
  const was = notes.get(slug);
  set(slug, ok ? { phase: "sent", at: was?.at ?? Date.now() } : null);
}

export function clearHandedNote(slug: string) {
  if (notes.has(slug)) set(slug, null);
}

export function useHandedNote(slug: string | undefined): HandedNote | null {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => (slug ? (notes.get(slug) ?? null) : null),
  );
}
