
import { useState } from "react";
import { api } from "../../services/api";

interface OwnershipQuestion {
  id: number;
  question: string;
  category?: string;
}

interface OwnershipSummary {
  ownership_score: number;
  understanding_level: string;
  summary: string;
  total_questions: number;
  category_scores: Record<
    string,
    {
      weight: number;
      score: number;
      questions_evaluated: number;
    }
  >;
}

interface OwnershipAssessmentProps {
  onComplete?: (result: unknown) => void;
}

export default function OwnershipAssessment({
  onComplete,
}: OwnershipAssessmentProps) {
  const [githubUrl, setGithubUrl] = useState("");
  const [candidateName, setCandidateName] = useState("");
  const [projectZip, setProjectZip] = useState<File | null>(null);

  const [sessionId, setSessionId] = useState("");
  const [question, setQuestion] = useState<OwnershipQuestion | null>(null);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [totalQuestions, setTotalQuestions] = useState(5);

  const [answer, setAnswer] = useState("");
  const [audio, setAudio] = useState<File | null>(null);

  const [summary, setSummary] = useState<OwnershipSummary | null>(null);
  const [fullReport, setFullReport] = useState<unknown>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const startAssessment = async () => {
    setError("");

    if (!githubUrl.trim() && !projectZip) {
      setError("Enter a GitHub repository URL or upload a ZIP file.");
      return;
    }

    if (githubUrl.trim() && projectZip) {
      setError("Provide either a GitHub URL or a ZIP file, not both.");
      return;
    }

    try {
      setLoading(true);

      const formData = new FormData();
      formData.append("github_url", githubUrl.trim());
      formData.append("candidate_name", candidateName);

      if (projectZip) {
        formData.append("project_zip", projectZip);
      }

      const response = await api.post("/ownership/start", formData);

      const newSessionId = response.data.session_id;

      setSessionId(newSessionId);
      setTotalQuestions(response.data.total_questions);
      setQuestionIndex(0);

      await loadQuestion(newSessionId, 0);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to start the ownership assessment."
      );
    } finally {
      setLoading(false);
    }
  };

  const loadQuestion = async (id: string, index: number) => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get(
        `/ownership/${id}/question`,
        {
          params: { question_index: index },
        }
      );

      setQuestion(response.data.question);
      setQuestionIndex(index);
      setAnswer("");
      setAudio(null);
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Unable to load the question."
      );
    } finally {
      setLoading(false);
    }
  };

  const submitAnswer = async () => {
    if (!answer.trim() && !audio) {
      setError("Please enter an answer or upload an audio recording.");
      return;
    }

    if (!question) return;

    try {
      setLoading(true);
      setError("");

      const formData = new FormData();
      formData.append("question_id", String(question.id));
      formData.append("answer", answer);

      if (audio) {
        formData.append("audio", audio);
      }

      const response = await api.post(
        `/ownership/${sessionId}/answer`,
        formData
      );

      if (response.data.remaining_questions > 0) {
        await loadQuestion(sessionId, questionIndex + 1);
      } else {
        await evaluateAssessment();
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Unable to submit your answer."
      );
    } finally {
      setLoading(false);
    }
  };

  const evaluateAssessment = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.post(
        `/ownership/${sessionId}/evaluate`
      );

      setSummary(response.data.ownership_summary);

      const reportResponse = await api.get(
        `/ownership/${sessionId}/result`
      );

      setFullReport(reportResponse.data.ownership_report);

      onComplete?.(reportResponse.data.ownership_report);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to evaluate the ownership assessment."
      );
    } finally {
      setLoading(false);
    }
  };

  if (summary) {
    return (
      <section className="min-h-screen bg-[#09090B] px-6 py-16 text-white">
        <div className="mx-auto max-w-3xl">
          <h1 className="mb-3 text-3xl font-bold">
            Ownership Assessment Results
          </h1>

          <p className="mb-8 text-zinc-400">
            Your project understanding assessment is complete.
          </p>

          <div className="rounded-2xl border border-zinc-800 bg-zinc-900 p-8">
            <p className="text-sm text-zinc-400">
              Ownership Score
            </p>

            <p className="my-3 text-6xl font-bold text-white">
              {summary.ownership_score}
              <span className="text-2xl text-zinc-500">/100</span>
            </p>

            <h2 className="mb-2 text-xl font-semibold">
              {summary.understanding_level}
            </h2>

            <p className="text-zinc-400">{summary.summary}</p>
          </div>

          <h2 className="mb-4 mt-8 text-xl font-semibold">
            Category Scores
          </h2>

          <div className="space-y-4">
            {Object.entries(summary.category_scores || {}).map(
              ([category, data]) => (
                <div
                  key={category}
                  className="rounded-xl border border-zinc-800 bg-zinc-900 p-4"
                >
                  <div className="mb-2 flex justify-between">
                    <span className="capitalize">{category}</span>
                    <span>{data.score}/100</span>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-blue-500"
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, data.score)
                        )}%`,
                      }}
                    />
                  </div>
                  
                </div>
              )
            )}
          </div>

          {fullReport !== null && (
            <details className="mt-8 rounded-xl border border-zinc-800 p-4">
              <summary className="cursor-pointer">
                View complete ownership report
              </summary>
              <pre className="mt-4 overflow-auto whitespace-pre-wrap text-xs text-zinc-400">
                {JSON.stringify(fullReport, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </section>
    );
  }

  return (
    <section className="min-h-screen bg-[#09090B] px-6 py-16 text-white">
      <div className="mx-auto max-w-3xl">
        <h1 className="mb-3 text-3xl font-bold">
          Project Ownership Verification
        </h1>

        <p className="mb-8 text-zinc-400">
          Demonstrate your technical understanding of the project
          through five project-specific questions.
        </p>

        {!sessionId ? (
          <div className="space-y-5 rounded-2xl border border-zinc-800 bg-zinc-900 p-6">
            <div>
              <label className="mb-2 block text-sm text-zinc-300">
                Candidate Name
              </label>
              <input
                value={candidateName}
                onChange={(e) => setCandidateName(e.target.value)}
                placeholder="Enter your name"
                className="w-full rounded-lg border border-zinc-700 bg-zinc-950 p-3 outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm text-zinc-300">
                GitHub Repository URL
              </label>
              <input
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/username/repository"
                className="w-full rounded-lg border border-zinc-700 bg-zinc-950 p-3 outline-none focus:border-blue-500"
              />
            </div>

            <div className="text-center text-sm text-zinc-500">
              OR
            </div>

            <div>
              <label className="mb-2 block text-sm text-zinc-300">
                Upload Project ZIP (Maximum 25 MB)
              </label>
              <input
                type="file"
                accept=".zip"
                onChange={(e) =>
                  setProjectZip(e.target.files?.[0] || null)
                }
                className="w-full text-sm text-zinc-400"
              />
            </div>

            <button
              onClick={startAssessment}
              disabled={loading}
              className="w-full rounded-lg bg-blue-600 px-5 py-3 font-semibold hover:bg-blue-500 disabled:opacity-50"
            >
              {loading ? "Analyzing Project..." : "Start Assessment"}
            </button>
          </div>
        ) : (
          <div className="rounded-2xl border border-zinc-800 bg-zinc-900 p-6">
            <div className="mb-6 flex justify-between text-sm text-zinc-400">
              <span>
                Question {questionIndex + 1} of {totalQuestions}
              </span>
              <span>
                {Math.round(
                  ((questionIndex + 1) / totalQuestions) * 100
                )}
                %
              </span>
            </div>

            <div className="mb-6 h-2 overflow-hidden rounded-full bg-zinc-800">
              <div
                className="h-full rounded-full bg-blue-500"
                style={{
                  width: `${
                    ((questionIndex + 1) / totalQuestions) * 100
                  }%`,
                }}
              />
            </div>

            {question && (
              <>
                {question.category && (
                  <p className="mb-3 text-sm capitalize text-blue-400">
                    {question.category}
                  </p>
                )}

                <h2 className="mb-8 text-xl font-semibold leading-relaxed">
                  {question.question ||
                    "Please review the question details below."}
                </h2>

                <textarea
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder="Explain your answer clearly..."
                  rows={7}
                  className="w-full resize-y rounded-xl border border-zinc-700 bg-zinc-950 p-4 text-white outline-none focus:border-blue-500"
                />

                <div className="my-5">
                  <label className="mb-2 block text-sm text-zinc-400">
                    Or upload a voice recording
                  </label>

                  <input
                    type="file"
                    accept="audio/*"
                    onChange={(e) =>
                      setAudio(e.target.files?.[0] || null)
                    }
                    className="text-sm text-zinc-400"
                  />

                  {audio && (
                    <p className="mt-2 text-sm text-blue-400">
                      Selected: {audio.name}
                    </p>
                  )}
                </div>

                <button
                  onClick={submitAnswer}
                  disabled={loading}
                  className="w-full rounded-lg bg-blue-600 px-5 py-3 font-semibold hover:bg-blue-500 disabled:opacity-50"
                >
                  {loading
                    ? "Processing..."
                    : questionIndex + 1 === totalQuestions
                    ? "Submit & Evaluate"
                    : "Submit Answer"}
                </button>
              </>
            )}
          </div>
        )}

        {error && (
          <div className="mt-5 rounded-lg border border-red-900 bg-red-950/40 p-4 text-sm text-red-300">
            {error}
          </div>
        )}
      </div>
    </section>
  );
}
