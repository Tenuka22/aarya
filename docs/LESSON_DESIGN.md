# Lesson design patterns

Read this before you change a lesson, add one, or draw anything for it. Each pattern was tried with the owner of the
app, and the ones under "Tried and rejected" were turned down. The model to copy is lesson 1,
`apps/scenes/tusita/five_observations.blood`, at `/learn/birth-of-the-buddha/five-observations/`.

## Telling
- **The reason comes first.** The narrator says what is looked at and why it matters. Then the character decides. A fact
  with no reason before it ("People live to a hundred years") confuses.
- **The narrator explains, a character only speaks.** A character says words or thoughts that the source gives them.
  Everything else is the narrator's. Check each line against the source named at the top of its file, online, and never
  from memory.
- **One or two short sentences to a line.** A Sinhala title of one to three words stands over it. The rest is English.
- **The lesson plays by itself.** A line goes on `BREATH` seconds after it is said. Only a question waits. Pause and Next
  are always there.

## The stage
- **One character at a time, large, always in the same place.** When the speaker changes, the last one ducks, the next
  one springs up in the same spot, and the bubble follows (`duck`, `spring` and `bubble-in` in `path.css`).
- **Always doing something.** Each line names an `act` from `pkg/aarya.rig/moves/everyday.blood`. A gesture uses the arm on
  the side of the bubble, clear of the body, so that its outline can be read.
- **The background is flat.** No scenery stands behind the one on stage.

## The picture frame
- **Everything shown besides the speaker goes into one frame over the words**: a place, an idea or a person. Nothing small
  floats under the bubble.
- **Only the lines of a topic have a picture.** A picture on every line makes none of them matter.
- **Draw the idea, not a label**: a life from baby to old man for "when lives are too long", a line on water for advice
  that fades, a golden plain for the Middle Country.
- **A person is shown from the waist up, with their place blurred behind them** (`guest` with `place`).
- **A land is a landscape.** Show one large sunlit place that fills the frame, not a map or a diagram.
- Pictures are in `pkg/aarya.backgrounds` and take their colours from `aarya.figure.theme`. The build draws each one once to
  `/pictures/<slug>.svg`, so it costs nothing while the lesson moves. All of them are on `/design/pictures/`.

## Going through several things
- List them as `topics`. When the narrator names them (`names_topics`), their circles appear under the words, then fly
  to the bottom bar. The one being told opens into its title, and the ones behind are ticked.

## Questions
- Ask after the teaching, about something just told. Nothing on screen gives the answer away.
- Give every answer a small square picture, or none of them (`pictures`). One picture alone is a hint.
- **Every answer is felt and spoken.** Right: a sound, a jump, and praise aloud. Wrong: her shoulders drop, she shakes her
  head, says "Not quite. Try again!", then smiles and holds her hand out to the other answers. A second wrong answer gets
  the same care as the first. The words are in `apps/scenes/remarks.blood`.

## The last screen
- It fits one screen: the narrator, the score, and two to six **names** to remember, with pictures (`names`). Never list the
  lines of the lesson.

## Voice
- The mouth follows the sounds of the recording, not its spelling. Run `uv run scripts/voice.py` after any change to a line.
- A Pāli or Sinhala name needs its sounds in `scripts/pronunciations.json`, or it is read as if it were English.
- No pauses are added. Kokoro makes its own.

## Look
- Use the components of `pkg/aarya.ui`; add a missing one there and not in a lesson.
- No focus rings in a lesson. What the keyboard is on darkens instead.
- Soft filled shapes, and no outlines around the bubble or the frame.

## Tried and rejected
- Characters sliding past each other, or two on stage at once with one faded.
- A small full figure standing under the bubble.
- Earlier lines repeated over the bubble.
- "Keep this" and a wide Continue button under every line.
- The whole lesson listed on the last screen.
- Jambudīpa as a diagram of Mount Sineru, and the Middle Country as a map.

## Before you finish
- `blood check` and `blood test`. `apps/scenes/scenes_tests.blood` holds many of these patterns as tests.
- Build with `sh scripts/build-web.sh` and watch the lesson play in a real browser with sound, at desktop and phone size.

## Sound

- Answer effects (`voice/correct.mp3`, `voice/wrong.mp3`) are wordless chimes. Spoken words there echo the narrator's reply.
- Only `scripts/voice.py` records speech. Every recording is listed at `/design/sounds/`.

## Pictures

- Bright, saturated, light scenes. Rejected: a Kandyan temple-painting restyle (dark red and ochre grounds, outlines, borders) as dull and washed out.
- Where a character is in a picture, wrap the scenery behind them in `aarya.backgrounds.behind`; the character stays sharp.
