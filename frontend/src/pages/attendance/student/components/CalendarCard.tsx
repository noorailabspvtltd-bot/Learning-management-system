import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import type { AttendanceCalendar, CalendarStatus } from "../types";

const weekdays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const monthName = new Intl.DateTimeFormat("en", { month: "long" });

export default function CalendarCard({
  calendar,
  onMonthChange,
}: {
  calendar: AttendanceCalendar;
  onMonthChange: (year: number, month: number) => void;
}) {
  const firstWeekday = new Date(calendar.year, calendar.month - 1, 1).getDay();
  const statusByDay = new Map(
    calendar.days.map((day) => [Number(day.date.slice(-2)), day.status]),
  );
  const monthLabel = monthName.format(new Date(calendar.year, calendar.month - 1, 1));
  const changeMonth = (delta: number) => {
    const next = new Date(calendar.year, calendar.month - 1 + delta, 1);
    onMonthChange(next.getFullYear(), next.getMonth() + 1);
  };

  const cellStatusClass: Record<CalendarStatus, string> = {
    present: "calendar-present",
    late: "calendar-late",
    absent: "calendar-absent",
    excused: "calendar-excused",
    no_class: "calendar-no-class",
    unmarked: "calendar-unmarked",
    scheduled: "calendar-scheduled",
  };

  return (
    <section className="panel calendar-panel" aria-labelledby="calendar-title">
      <h2 className="panel-title" id="calendar-title">
        <CalendarDays aria-hidden="true" />
        Attendance Calendar
      </h2>
      <div className="calendar-month">
        <button className="icon-button" aria-label="Previous month" onClick={() => changeMonth(-1)}>
          <ChevronLeft />
        </button>
        <strong>{monthLabel} {calendar.year}</strong>
        <button className="icon-button" aria-label="Next month" onClick={() => changeMonth(1)}>
          <ChevronRight />
        </button>
      </div>
      <div className="calendar-grid" role="grid" aria-label={`${monthLabel} ${calendar.year}`}>
        {weekdays.map((day) => <span className="weekday" key={day}>{day}</span>)}
        {Array.from({ length: firstWeekday }, (_, index) => (
          <span className="calendar-empty" aria-hidden="true" key={`empty-${index}`} />
        ))}
        {calendar.days.map(({ date, status }) => {
          const day = Number(date.slice(-2));
          const displayStatus = status ?? statusByDay.get(day) ?? "no_class";
          return (
            <span
              className={`calendar-date ${cellStatusClass[displayStatus]}`}
              key={date}
              aria-label={`${date}: ${displayStatus.replace("_", " ")}`}
              title={`${date}: ${displayStatus.replace("_", " ")}`}
            >
              {day}
            </span>
          );
        })}
      </div>
      <div className="calendar-legend" aria-label="Attendance status legend">
        <span><i className="legend-dot calendar-present" />Present</span>
        <span><i className="legend-dot calendar-late" />Late</span>
        <span><i className="legend-dot calendar-absent" />Absent</span>
        <span><i className="legend-dot calendar-excused" />Excused</span>
        <span><i className="legend-dot calendar-no-class" />No Class</span>
        <span><i className="legend-dot calendar-unmarked" />Unmarked</span>
        <span><i className="legend-dot calendar-scheduled" />Upcoming</span>
      </div>
    </section>
  );
}
