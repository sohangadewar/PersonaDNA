
import { useState } from "react";

import Features from "./components/landing/Features";
import Technology from "./components/landing/Technology";
import Roadmap from "./components/landing/Roadmap";
import Navbar from "./components/landing/Navbar";
import Hero from "./components/landing/Hero";
import Problem from "./components/landing/Problem";
import HowItWorks from "./components/landing/HowItWorks";

import UploadSection from "./components/upload/UploadSection";
import ProcessingScreen from "./components/dashboard/ProcessingScreen";
import Dashboard from "./components/dashboard/Dashboard";
import OwnershipAssessment from "./components/ownership/OwnershipAssessment";

import type { CandidateReport } from "./types/report";

function App() {
  const [screen, setScreen] = useState<
    "landing" | "processing" | "dashboard" | "ownership"
  >("landing");

  const [report, setReport] =
    useState<CandidateReport | null>(null);

  if (screen === "processing") {
    return (
      <ProcessingScreen
        onComplete={() => {
          setScreen("dashboard");
        }}
      />
    );
  }

  if (screen === "dashboard" && report) {
    return <Dashboard report={report} />;
  }

  if (screen === "ownership") {
    return (
      <div className="min-h-screen bg-[#09090B]">
        <button
          onClick={() => setScreen("landing")}
          className="fixed left-6 top-6 z-50 rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-2 text-sm text-white transition hover:bg-zinc-800"
        >
          ← Back to Home
        </button>

        <OwnershipAssessment />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#09090B]">
      <Navbar />

      <Hero />

      <Problem />

      <Features />

      <HowItWorks />

      <Technology />

      <Roadmap />

      <div id="generate-dna" className="scroll-mt-24">
        <UploadSection
          onGenerate={(data: CandidateReport) => {
            console.log("========== APP REPORT DEBUG ==========");
            console.log("Full report:", data);
            console.log("verified_claims:", data.verified_claims);
            console.log("claim_stats:", data.claim_stats);
            console.log("supported:", data.claim_stats?.supported);
            console.log("======================================");

            setReport(data);
            setScreen("processing");
          }}
        />
      </div>

      <section className="border-t border-zinc-800 px-6 py-20 text-center">
        <div className="mx-auto max-w-3xl">
          <h2 className="mb-4 text-3xl font-bold text-white">
            Verify Your Project Ownership
          </h2>

          <p className="mb-8 text-zinc-400">
            Go beyond profile verification. Demonstrate your
            technical understanding through AI-generated,
            project-specific questions.
          </p>

          <button
            onClick={() => setScreen("ownership")}
            className="rounded-lg bg-blue-600 px-8 py-3 font-semibold text-white transition hover:bg-blue-500"
          >
            Start Ownership Assessment
          </button>
        </div>
      </section>
    </div>
  );
}

export default App;
