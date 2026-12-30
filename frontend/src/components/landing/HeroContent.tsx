import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, PlayCircle, X } from "lucide-react";

const HeroContent = () => {
  const [isVideoOpen, setIsVideoOpen] = useState(false);

  const handleHowItWorks = () => {
    document.getElementById("how-it-works")?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  };

  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setIsVideoOpen(false);
      }
    };

    window.addEventListener("keydown", handleEscape);

    return () => {
      window.removeEventListener("keydown", handleEscape);
    };
  }, []);

  return (
    <>
      <div className="relative z-10 mx-auto flex max-w-4xl flex-col items-center px-6 pt-40 text-center">
        <motion.div
          initial={{ opacity: 0, y: 25 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
        >
          <h1 className="text-5xl font-extrabold leading-tight text-white md:text-7xl">
            Trust the
            <span className="block bg-gradient-to-r from-blue-400 to-cyan-300 bg-clip-text text-transparent">
              Evidence.
            </span>
            <span className="block">Not the Claims.</span>
          </h1>

          <p className="mx-auto mt-8 max-w-2xl text-lg leading-8 text-gray-400">
            PersonaDNA verifies professional identity using real evidence from
            GitHub, LinkedIn, projects, certificates, and resumes to build a
            trusted Digital DNA profile.
          </p>

          <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
            <button
              onClick={handleHowItWorks}
              className="flex items-center gap-2 rounded-xl bg-blue-600 px-8 py-4 font-semibold text-white transition hover:bg-blue-500"
            >
              See How It Works
              <ArrowRight size={18} />
            </button>

            <button
              onClick={() => setIsVideoOpen(true)}
              className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-8 py-4 font-semibold text-gray-200 backdrop-blur-md transition hover:bg-white/10"
            >
              <PlayCircle size={20} />
              Watch Demo
            </button>
          </div>
        </motion.div>
      </div>

      {/* Demo Video Modal */}
      <AnimatePresence>
        {isVideoOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setIsVideoOpen(false)}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-black/90 px-4 backdrop-blur-md"
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              transition={{ duration: 0.25 }}
              onClick={(event) => event.stopPropagation()}
              className="relative w-full max-w-5xl overflow-hidden rounded-2xl border border-white/10 bg-[#101114] shadow-2xl"
            >
              <button
                onClick={() => setIsVideoOpen(false)}
                aria-label="Close demo video"
                className="absolute right-3 top-3 z-10 rounded-full bg-black/70 p-2 text-white transition hover:bg-blue-600"
              >
                <X size={22} />
              </button>

              <video
                className="aspect-video w-full bg-black"
                src="/demo-video.mp4"
                controls
                autoPlay
                playsInline
              >
                Your browser does not support video playback.
              </video>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};

export default HeroContent;