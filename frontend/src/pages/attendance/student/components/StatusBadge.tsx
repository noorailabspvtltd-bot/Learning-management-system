import { CheckCircle2, CircleHelp, Clock3, XCircle } from "lucide-react";
import type { AttendanceStatus } from "../types";

const config = {
  present: { label: "Present", Icon: CheckCircle2, className: "status-present" },
  late: { label: "Late", Icon: Clock3, className: "status-late" },
  absent: { label: "Absent", Icon: XCircle, className: "status-absent" },
  excused: { label: "Excused", Icon: CircleHelp, className: "status-excused" },
} satisfies Record<AttendanceStatus, {
  label: string;
  Icon: typeof CheckCircle2;
  className: string;
}>;

export default function StatusBadge({ status }: { status: AttendanceStatus }) {
  const { label, Icon, className } = config[status];
  return (
    <span className={`status-badge ${className}`}>
      <Icon aria-hidden="true" size={15} />
      {label}
    </span>
  );
}
