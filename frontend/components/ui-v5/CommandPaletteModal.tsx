"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowLeft, ArrowRight, Camera, Command, CornerDownLeft, FileText, Film,
  Globe, Plane, Search, ShieldCheck, Sparkles, User, Users, X,
} from "lucide-react";
import { useLocale } from "@/context/LocaleContext";
import {
  COMMAND_ACTIONS, COMMAND_CATEGORY_LABELS, CommandAction, filterCommandActions,
} from "@/lib/ui-v5/commandActions";

export interface CommandPaletteModalProps {
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
  onSelectAction: (action: CommandAction) => void;
}

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  sparkles: Sparkles, camera: Camera, shield: ShieldCheck, film: Film, file: FileText,
  users: Users, plane: Plane, search: Search, globe: Globe, user: User,
};

const KBD = "px-1.5 py-0.5 rounded bg-white/10 border border-white/15 text-[10px] font-mono leading-none";

export const CommandPaletteModal: React.FC<CommandPaletteModalProps> = ({
  isOpen, onOpenChange, onSelectAction,
}) => {
  const { locale, dir, t } = useLocale();
  const isHe = locale !== "en";
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const itemRefs = useRef<(HTMLButtonElement | null)[]>([]);

  const filtered = useMemo(() => filterCommandActions(COMMAND_ACTIONS, query), [query]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        onOpenChange(!isOpen);
      } else if (isOpen && e.key === "Escape") {
        e.preventDefault();
        onOpenChange(false);
      }
    };
    const onOpenEvent = () => onOpenChange(true);
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("wanderlust:open-command-palette", onOpenEvent);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("wanderlust:open-command-palette", onOpenEvent);
    };
  }, [isOpen, onOpenChange]);

  useEffect(() => {
    if (!isOpen) return;
    setQuery("");
    setActiveIndex(0);
    const id = window.requestAnimationFrame(() => inputRef.current?.focus());
    return () => window.cancelAnimationFrame(id);
  }, [isOpen]);

  useEffect(() => { setActiveIndex(0); }, [query]);

  useEffect(() => {
    if (isOpen) itemRefs.current[activeIndex]?.scrollIntoView({ block: "nearest" });
  }, [activeIndex, isOpen]);

  if (!isOpen) return null;

  const execute = (action: CommandAction) => {
    onOpenChange(false);
    onSelectAction(action);
  };

  const handleInputKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown" && filtered.length) {
      e.preventDefault();
      setActiveIndex((i) => (i + 1) % filtered.length);
    } else if (e.key === "ArrowUp" && filtered.length) {
      e.preventDefault();
      setActiveIndex((i) => (i - 1 + filtered.length) % filtered.length);
    } else if (e.key === "Enter" && filtered[activeIndex]) {
      e.preventDefault();
      execute(filtered[activeIndex]);
    }
  };

  const ArrowIcon = isHe ? ArrowLeft : ArrowRight;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-[#04070E]/75 backdrop-blur-sm px-3 pt-[10vh] sm:pt-[13vh] transform-gpu motion-reduce:transition-none"
      dir={dir} role="dialog" aria-modal="true" aria-label={t("פלטת פקודות AI", "AI Command Palette")}
      onMouseDown={(e) => { if (e.target === e.currentTarget) onOpenChange(false); }}
    >
      <div className="glass-capsule w-full max-w-2xl rounded-2xl border border-white/15 bg-[#0B1220]/95 shadow-[0_28px_80px_-12px_rgba(0,0,0,0.88)] overflow-hidden transform-gpu transition-[transform,opacity] duration-150 motion-reduce:transition-none">
        <div className="flex items-center gap-3 px-4 py-3.5 border-b border-white/10">
          <div className="w-8 h-8 rounded-xl bg-mint-500/15 border border-mint-400/30 flex items-center justify-center shrink-0">
            <Command className="w-4 h-4 text-mint-300" />
          </div>
          <input
            ref={inputRef} type="text" value={query}
            onChange={(e) => setQuery(e.target.value)} onKeyDown={handleInputKeyDown}
            placeholder={t("חפש סוכן או פעולה... (קבלה, ויזה, רילס, טיסות TLV)", "Search an agent or action... (receipt, visa, reel, TLV flights)")}
            className="flex-1 bg-transparent text-sm text-white placeholder:text-slate-400 focus:outline-none text-start min-w-0"
          />
          <kbd dir="ltr" className={`hidden sm:inline-flex items-center text-slate-300 shrink-0 ${KBD}`}>Esc</kbd>
          <button
            type="button" onClick={() => onOpenChange(false)}
            aria-label={t("סגור פלטת פקודות", "Close command palette")}
            className="w-8 h-8 rounded-lg hover:bg-white/10 text-slate-300 flex items-center justify-center transition-opacity shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div role="listbox" className="max-h-[56vh] overflow-y-auto p-2 space-y-1">
          {filtered.length === 0 ? (
            <div className="py-10 text-center space-y-1">
              <p className="text-sm font-semibold text-slate-200">{t("לא נמצאו פקודות תואמות", "No matching commands found")}</p>
              <p className="text-xs text-slate-400">{t("נסה מילים כמו קבלה, ויזה, טיסות, רילס או פרופיל", "Try terms like receipt, visa, flights, reel, or profile")}</p>
            </div>
          ) : filtered.map((action, idx) => {
            const Icon = ICONS[action.iconName] || Sparkles;
            const isActive = idx === activeIndex;
            const cat = COMMAND_CATEGORY_LABELS[action.category];
            const badge = isHe ? action.badgeHe : action.badgeEn;
            return (
              <button
                key={action.id} ref={(el) => { itemRefs.current[idx] = el; }}
                type="button" role="option" aria-selected={isActive}
                onMouseEnter={() => setActiveIndex(idx)} onClick={() => execute(action)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl border text-start transition-[transform,opacity] duration-100 transform-gpu motion-reduce:transition-none ${
                  isActive ? "bg-mint-500/15 border-mint-400/40 text-white" : "bg-transparent border-transparent text-slate-200 hover:bg-white/[0.06]"
                }`}
              >
                <div className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 border ${
                  isActive ? "bg-mint-500/20 border-mint-400/40 text-mint-300" : "bg-white/[0.05] border-white/10 text-slate-300"
                }`}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-white truncate">{isHe ? action.titleHe : action.titleEn}</span>
                    {badge && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-champagne-400/20 text-champagne-200 border border-champagne-400/30 shrink-0">{badge}</span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 truncate">{isHe ? action.descHe : action.descEn}</p>
                </div>
                <div className="hidden sm:flex items-center gap-2 shrink-0">
                  <span className="text-[10px] text-slate-400 font-medium">{isHe ? cat.he : cat.en}</span>
                  {action.shortcut && <kbd dir="ltr" className={`text-slate-300 ${KBD}`}>{action.shortcut}</kbd>}
                  <ArrowIcon className={`w-3.5 h-3.5 ${isActive ? "text-mint-300" : "text-slate-500"}`} />
                </div>
              </button>
            );
          })}
        </div>

        <div className="flex items-center justify-between gap-2 px-4 py-2.5 border-t border-white/10 bg-[#070C17]/80 text-[11px] text-slate-400">
          <div className="flex items-center gap-3 flex-wrap">
            <span className="flex items-center gap-1"><kbd dir="ltr" className={`text-slate-200 ${KBD}`}>↑↓</kbd><span>{t("ניווט", "Navigate")}</span></span>
            <span className="flex items-center gap-1">
              <kbd dir="ltr" className={`inline-flex items-center text-slate-200 ${KBD}`}><CornerDownLeft className="w-2.5 h-2.5" /></kbd>
              <span>{t("הפעל", "Open")}</span>
            </span>
            <span className="hidden sm:flex items-center gap-1"><kbd dir="ltr" className={`text-slate-200 ${KBD}`}>Esc</kbd><span>{t("סגור", "Close")}</span></span>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            <kbd dir="ltr" className={`text-mint-300 ${KBD}`}>⌘K</kbd>
            <span className="text-slate-500">/</span>
            <kbd dir="ltr" className={`text-mint-300 ${KBD}`}>Ctrl+K</kbd>
          </div>
        </div>
      </div>
    </div>
  );
};
