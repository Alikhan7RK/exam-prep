/** Turn "Exam, science , exam" into ["exam", "science"], like the API does. */
export function parseTags(text: string): string[] {
  const names = text
    .split(',')
    .map((name) => name.trim().toLowerCase())
    .filter((name) => name.length > 0);
  return [...new Set(names)];
}

export const MAX_TAGS = 10;
export const MAX_TAG_LENGTH = 30;

/** A message for tags the API would reject, or '' when they are fine. */
export function tagsProblem(tags: string[]): string {
  if (tags.length > MAX_TAGS) return $localize`Use at most ${MAX_TAGS}:max: tags.`;
  const long = tags.find((tag) => tag.length > MAX_TAG_LENGTH);
  return long
    ? $localize`Tags can be at most ${MAX_TAG_LENGTH}:max: characters (“${long}:tag:”).`
    : '';
}
