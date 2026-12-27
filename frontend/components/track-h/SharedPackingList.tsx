"use client";

import React from "react";
import { CheckCircle2, Circle, Luggage } from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import type { PackingItem } from "@/lib/validators/groupRoomSchemas";

interface SharedPackingListProps {
  items: PackingItem[];
  pendingItemId?: string | null;
  onToggle: (itemId: string, nextChecked: boolean) => void;
}

const CATEGORY_LABELS: Record<string, { he: string; en: string }> = {
  documents: { he: "מסמכים", en: "Documents" },
  electronics: { he: "אלקטרוניקה", en: "Electronics" },
  health: { he: "בריאות", en: "Health" },
  clothing: { he: "ביגוד", en: "Clothing" },
  general: { he: "כללי", en: "General" },
};

export const SharedPackingList: React.FC<SharedPackingListProps> = ({
  items,
  pendingItemId,
  onToggle,
}) => {
  const { dir, t, locale } = useLocale();
  const checkedCount = items.filter((item) => item.is_checked).length;
  const pct = items.length > 0 ? Math.round((checkedCount / items.length) * 100) : 0;

  return (
    <section
      dir={dir}
      className="editorial-card rounded-3xl p-4 sm:p-5 space-y-4"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-2 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-700 dark:text-emerald-300 shrink-0">
            <Luggage className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h2 className="text-sm sm:text-base font-bold text-ink">
              {t("רשימת ציוד משותפת", "Shared Packing Checklist")}
            </h2>
            <p className="text-[11px] text-ink-muted">
              {t("סמנו פריטים בזמן אמת לכל הקבוצה", "Check off items live for the whole group")}
            </p>
          </div>
        </div>
        <span className="text-xs font-bold text-emerald-700 dark:text-emerald-300 tabular-nums shrink-0" dir="ltr">
          {checkedCount}/{items.length} ({pct}%)
        </span>
      </div>

      <div className="h-2 rounded-full bg-elevated overflow-hidden border border-hairline">
        <div
          className="h-full rounded-full bg-brand transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>

      {items.length === 0 ? (
        <p className="text-xs text-ink-muted py-6 text-center rounded-2xl bg-elevated border border-hairline">
          {t("אין פריטים ברשימת הציוד המשותפת.", "No shared packing items yet.")}
        </p>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => {
            const cat = CATEGORY_LABELS[item.category] || CATEGORY_LABELS.general;
            const busy = pendingItemId === item.item_id;
            return (
              <li key={item.item_id}>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onToggle(item.item_id, !item.is_checked)}
                  className={`w-full min-h-[52px] flex items-center gap-3 p-3 rounded-2xl border text-start transition ${
                    item.is_checked
                      ? "bg-emerald-500/10 border-emerald-500/30"
                      : "bg-elevated border-hairline hover:border-hairline-strong"
                  } ${busy ? "opacity-60 cursor-wait" : "cursor-pointer"}`}
                >
                  {item.is_checked ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-700 dark:text-emerald-300 shrink-0" />
                  ) : (
                    <Circle className="w-5 h-5 text-ink-subtle shrink-0" />
                  )}
                  <div className="min-w-0 flex-1">
                    <p
                      className={`text-xs sm:text-sm font-medium ${
                        item.is_checked ? "line-through text-ink-subtle" : "text-ink"
                      }`}
                    >
                      {item.label}
                    </p>
                    <div className="flex flex-wrap items-center gap-2 mt-1 text-[10px] text-ink-subtle">
                      <span className="px-2 py-0.5 rounded-full bg-surface border border-hairline text-ink-muted">
                        {locale === "he" ? cat.he : cat.en}
                      </span>
                      {item.updated_by && (
                        <span>
                          {t("עודכן ע״י", "Updated by")} {item.updated_by}
                        </span>
                      )}
                      {item.updated_by && (
                        <span dir="ltr" className="tabular-nums">
                          {item.updated_at_display}
                        </span>
                      )}
                    </div>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
};
