/**
 * A LITTLE CHRISTMAS WISH
 * Edit the words below to make them your own. Each string is one line on screen; '' is a pause.
 */
export const WISH = {
  /** who is waiting by the river, seen from behind: 'm1' to 'm7' are men, 'w1' to 'w7' are women, null for nobody */
  companion: 'm3' as string | null,
  /** the name shown in the menu once it can be opened */
  title: 'A Little Christmas Wish',
  /** shown first, on its own (leave '' for none), e.g. 'For Anna' */
  dedication: '',
  lines: [
    'Some places feel like dreams long before we get to visit them.',
    '',
    "Until the day we walk these streets together, here's a little piece of London for you.",
    '',
    'Merry Christmas ❤️',
  ],
  /** seconds each line takes to appear and rest */
  pace: 5,
}
