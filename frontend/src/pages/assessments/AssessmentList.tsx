import { BarChart3, Clock3, FileQuestion, Users } from "lucide-react";
import Layout from "../../components/Layout";

const demoAssessments = [
  {
    title: "Python Fundamentals Quiz",
    course: "Python Fundamentals",
    batch: "Python Batch A",
    questions: 20,
    duration: 30,
    marks: 40,
    status: "Open",
    attempts: 18,
  },
  {
    title: "HTML & CSS Skills Check",
    course: "Web Development",
    batch: "Web Development Batch",
    questions: 25,
    duration: 45,
    marks: 50,
    status: "Upcoming",
    attempts: 0,
  },
  {
    title: "Python Functions Assessment",
    course: "Python Fundamentals",
    batch: "Python Batch B",
    questions: 15,
    duration: 25,
    marks: 30,
    status: "Completed",
    attempts: 14,
  },
];

const statusStyles: Record<string, string> = {
  Open: "bg-[#dcf8e8] text-[#16834b]",
  Upcoming: "bg-[#edf1ff] text-[#4e56bd]",
  Completed: "bg-[#f1f0f5] text-[#777184]",
};

export default function AssessmentList() {
  return (
    <Layout>
      <div className="mb-7">
        <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
          Assessments
        </h1>
        <p className="mt-1 text-sm text-[#6c6680]">
          Review assessment schedules and sample learner participation.
        </p>
        <p className="mt-3 inline-flex rounded-full bg-[#edf1ff] px-3 py-1 text-xs font-semibold text-[#4e56bd]">
          Presentation demo data
        </p>
      </div>

      <div className="grid gap-4">
        {demoAssessments.map((assessment) => (
          <article
            key={assessment.title}
            className="rounded-2xl bg-white p-5 shadow-[0_2px_9px_rgba(65,47,105,0.07)] sm:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-[#5a42e8]">
                  {assessment.course}
                </p>
                <h2 className="mt-1 text-lg font-bold text-[#211e31]">
                  {assessment.title}
                </h2>
                <p className="mt-1 text-sm text-[#6c6680]">{assessment.batch}</p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyles[assessment.status]}`}
              >
                {assessment.status}
              </span>
            </div>
            <div className="mt-5 flex flex-wrap gap-x-6 gap-y-3 border-t border-[#f0edf5] pt-4 text-sm text-[#625d72]">
              <span className="inline-flex items-center gap-2">
                <FileQuestion aria-hidden="true" size={16} />
                {assessment.questions} questions
              </span>
              <span className="inline-flex items-center gap-2">
                <Clock3 aria-hidden="true" size={16} />
                {assessment.duration} minutes
              </span>
              <span className="inline-flex items-center gap-2">
                <BarChart3 aria-hidden="true" size={16} />
                {assessment.marks} marks
              </span>
              <span className="inline-flex items-center gap-2">
                <Users aria-hidden="true" size={16} />
                {assessment.attempts} attempts
              </span>
            </div>
          </article>
        ))}
      </div>
    </Layout>
  );
}
