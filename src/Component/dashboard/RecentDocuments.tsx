
import {
  FileText,
  File,
  FileType,
  ArrowRight,
  Clock,
  MoreVertical,
} from "lucide-react";

const documents = [
  {
    name: "Artificial Intelligence.pdf",
    subject: "Artificial Intelligence",
    date: "Today",
    type: "PDF",
    size: "2.4 MB",
    icon: FileText,
  },
  {
    name: "Software Architecture.pptx",
    subject: "Software Engineering",
    date: "Yesterday",
    type: "PPT",
    size: "4.1 MB",
    icon: FileType,
  },
  {
    name: "Database Notes.docx",
    subject: "Database Systems",
    date: "2 days ago",
    type: "DOC",
    size: "1.8 MB",
    icon: File,
  },
];

export default function RecentDocuments() {
  return (
    <section className="bg-white border border-gray-200 rounded-2xl p-5">
      <div className="flex items-center justify-between mb-5">
        <div>
          <h2 className="text-lg font-bold text-gray-900">
            Recent Documents
          </h2>
          <p className="text-sm text-gray-600 mt-1">
            Your recently uploaded study materials.
          </p>
        </div>

        <button className="text-[#001969] text-sm font-semibold flex items-center gap-1 hover:gap-2 transition-all">
          View all <ArrowRight size={16} />
        </button>
      </div>

      <div className="space-y-3">
        {documents.map((doc) => {
          const Icon = doc.icon;

          return (
            <div
              key={doc.name}
              className="flex items-center gap-3 p-3 rounded-xl border border-gray-100 hover:border-blue-200 hover:bg-blue-50/40 transition"
            >
              <div className="w-11 h-11 rounded-xl bg-blue-50 flex items-center justify-center shrink-0">
                <Icon size={22} className="text-[#001969]" />
              </div>

              <div className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-gray-900 truncate">
                  {doc.name}
                </h3>

                <p className="text-xs text-gray-600 mt-1">
                  {doc.subject}
                </p>

                <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                  <span>{doc.type}</span>
                  <span>{doc.size}</span>
                  <span className="flex items-center gap-1">
                    <Clock size={12} />
                    {doc.date}
                  </span>
                </div>
              </div>

              <button
                aria-label={`More options for ${doc.name}`}
                className="p-2 text-gray-500 hover:text-[#001969]"
              >
                <MoreVertical size={19} />
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
