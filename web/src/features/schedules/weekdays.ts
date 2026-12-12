import type { Weekday } from "../../api/client";

/** The days in calendar order, Monday first, with the names the remote shows for them. */
export const WEEKDAYS: readonly { day: Weekday; shortName: string; name: string }[] = [
  { day: "mon", shortName: "Mo", name: "Monday" },
  { day: "tue", shortName: "Tu", name: "Tuesday" },
  { day: "wed", shortName: "We", name: "Wednesday" },
  { day: "thu", shortName: "Th", name: "Thursday" },
  { day: "fri", shortName: "Fr", name: "Friday" },
  { day: "sat", shortName: "Sa", name: "Saturday" },
  { day: "sun", shortName: "Su", name: "Sunday" },
];

const WORKDAYS: readonly Weekday[] = ["mon", "tue", "wed", "thu", "fri"];
const WEEKEND: readonly Weekday[] = ["sat", "sun"];

/** The days a schedule runs, said the way a person would: "Every day", "Weekdays", "Mon, Wed". */
export function describeDays(days: readonly Weekday[]): string {
  const chosen = new Set(days);
  const isExactly = (group: readonly Weekday[]) =>
    chosen.size === group.length && group.every((day) => chosen.has(day));
  if (chosen.size === WEEKDAYS.length) {
    return "Every day";
  }
  if (isExactly(WORKDAYS)) {
    return "Weekdays";
  }
  if (isExactly(WEEKEND)) {
    return "Weekends";
  }
  return WEEKDAYS.filter(({ day }) => chosen.has(day))
    .map(({ name }) => name.slice(0, 3))
    .join(", ");
}
