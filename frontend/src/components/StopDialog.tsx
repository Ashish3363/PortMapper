import { useEffect, useRef, useState } from "react";
import { stopPort } from "../api/ports";
import type { PortEntry, StopResult } from "../types";

// The dashboard always runs on the same computer as the ports it shows.
const onWindows = navigator.userAgent.includes("Windows");

interface Props {
  entry: PortEntry;
  onClose: () => void;
  onStopped: (message: string) => void;
}

// The server this page was loaded from: the Vite dev server, or the backend itself.
function servesThisPage(entry: PortEntry): boolean {
  return entry.protocol === "tcp" && entry.port === Number(window.location.port);
}

function describeEffect(entry: PortEntry): string {
  if (entry.is_backend || servesThisPage(entry)) {
    return "This is PortMapper itself. This page will stop working until you start it again.";
  }
  if (entry.container_id) {
    return "This stops the whole container, including any other ports it uses.";
  }
  if (entry.group === "apps") {
    return `${entry.name} is an app. It may close, lose unsaved work or open the port again.`;
  }
  return `This stops the process${onWindows ? " immediately" : ""} and frees the port. Unsaved work in it may be lost.`;
}

export default function StopDialog({ entry, onClose, onStopped }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const stopButton = useRef<HTMLButtonElement>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<StopResult | null>(null);

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
    stopButton.current?.focus(); // so Enter confirms
  }, []);

  async function handleStop(force: boolean) {
    setBusy(true);
    try {
      const response = await stopPort(entry, force);
      if (response.stopped) onStopped(response.message);
      else setResult(response);
    } catch (error) {
      if (servesThisPage(entry) && error instanceof TypeError) {
        // The connection dropped because the server that carried the request has stopped.
        onStopped("PortMapper's web server has stopped. Start it again to use this page.");
        return;
      }
      setResult({ stopped: false, message: (error as Error).message, can_force: false });
    } finally {
      setBusy(false);
    }
  }

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="stop-title">
      <h2 id="stop-title">Stop {entry.name} on port {entry.port}?</h2>
      <p aria-live="polite">
        {result ? result.message : describeEffect(entry)}
      </p>
      <div className="actions">
        <button onClick={onClose} disabled={busy}>{result ? "Close" : "Cancel"}</button>
        {(!result || result.can_force) && (
          <button ref={stopButton} className="danger solid" disabled={busy} onClick={() => handleStop(result !== null)}>
            {busy ? "Stopping…" : result ? "Force stop" : "Stop"}
          </button>
        )}
      </div>
    </dialog>
  );
}
