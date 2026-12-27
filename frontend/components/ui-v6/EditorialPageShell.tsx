"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { useLocale } from "@/context/LocaleContext";

interface EditorialPageShellProps {
  children: React.ReactNode;
  eyebrow?: string;
  title?: string;
  subtitle?: string;
  backHref?: string;
  backLabel?: string;
  headerAction?: React.ReactNode;
  maxWidthClass?: string;
  heroSlot?: React.ReactNode;
  className?: string;
}

export default function EditorialPageShell({
  children,
  eyebrow,
  title,
  subtitle,
  backHref,
  backLabel,
  headerAction,
  maxWidthClass = "max-w-7xl",
  heroSlot,
  className = "",
}: EditorialPageShellProps) {
  const { dir, locale } = useLocale();
  const BackIcon = locale === "en" ? ArrowLeft : ArrowRight;
  const hasHeader = Boolean(eyebrow || title || subtitle || backHref || headerAction);

  return (
    <div className="min-h-[100dvh] flex flex-col bg-canvas text-ink overflow-x-clip" dir={dir}>
      <Navbar />

      {heroSlot}

      <main className={`flex-1 w-full pb-24 md:pb-8 ${className}`}>
        {hasHeader && (
          <section className={`w-full ${maxWidthClass} mx-auto px-4 sm:px-6 lg:px-10 pt-8 sm:pt-12 pb-6 sm:pb-8`}>
            <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4 border-b border-hairline pb-6 sm:pb-8">
              <div className="space-y-2.5 max-w-3xl text-start">
                {backHref && (
                  <Link
                    href={backHref}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-muted hover:text-brand transition-colors mb-1 min-h-[36px]"
                  >
                    <BackIcon className="w-3.5 h-3.5" />
                    <span>{backLabel || (locale === "en" ? "Back" : "חזרה")}</span>
                  </Link>
                )}

                {eyebrow && (
                  <p className="text-[11px] font-bold tracking-[0.14em] uppercase text-brand">
                    {eyebrow}
                  </p>
                )}

                {title && (
                  <h1 className="font-serif font-bold text-3xl sm:text-4xl lg:text-5xl text-ink tracking-[-0.015em] leading-[1.15]">
                    {title}
                  </h1>
                )}

                {subtitle && (
                  <p className="text-sm sm:text-base text-ink-muted leading-relaxed max-w-2xl">
                    {subtitle}
                  </p>
                )}
              </div>

              {headerAction && (
                <div className="shrink-0 flex items-center gap-2.5">
                  {headerAction}
                </div>
              )}
            </div>
          </section>
        )}

        <div className={`w-full ${maxWidthClass} mx-auto px-4 sm:px-6 lg:px-10`}>
          {children}
        </div>
      </main>

      <Footer />
    </div>
  );
}
