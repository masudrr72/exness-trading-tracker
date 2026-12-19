const TZ = "Asia/Dhaka";

export const num = (n: number, digits = 2) =>
  n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const usc = (n: number, digits = 2) => `${n < 0 ? "-" : ""}${num(Math.abs(n), digits)} USC`;

export const bdt = (n: number) => `${n < 0 ? "-" : ""}৳${num(Math.abs(n), 0)}`;

export const signed = (n: number, digits = 2) => `${n > 0 ? "+" : n < 0 ? "-" : ""}${num(Math.abs(n), digits)}`;

export const tone = (n: number) => (n > 0 ? "text-gain" : n < 0 ? "text-loss" : "text-ink-300");

export function todayDhaka(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: TZ });
}

const dtf = new Intl.DateTimeFormat("en-GB", {
  timeZone: TZ,
  day: "2-digit",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function dhakaTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "—" : dtf.format(d);
}

const dayFmt = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, day: "2-digit", month: "short" });

export function dhakaDay(ms: number): string {
  return dayFmt.format(new Date(ms));
}

export function shortDate(isoDate: string): string {
  const [, m, d] = isoDate.split("-");
  return `${d}/${m}`;
}

export function price(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 5 });
}
