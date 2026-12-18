/** The browser's IANA time zone, such as "Asia/Qyzylorda", or '' if it is unknown. */
export function browserTimeZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone ?? '';
  } catch {
    return '';
  }
}
