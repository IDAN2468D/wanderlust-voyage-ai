/**
 * SSR-safe IndexedDB storage for Agent #39 OfflineSurvivalPack bundles,
 * with localStorage fallback, SHA-256/schema verification, and PII guardrails.
 */

import {
  MAX_OFFLINE_PACK_BYTES,
  OfflineSurvivalPackSchema,
  type OfflineSurvivalPack,
} from "@/lib/validators/offlineVaultSchemas";

const DB_NAME = "wanderlust_survival_vault_v1";
const STORE_NAME = "packs";
const LS_KEY = "wanderlust_survival_vault_v1";
const MAX_LOCAL_PACKS = 10;

const PII_PATTERN =
  /(?:bearer\s+[A-Za-z0-9._-]+|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|\b(?:\d[ -]?){13,19}\b|(?:passport|דרכון)\s*[:#=-]?\s*[A-Z0-9-]{6,12})/i;

function isBrowser(): boolean {
  return typeof window !== "undefined";
}

function openVaultDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (!isBrowser() || !("indexedDB" in window)) {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = window.indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "pack_id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function readLocalFallback(): OfflineSurvivalPack[] {
  if (!isBrowser()) return [];
  try {
    const raw = window.localStorage.getItem(LS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .map((item) => OfflineSurvivalPackSchema.safeParse(item))
      .filter((r) => r.success)
      .map((r) => r.data);
  } catch {
    return [];
  }
}

function writeLocalFallback(packs: OfflineSurvivalPack[]): void {
  if (!isBrowser()) return;
  try {
    window.localStorage.setItem(LS_KEY, JSON.stringify(packs.slice(0, MAX_LOCAL_PACKS)));
  } catch {
    // Ignore storage quota failures
  }
}

export interface PackIntegrityResult {
  valid: boolean;
  reason?: string;
}

export function verifyOfflinePackIntegrity(pack: unknown): PackIntegrityResult {
  const parsed = OfflineSurvivalPackSchema.safeParse(pack);
  if (!parsed.success) {
    return { valid: false, reason: "schema_mismatch" };
  }
  const serialized = JSON.stringify(parsed.data);
  const byteLength =
    typeof TextEncoder !== "undefined"
      ? new TextEncoder().encode(serialized).length
      : serialized.length;
  if (byteLength > MAX_OFFLINE_PACK_BYTES) {
    return { valid: false, reason: "payload_too_large" };
  }
  if (PII_PATTERN.test(serialized)) {
    return { valid: false, reason: "pii_detected" };
  }
  if (!/^[0-9a-f]{64}$/i.test(parsed.data.sha256_checksum)) {
    return { valid: false, reason: "invalid_checksum" };
  }
  return { valid: true };
}

export async function saveOfflinePack(pack: OfflineSurvivalPack): Promise<boolean> {
  if (!isBrowser()) return false;
  const check = verifyOfflinePackIntegrity(pack);
  if (!check.valid) return false;

  let savedToIdb = false;
  try {
    const db = await openVaultDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(pack);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    savedToIdb = true;
  } catch {
    // Fall through to localStorage fallback
  }

  const existing = readLocalFallback().filter((p) => p.pack_id !== pack.pack_id);
  writeLocalFallback([pack, ...existing]);
  return savedToIdb || readLocalFallback().some((p) => p.pack_id === pack.pack_id);
}

export async function loadOfflinePack(packIdOrDestination: string): Promise<OfflineSurvivalPack | null> {
  if (!isBrowser()) return null;
  const target = packIdOrDestination.trim().toLowerCase();
  const packs = await listOfflinePacks();
  return (
    packs.find((p) => p.pack_id.toLowerCase() === target) ||
    packs.find((p) => p.destination.toLowerCase() === target) ||
    packs.find((p) => p.destination_he.toLowerCase() === target) ||
    null
  );
}

export async function listOfflinePacks(): Promise<OfflineSurvivalPack[]> {
  if (!isBrowser()) return [];
  try {
    const db = await openVaultDb();
    const rows = await new Promise<unknown[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => resolve((req.result as unknown[]) || []);
      req.onerror = () => reject(req.error);
    });
    const valid = rows
      .filter((item) => verifyOfflinePackIntegrity(item).valid)
      .map((item) => OfflineSurvivalPackSchema.parse(item));
    if (valid.length > 0) return valid;
  } catch {
    // Fall back to localStorage
  }
  return readLocalFallback().filter((item) => verifyOfflinePackIntegrity(item).valid);
}

export async function deleteOfflinePack(packId: string): Promise<void> {
  if (!isBrowser()) return;
  try {
    const db = await openVaultDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(packId);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } catch {
    // Ignore IDB errors
  }
  writeLocalFallback(readLocalFallback().filter((p) => p.pack_id !== packId));
}

export async function registerVaultServiceWorker(): Promise<boolean> {
  if (!isBrowser() || !("serviceWorker" in navigator)) return false;
  try {
    await navigator.serviceWorker.register("/sw-vault.js", { scope: "/" });
    return true;
  } catch {
    return false;
  }
}
