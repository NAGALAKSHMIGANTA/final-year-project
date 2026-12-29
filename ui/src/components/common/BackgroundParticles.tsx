import { memo } from "react";
import { motion } from "framer-motion";

const PARTICLES = [
  { id: 1, left: "7%", top: "16%", size: 6, delay: 0, dur: 11 },
  { id: 2, left: "22%", top: "74%", size: 5, delay: 1.5, dur: 14 },
  { id: 3, left: "46%", top: "20%", size: 7, delay: 0.8, dur: 12 },
  { id: 4, left: "68%", top: "66%", size: 6, delay: 2.2, dur: 15 },
  { id: 5, left: "84%", top: "19%", size: 8, delay: 1.1, dur: 13 },
  { id: 6, left: "92%", top: "78%", size: 5, delay: 2.7, dur: 10 },
  { id: 7, left: "36%", top: "86%", size: 4, delay: 0.4, dur: 16 },
  { id: 8, left: "59%", top: "12%", size: 5, delay: 1.9, dur: 12 }
];

export const BackgroundParticles = memo(function BackgroundParticles() {
  return (
    <div className="particles-layer" aria-hidden="true">
      <div
        className="ambient-orb"
        style={{
          width: 460,
          height: 460,
          left: "-130px",
          top: "-110px",
          background: "radial-gradient(circle, rgba(56,189,248,0.42), transparent 70%)"
        }}
      />
      <div
        className="ambient-orb"
        style={{
          width: 500,
          height: 500,
          right: "-150px",
          bottom: "-130px",
          background: "radial-gradient(circle, rgba(99,102,241,0.38), transparent 70%)"
        }}
      />
      <div
        className="ambient-orb"
        style={{
          width: 340,
          height: 340,
          left: "45%",
          top: "38%",
          opacity: 0.14,
          background: "radial-gradient(circle, rgba(167,139,250,0.38), transparent 70%)"
        }}
      />
      {PARTICLES.map((p) => (
        <motion.span
          key={p.id}
          initial={{ y: 0, opacity: 0.18 }}
          animate={{ y: [-14, 14, -14], opacity: [0.16, 0.52, 0.16] }}
          transition={{
            duration: p.dur,
            repeat: Infinity,
            delay: p.delay,
            ease: "easeInOut"
          }}
          style={{
            position: "absolute",
            left: p.left,
            top: p.top,
            width: p.size,
            height: p.size,
            borderRadius: "50%",
            background: "rgba(56, 189, 248, 0.55)",
            boxShadow: "0 0 14px rgba(56, 189, 248, 0.5)"
          }}
        />
      ))}
    </div>
  );
});
