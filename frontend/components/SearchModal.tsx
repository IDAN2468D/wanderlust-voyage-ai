"use client";

import React, { useState } from "react";
import { Search, X, MapPin, Sparkles, ArrowLeft, Database } from "lucide-react";
import { useRouter } from "next/navigation";
import { ElasticVacationSearchModal } from "@/components/track-h/ElasticVacationSearchModal";

interface SearchModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const POPULAR_SEARCHES = [
  { label: "באלי, אינדונזיה", category: "איים טרופיים" },
  { label: "סנטוריני, יוון", category: "רומנטיקה וחופים" },
  { label: "האלפים השוויצריים", category: "טבע והרים" },
  { label: "האיים המלדיביים", category: "יוקרה ורוגע" },
  { label: "טוקיו, יפן", category: "תרבות וטכנולוגיה" },
  { label: "רומא, איטליה", category: "היסטוריה וקולינריה" },
];

export const SearchModal: React.FC<SearchModalProps> = ({ isOpen, onClose }) => {
  const [query, setQuery] = useState("");
  const [elasticOpen, setElasticOpen] = useState(false);
  const router = useRouter();

  if (elasticOpen) {
    return (
      <ElasticVacationSearchModal
        isOpen={true}
        onClose={() => {
          setElasticOpen(false);
          onClose();
        }}
        onSelectDestination={(dest) => {
          setElasticOpen(false);
          onClose();
          router.push(`/?destination=${encodeURIComponent(dest)}`);
        }}
      />
    );
  }

  if (!isOpen) return null;

  const handleSelect = (dest: string) => {
    onClose();
    router.push(`/?destination=${encodeURIComponent(dest)}`);
  };

  const filteredSearches = POPULAR_SEARCHES.filter(
    (s) =>
      s.label.toLowerCase().includes(query.toLowerCase()) ||
      s.category.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-start justify-center sm:pt-24 sm:px-4 bg-black/50 dark:bg-black/75 backdrop-blur-md animate-fade-in"
      dir="rtl"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-xl bg-surface text-ink rounded-t-3xl sm:rounded-3xl p-4 sm:p-6 pb-safe border border-hairline-strong shadow-2xl relative text-start max-h-[85dvh] sm:max-h-[90vh] overflow-y-auto">
        <div className="w-10 h-1 rounded-full bg-hairline-strong mx-auto mb-3 sm:hidden" />

        <div className="flex items-center gap-3 pb-3 border-b border-hairline">
          <Search className="w-5 h-5 text-brand shrink-0" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="חפש עיר, מדינה, חוויה או סגנון טיול..."
            className="w-full min-h-[44px] bg-transparent text-ink text-base font-semibold focus:outline-none placeholder:text-ink-subtle"
          />
          <button
            type="button"
            onClick={onClose}
            className="min-w-[44px] min-h-[44px] flex items-center justify-center rounded-full bg-elevated hover:bg-brand-soft text-ink-muted hover:text-brand border border-hairline transition shrink-0"
            aria-label="סגור חיפוש"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="mt-3">
          <button
            type="button"
            onClick={() => setElasticOpen(true)}
            className="w-full min-h-[44px] px-3.5 py-2.5 rounded-2xl bg-brand-soft hover:opacity-90 border border-brand/25 text-brand text-xs font-bold flex items-center justify-between gap-2 transition"
          >
            <span className="flex items-center gap-2 text-start">
              <Database className="w-4 h-4 shrink-0" />
              <span>חיפוש חופשות מתקדם לפי תקציב, קרבה לאטרקציות וכשרות</span>
            </span>
            <ArrowLeft className="w-4 h-4 shrink-0" />
          </button>
        </div>

        <div className="mt-4 space-y-3">
          <div className="text-xs font-semibold text-ink-muted flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-brand" />
            <span>יעדים פופולריים והצעות חיפוש</span>
          </div>

          <div className="space-y-1.5 max-h-72 overflow-y-auto">
            {filteredSearches.length > 0 ? (
              filteredSearches.map((item, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleSelect(item.label)}
                  className="w-full min-h-[52px] p-3 rounded-2xl bg-elevated/70 hover:bg-brand-soft border border-transparent hover:border-brand/20 flex items-center justify-between transition group text-start"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="p-2 rounded-xl bg-brand-soft text-brand transition shrink-0">
                      <MapPin className="w-4 h-4" />
                    </div>
                    <div className="min-w-0">
                      <div className="font-bold text-sm text-ink group-hover:text-brand transition truncate">
                        {item.label}
                      </div>
                      <div className="text-[11px] text-ink-subtle truncate">{item.category}</div>
                    </div>
                  </div>
                  <ArrowLeft className="w-4 h-4 text-ink-subtle group-hover:text-brand group-hover:-translate-x-1 transition shrink-0" />
                </button>
              ))
            ) : (
              <div className="py-6 text-center text-ink-subtle text-xs">
                לא נמצאו תוצאות עבור &quot;{query}&quot;
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
