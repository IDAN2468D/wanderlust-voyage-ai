"use client";

import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";

interface MobileBottomSheetProps {
  open: boolean;
  onClose: () => void;
  title?: string;
  subtitle?: string;
  children: React.ReactNode;
  maxWidthClass?: string;
  className?: string;
}

export default function MobileBottomSheet({
  open,
  onClose,
  title,
  subtitle,
  children,
  maxWidthClass = "max-w-lg",
  className = "",
}: MobileBottomSheetProps) {
  const { dir, t } = useLocale();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!open) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [open, onClose]);

  if (!open || !mounted) return null;

  const hasHeader = Boolean(title || subtitle);

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-end md:items-center justify-center md:p-6"
      dir={dir}
      role="dialog"
      aria-modal="true"
      aria-label={title || t("חלון פעולות", "Action sheet")}
    >
      <div
        className="fixed inset-0 bg-ink/40 dark:bg-black/70 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      <div
        className={`relative z-10 w-full ${maxWidthClass} bg-surface text-ink border border-hairline shadow-[var(--shadow-float)] rounded-t-3xl md:rounded-3xl max-h-[85dvh] flex flex-col overflow-hidden pb-safe md:pb-0 ${className}`}
      >
        <div className="md:hidden flex justify-center pt-3 pb-1 shrink-0" aria-hidden="true">
          <span className="w-10 h-1.5 rounded-full bg-hairline-strong" />
        </div>

        {hasHeader ? (
          <div className="flex items-start justify-between gap-3 px-5 pt-3 pb-4 md:pt-5 border-b border-hairline shrink-0">
            <div className="min-w-0 text-start">
              {title && (
                <h2 className="text-lg font-serif font-bold text-ink leading-snug">
                  {title}
                </h2>
              )}
              {subtitle && (
                <p className="text-xs text-ink-muted mt-0.5 leading-relaxed">
                  {subtitle}
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label={t("סגור", "Close")}
              className="shrink-0 inline-flex items-center justify-center min-w-[44px] min-h-[44px] -me-2 -mt-1 rounded-full text-ink-muted hover:text-ink hover:bg-elevated transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={onClose}
            aria-label={t("סגור", "Close")}
            className="absolute top-3 end-3 z-20 inline-flex items-center justify-center min-w-[44px] min-h-[44px] rounded-full bg-elevated/90 text-ink-muted hover:text-ink transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        )}

        <div className="flex-1 overflow-y-auto overscroll-contain px-5 py-4">
          {children}
        </div>
      </div>
    </div>,
    document.body
  );
}
