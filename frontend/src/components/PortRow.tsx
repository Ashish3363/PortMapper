import type { PortEntry } from "../types";

interface Props {
  entry: PortEntry;
  onStop: (entry: PortEntry) => void;
}

function uptime(started: string | null): string {
  if (!started) return "–";
  const minutes = Math.max(0, Math.floor((Date.now() - new Date(started).getTime()) / 60000));
  if (minutes < 60) return `${minutes}m`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
  return `${Math.floor(minutes / 1440)}d ${Math.floor((minutes % 1440) / 60)}h`;
}

function canOpen(entry: PortEntry): boolean {
  return entry.protocol === "tcp" && (entry.group === "projects" || entry.group === "docker");
}

export default function PortRow({ entry, onStop }: Props) {
  return (
    <tr>
      <td className="port">
        {entry.port}
        {entry.protocol === "udp" && <span className="protocol">UDP</span>}
      </td>
      <td title={entry.command ?? entry.folder ?? undefined}>
        {entry.role && <span className={`role ${entry.role}`}>{entry.role}</span>}
        <span className="name">{entry.name}</span>
        {entry.framework && <span className="framework">{entry.framework}</span>}
        {entry.folder && !entry.project && <div className="folder">{entry.folder}</div>}
      </td>
      <td className="col-small">{entry.pid ?? "–"}</td>
      <td className="col-small">{uptime(entry.started)}</td>
      <td className="actions">
        {canOpen(entry) && (
          <a
            className="button"
            href={`http://localhost:${entry.port}`}
            target="_blank"
            rel="noreferrer"
            aria-label={`Open port ${entry.port}`}
          >
            Open
          </a>
        )}
        {entry.can_stop ? (
          <button
            className="danger"
            aria-label={`Stop ${entry.name} on port ${entry.port}`}
            onClick={() => onStop(entry)}
          >
            Stop
          </button>
        ) : (
          <span className="protected" title="Part of the operating system, so it cannot be stopped here.">
            Protected
          </span>
        )}
      </td>
    </tr>
  );
}
