
type AttendanceStudent = {
  id: number;
  name: string;
  classes: number;
  present: number;
};

const students: AttendanceStudent[] = [
  { id: 1, name: "Aditi K", classes: 10, present: 10 },
  { id: 2, name: "Rahul S", classes: 10, present: 9 },
  { id: 3, name: "Sneha M", classes: 10, present: 9 },
  { id: 4, name: "Karthik P", classes: 10, present: 8 },
];

export default function AttendanceTable() {
  return (
    <div className="overflow-x-auto rounded-2xl bg-[#f1edfb] p-3">
      <table className="w-full min-w-[700px] border-separate border-spacing-y-2 text-left">
        <thead className="text-sm font-semibold text-[#51496b]">
          <tr>
            <th className="rounded-l-xl bg-[#e9e3f8] px-4 py-4">#</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Student Name</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Classes</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Present</th>
            <th className="rounded-r-xl bg-[#e9e3f8] px-4 py-4">
              Attendance
            </th>
          </tr>
        </thead>

        <tbody>
          {students.map((student) => {
            const percentage = Math.round(
              (student.present / student.classes) * 100
            );

            return (
              <tr
                key={student.id}
                className="bg-white text-sm text-[#4c485e] shadow-sm"
              >
                <td className="rounded-l-xl px-4 py-4">{student.id}</td>

                <td className="px-4 py-4 font-semibold text-[#211e31]">
                  {student.name}
                </td>

                <td className="px-4 py-4">{student.classes}</td>

                <td className="px-4 py-4">{student.present}</td>

                <td className="rounded-r-xl px-4 py-4">
                  <div className="flex items-center gap-3">
                    <div className="h-2.5 w-32 rounded-full bg-[#e9e3f8]">
                      <div
                        className="h-2.5 rounded-full bg-purple-600"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>

                    <span className="font-semibold text-[#211e31]">
                      {percentage}%
                    </span>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}


