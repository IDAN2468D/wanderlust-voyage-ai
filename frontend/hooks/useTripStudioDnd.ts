"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { DragEvent } from "react";
import {
  TripStudioRecalcResponseSchema,
  type StudioDayPlan,
  type StudioSlot,
  type TripStudioRecalcResponse,
} from "@/lib/schemas/tripStudioSchemas";
import {
  changeActivitySlotInDays, cloneStudioDays,
  moveActivityInDays, nudgeActivityInDays, recalculateTripStudioLocal,
} from "@/lib/tripStudioMath";

export interface DragPayload { activityId: string; fromDay: number; }

const MAX_UNDO_HISTORY = 25;
const DEBOUNCE_MS = 180;

export function useTripStudioDnd(
  initialDays: StudioDayPlan[],
  initialShabbatObservant = false,
  budgetCapIls = 10000
) {
  const [days, setDays] = useState<StudioDayPlan[]>(() => cloneStudioDays(initialDays));
  const [shabbatObservant, setShabbatObservant] = useState(initialShabbatObservant);
  const [history, setHistory] = useState<StudioDayPlan[][]>([]);
  const [metrics, setMetrics] = useState<TripStudioRecalcResponse>(() =>
    recalculateTripStudioLocal({ shabbat_observant: initialShabbatObservant, budget_cap_ils: budgetCapIls, days: initialDays })
  );
  const [dragging, setDragging] = useState<DragPayload | null>(null);
  const [dragOverDay, setDragOverDay] = useState<number | null>(null);
  const [isSyncing, setIsSyncing] = useState(false);
  const [usedFallback, setUsedFallback] = useState(false);
  const [recalcMs, setRecalcMs] = useState(0);
  const daysRef = useRef<StudioDayPlan[]>(days);
  const historyRef = useRef<StudioDayPlan[][]>(history);
  const shabbatRef = useRef<boolean>(shabbatObservant);
  const abortRef = useRef<AbortController | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => { daysRef.current = days; }, [days]);
  useEffect(() => { historyRef.current = history; }, [history]);
  useEffect(() => { shabbatRef.current = shabbatObservant; }, [shabbatObservant]);

  const recalc = useCallback((nextDays: StudioDayPlan[], nextShabbat: boolean) => {
    const t0 = typeof performance !== "undefined" ? performance.now() : 0;
    setMetrics(recalculateTripStudioLocal({ shabbat_observant: nextShabbat, budget_cap_ils: budgetCapIls, days: nextDays }));
    if (typeof performance !== "undefined") setRecalcMs(Math.max(1, Math.round(performance.now() - t0)));
    if (timerRef.current) clearTimeout(timerRef.current);
    if (abortRef.current) abortRef.current.abort();
    timerRef.current = setTimeout(async () => {
      const controller = new AbortController();
      abortRef.current = controller;
      setIsSyncing(true);
      try {
        const res = await fetch("/api/trips/studio/recalculate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ shabbat_observant: nextShabbat, budget_cap_ils: budgetCapIls, days: nextDays }),
          signal: controller.signal,
        });
        if (!res.ok) throw new Error("recalc_unavailable");
        const parsed = TripStudioRecalcResponseSchema.safeParse(await res.json());
        if (!parsed.success) throw new Error("invalid_recalc_payload");
        setMetrics(parsed.data);
        setUsedFallback(false);
      } catch (err) {
        if (!(err instanceof DOMException && err.name === "AbortError")) setUsedFallback(true);
      } finally {
        if (abortRef.current === controller) setIsSyncing(false);
      }
    }, DEBOUNCE_MS);
  }, [budgetCapIls]);

  useEffect(() => () => {
    if (timerRef.current) clearTimeout(timerRef.current);
    if (abortRef.current) abortRef.current.abort();
  }, []);

  const commit = useCallback((transform: (cur: StudioDayPlan[]) => StudioDayPlan[] | null) => {
    const prev = daysRef.current;
    const next = transform(prev);
    if (!next) return;
    const nextHistory = [...historyRef.current.slice(-(MAX_UNDO_HISTORY - 1)), cloneStudioDays(prev)];
    daysRef.current = next;
    historyRef.current = nextHistory;
    setDays(next);
    setHistory(nextHistory);
    recalc(next, shabbatRef.current);
  }, [recalc]);

  const moveActivity = useCallback((id: string, fromDay: number, toDay: number, slot?: StudioSlot, idx?: number) => {
    commit((cur) => moveActivityInDays(cur, id, fromDay, toDay, slot, idx));
  }, [commit]);
  const nudgeActivity = useCallback((dayNumber: number, id: string, dir: "up" | "down") => {
    commit((cur) => nudgeActivityInDays(cur, dayNumber, id, dir));
  }, [commit]);
  const moveActivityByDayOffset = useCallback((id: string, fromDay: number, delta: -1 | 1) => {
    const curDays = daysRef.current;
    const target = curDays[curDays.findIndex((d) => d.day_number === fromDay) + delta];
    if (target) moveActivity(id, fromDay, target.day_number);
  }, [moveActivity]);
  const changeActivitySlot = useCallback((dayNumber: number, id: string, slot: StudioSlot) => {
    commit((cur) => changeActivitySlotInDays(cur, dayNumber, id, slot));
  }, [commit]);
  const undo = useCallback(() => {
    const curHistory = historyRef.current;
    if (curHistory.length === 0) return;
    const prev = curHistory[curHistory.length - 1];
    const nextHistory = curHistory.slice(0, -1);
    daysRef.current = prev;
    historyRef.current = nextHistory;
    setDays(prev);
    setHistory(nextHistory);
    recalc(prev, shabbatRef.current);
  }, [recalc]);
  const toggleShabbat = useCallback(() => {
    const next = !shabbatRef.current;
    shabbatRef.current = next;
    setShabbatObservant(next);
    recalc(daysRef.current, next);
  }, [recalc]);

  const onDragStart = useCallback((e: DragEvent, activityId: string, fromDay: number) => {
    setDragging({ activityId, fromDay });
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("application/json", JSON.stringify({ activityId, fromDay }));
  }, []);
  const onDragOverDay = useCallback((e: DragEvent, dayNumber: number) => {
    e.preventDefault(); e.dataTransfer.dropEffect = "move"; setDragOverDay(dayNumber);
  }, []);
  const onDropOnDay = useCallback((e: DragEvent, toDay: number) => {
    e.preventDefault();
    let payload = dragging;
    try { const raw = e.dataTransfer.getData("application/json"); if (raw) payload = JSON.parse(raw) as DragPayload; }
    catch { /* fallback to React drag state */ }
    if (payload) moveActivity(payload.activityId, payload.fromDay, toDay);
    setDragging(null); setDragOverDay(null);
  }, [dragging, moveActivity]);
  const onDragEnd = useCallback(() => { setDragging(null); setDragOverDay(null); }, []);

  return {
    days, shabbatObservant, metrics, isSyncing, usedFallback,
    stageLabel: "[STAGE: TRIP_STUDIO_RECALC]", recalcMs, dragging, dragOverDay,
    canUndo: history.length > 0, historyCount: history.length, undo, toggleShabbat,
    moveActivity, nudgeActivity, moveActivityByDayOffset, changeActivitySlot,
    onDragStart, onDragOverDay, onDropOnDay, onDragEnd,
  };
}
