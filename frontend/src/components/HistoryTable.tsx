import { useState } from "react";
import { removeStopped, startStopped } from "../api/ports";
import type { StoppedEntry } from "../types";

interface Props {
  entries: StoppedEntry[];
  onDone: (message: string) => void;
}

function stoppedAt(date: string): string {
  return new Date(date).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export default function HistoryTable({ entries, onDone }: Props) {
  const [starting, setStarting] = useState<string[]>([]);

  async function handleStart(entry: StoppedEntry) {
    setStarting((ids) => [...ids, entry.id]);
    try {
      onDone((await startStopped(entry.id)).message);
    } catch (error) {
      onDone((error as Error).message);
    } finally {
      setStarting((ids) => ids.filter((id) => id !== entry.id));
    }
  }

  async function handleRemove(entry: StoppedEntry) {
    try {
      await removeStopped(entry.id);
      onDone("");
    } catch (error) {
      onDone((error as Error).message);
    }
  }

  return (
    <section>
      <h2>
        Recently stopped <span className="count">{entries.length}</span>
      </h2>
      <table>
        <thead>
          <tr>
            <th className="col-port">Port</th>
            <th>Was used by</th>
            <th className="col-stopped">Stopped</th>
            <th className="col-history-actions"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const busy = starting.includes(entry.id);
            return (
              <tr key={entry.id}>
                <td className="port stopped">
                  {entry.port}
                  {entry.protocol === "udp" && <span className="protocol">UDP</span>}
                </td>
                <td>
                  <span className="name">{entry.name}</span>
                  {entry.framework && <span className="framework">{entry.framework}</span>}
                  {entry.folder && <div className="folder">{entry.folder}</div>}
                </td>
                <td className="col-stopped">{stoppedAt(entry.stopped_at)}</td>
                <td className="actions">
                  {entry.can_start ? (
                    <button
                      className="start"
                      disabled={busy}
                      aria-label={`Start ${entry.name} on port ${entry.port}`}
                      onClick={() => handleStart(entry)}
                    >
                      {busy ? "Starting…" : "Start"}
                    </button>
                  ) : (
                    <span className="protected" title="PortMapper could not tell how this was started.">
                      {entry.group === "apps" ? "Open the app" : "Start manually"}
                    </span>
                  )}
                  <button
                    disabled={busy}
                    aria-label={`Remove ${entry.name} on port ${entry.port} from history`}
                    onClick={() => handleRemove(entry)}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
