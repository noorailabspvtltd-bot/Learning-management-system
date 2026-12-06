import { ArrowRight, CheckCircle2, Clock3, History, XCircle } from "lucide-react";
import type { AttendanceRecord, AttendanceStatus } from "../types";
import StatusBadge from "./StatusBadge";

const icons: Record<AttendanceStatus, typeof CheckCircle2> = {
  present: CheckCircle2,
  late: Clock3,
  absent: XCircle,
};

function formatTime(value: string) {
  return new Intl.DateTimeFormat("en", { hour: "numeric", minute: "2-digit" })
    .format(new Date(`2000-01-01T${value}`));
}

export default function RecentSessions({
  sessions,
  onViewAll,
}: {
  sessions: AttendanceRecord[];
  onViewAll: () => void;
}) {
  return (
    <section className="panel recent-panel" aria-labelledby="recent-title">
      <div className="recent-heading">
        <h2 className="panel-title" id="recent-title"><History aria-hidden="true" />Recent Sessions</h2>
        <button className="text-button" onClick={onViewAll}>View All <ArrowRight size={16} /></button>
      </div>
      {sessions.length === 0 ? (
        <p className="empty-copy">No attendance activity yet.</p>
      ) : (
        <ul className="recent-list">
          {sessions.map((session) => {
            const Icon = icons[session.status];
            return (
              <li className="recent-item" key={session.id}>
                <span className={`recent-icon status-${session.status}`}><Icon aria-hidden="true" /></span>
                <div className="recent-details">
                  <strong>{session.session_name}</strong>
                  <span>{session.course_name} · {new Date(`${session.date}T00:00:00`).toLocaleDateString("en", {
                    weekday: "short", day: "numeric", month: "short", year: "numeric",
                  })} · {formatTime(session.starts_at)} – {formatTime(session.ends_at)}</span>
                </div>
                <StatusBadge status={session.status} />
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
