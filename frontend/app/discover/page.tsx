"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Database, ScanSearch, Sparkles } from "lucide-react";
import EditorialPageShell from "@/components/ui-v6/EditorialPageShell";
import { useLocale } from "@/context/LocaleContext";
import { SidekickPulseStrip } from "@/components/track-h/SidekickPulseStrip";
import { ProactiveInterestsCard } from "@/components/track-h/ProactiveInterestsCard";
import { PriceGuardShieldCard } from "@/components/track-h/PriceGuardShieldCard";
import { AcpAgentBridgeCard } from "@/components/track-h/AcpAgentBridgeModal";
import { ScreenshotLookbookModal } from "@/components/track-h/ScreenshotLookbookModal";
import { ElasticVacationSearchModal } from "@/components/track-h/ElasticVacationSearchModal";

export default function DiscoverTrackHPage() {
  const router = useRouter();
  const { dir, t } = useLocale();
  const [lookbookOpen, setLookbookOpen] = useState(false);
  const [elasticOpen, setElasticOpen] = useState(false);

  return (
    <EditorialPageShell
      maxWidthClass="max-w-7xl"
      heroSlot={
        <section
          dir={dir}
          className="border-b border-hairline bg-canvas px-4 sm:px-6 lg:px-10 pt-8 pb-8 sm:pt-12 sm:pb-12"
        >
          <div className="max-w-7xl mx-auto">
            <div className="editorial-card rounded-3xl p-6 sm:p-8 lg:p-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
              <div className="space-y-3 max-w-2xl min-w-0">
                <span className="editorial-pill inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-brand-soft border border-brand/20 text-brand text-xs font-semibold">
                  <Sparkles className="w-3.5 h-3.5 shrink-0" />
                  {t("32 מומחי נסיעות אישיים לשירותך", "32 Personal Travel Specialists")}
                </span>
                <h1 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-semibold text-ink tracking-tight leading-[1.15]">
                  {t("מרכז הגילוי והמבצעים לחופשה הבאה שלך", "Travel Discovery & Smart Deals Hub")}
                </h1>
                <p className="text-sm sm:text-base text-ink-muted leading-relaxed">
                  {t(
                    "חיפוש חופשות מתקדם לפי תקציב, קרבה לאטרקציות וכשרות, הזמנת חבילות מותאמות, התראות דילים מנתב\"ג, תכנון חופשה מצילום מסך והגנת ירידת מחיר ל-30 יום.",
                    "Smart vacation search by budget, landmarks & kosher options, instant deal alerts from TLV, photo-to-trip planning & 30-day Price Drop Protection."
                  )}
                </p>
              </div>
              <div className="flex flex-col sm:flex-row gap-3 shrink-0 w-full lg:w-auto">
                <button
                  type="button"
                  onClick={() => setElasticOpen(true)}
                  className="min-h-[44px] px-5 py-3 rounded-2xl text-sm font-semibold bg-elevated hover:bg-surface text-ink border border-hairline-strong flex items-center justify-center gap-2 transition"
                >
                  <Database className="w-4 h-4 text-brand shrink-0" />
                  <span>{t("חיפוש חופשות מתקדם", "Smart Vacation Search")}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setLookbookOpen(true)}
                  className="editorial-btn-primary min-h-[44px] px-6 py-3 rounded-2xl text-sm font-semibold flex items-center justify-center gap-2 shrink-0"
                >
                  <ScanSearch className="w-4 h-4 shrink-0" />
                  <span>{t("תכנן חופשה מתמונה", "Plan Trip From Photo")}</span>
                </button>
              </div>
            </div>
          </div>
        </section>
      }
    >
      <div dir={dir} className="space-y-8 sm:space-y-10 min-w-0">
        <SidekickPulseStrip />

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 lg:gap-8">
          <ProactiveInterestsCard />
          <PriceGuardShieldCard />
        </div>

        <AcpAgentBridgeCard />
      </div>

      <ScreenshotLookbookModal
        isOpen={lookbookOpen}
        onClose={() => setLookbookOpen(false)}
        onSelectDestination={(dest) => router.push(`/?destination=${encodeURIComponent(dest)}#planner-form`)}
      />
      <ElasticVacationSearchModal
        isOpen={elasticOpen}
        onClose={() => setElasticOpen(false)}
        onSelectDestination={(dest) => router.push(`/?destination=${encodeURIComponent(dest)}#planner-form`)}
      />
    </EditorialPageShell>
  );
}
