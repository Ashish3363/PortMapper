import { GROUPS, type Group } from "../types";

export interface FilterValues {
  search: string;
  group: Group | "all";
  protocol: "all" | "tcp" | "udp";
}

interface Props {
  value: FilterValues;
  onChange: (value: FilterValues) => void;
}

export default function Filters({ value, onChange }: Props) {
  return (
    <div className="filters">
      <input
        type="search"
        aria-label="Search ports"
        placeholder="Search port, project or app"
        value={value.search}
        onChange={(event) => onChange({ ...value, search: event.target.value })}
      />
      <select
        aria-label="Group"
        value={value.group}
        onChange={(event) => onChange({ ...value, group: event.target.value as FilterValues["group"] })}
      >
        <option value="all">All groups</option>
        {GROUPS.map(({ id, label }) => (
          <option key={id} value={id}>{label}</option>
        ))}
      </select>
      <select
        aria-label="Protocol"
        value={value.protocol}
        onChange={(event) =>
          onChange({ ...value, protocol: event.target.value as FilterValues["protocol"] })
        }
      >
        <option value="all">TCP and UDP</option>
        <option value="tcp">TCP only</option>
        <option value="udp">UDP only</option>
      </select>
    </div>
  );
}
