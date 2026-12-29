import { AnimatePresence, motion } from "framer-motion";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import type { ToastItem } from "../../types/api";

interface ToastContainerProps {
  toasts: ToastItem[];
  onDismiss: (id: string) => void;
}

export function ToastContainer({ toasts, onDismiss }: ToastContainerProps) {
  return (
    <div
      aria-live="polite"
      aria-label="Notifications"
      style={{
        position: "fixed",
        right: 20,
        bottom: 20,
        zIndex: 60,
        display: "flex",
        flexDirection: "column",
        gap: 10,
        maxWidth: 380,
        width: "calc(100vw - 40px)",
        pointerEvents: "none"
      }}
    >
      <AnimatePresence>
        {toasts.map((toast) => {
          const badgeClass =
            toast.type === "success"
              ? "badge-ok"
              : toast.type === "error"
                ? "badge-err"
                : "badge-info";
          const barColor =
            toast.type === "success"
              ? "var(--ok-text)"
              : toast.type === "error"
                ? "var(--err-text)"
                : "var(--accent-cyan)";
          const Icon =
            toast.type === "success"
              ? CheckCircle2
              : toast.type === "error"
                ? AlertCircle
                : Info;

          return (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, y: 18, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 12, scale: 0.96 }}
              transition={{ duration: 0.2 }}
              role="status"
              className="glass-card"
              style={{
                padding: "12px 14px 14px",
                display: "flex",
                alignItems: "flex-start",
                gap: 10,
                position: "relative",
                overflow: "hidden",
                pointerEvents: "auto"
              }}
            >
              <span className={`badge ${badgeClass}`} style={{ padding: 5 }}>
                <Icon size={15} aria-hidden="true" />
              </span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontWeight: 600, fontSize: 13.5 }}>{toast.title}</div>
                {toast.message ? (
                  <div
                    style={{
                      fontSize: 12.5,
                      color: "var(--text-muted)",
                      marginTop: 2,
                      wordBreak: "break-word"
                    }}
                  >
                    {toast.message}
                  </div>
                ) : null}
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-icon"
                aria-label={`Dismiss ${toast.title}`}
                onClick={() => onDismiss(toast.id)}
                style={{ padding: 4 }}
              >
                <X size={14} aria-hidden="true" />
              </button>
              <motion.span
                aria-hidden="true"
                initial={{ scaleX: 1 }}
                animate={{ scaleX: 0 }}
                transition={{ duration: 4, ease: "linear" }}
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  bottom: 0,
                  height: 2.5,
                  transformOrigin: "left",
                  background: barColor,
                  opacity: 0.75
                }}
              />
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}
