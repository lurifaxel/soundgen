export function formatTimestamp(value) {
  if (!value) {
    return "<none>";
  }
  return new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(value);
}
