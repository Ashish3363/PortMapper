import type { PortEntry } from "../types";
import PortRow from "./PortRow";

interface Props {
  title: string;
  folder?: string;
  entries: PortEntry[];
  onStop: (entry: PortEntry) => void;
}

export default function PortTable({ title, folder, entries, onStop }: Props) {
  return (
    <section className={folder ? "project" : undefined}>
      <h2>
        {title} <span className="count">{entries.length}</span>
      </h2>
      {folder && <div className="folder">{folder}</div>}
      <table>
        <thead>
          <tr>
            <th className="col-port">Port</th>
            <th>Used by</th>
            <th className="col-small">PID</th>
            <th className="col-small">Running</th>
            <th className="col-actions"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <PortRow
              key={`${entry.protocol}-${entry.port}-${entry.pid ?? entry.container_id}`}
              entry={entry}
              onStop={onStop}
            />
          ))}
        </tbody>
      </table>
    </section>
  );
}
