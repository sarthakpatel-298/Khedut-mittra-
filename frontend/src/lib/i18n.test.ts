import { describe, expect, it } from "vitest";
import { TRANSLATIONS, formatINR, formatNum, getCurrentSeasonKey } from "./i18n";

describe("i18n centralized dictionary", () => {
  it("has 100% key parity across English, Gujarati, and Hindi", () => {
    const enKeys = Object.keys(TRANSLATIONS.en).sort();
    const guKeys = Object.keys(TRANSLATIONS.gu).sort();
    const hiKeys = Object.keys(TRANSLATIONS.hi).sort();
    expect(guKeys).toEqual(enKeys);
    expect(hiKeys).toEqual(enKeys);
  });

  it("contains no empty translation strings", () => {
    for (const lang of ["en", "gu", "hi"] as const) {
      for (const [key, val] of Object.entries(TRANSLATIONS[lang])) {
        expect(val.trim().length, `${lang}.${key} is empty`).toBeGreaterThan(0);
      }
    }
  });
});

describe("formatting and season helpers", () => {
  it("formats INR values accurately with Indian grouping", () => {
    expect(formatINR(150000)).toBe("₹1,50,000");
    expect(formatINR(0)).toBe("₹0");
    expect(formatINR(null)).toBe("—");
    expect(formatINR(undefined)).toBe("—");
  });

  it("formats numbers safely", () => {
    expect(formatNum(1234.56, 1)).toBe("1,234.6");
    expect(formatNum(null)).toBe("—");
  });

  it("returns a valid Indian farming season", () => {
    expect(["kharif", "rabi", "zaid"]).toContain(getCurrentSeasonKey());
  });
});

