# How Aarya teaches

Aarya teaches through animations, diagrams and visuals. It is not a question-and-answer app.
Questions come after the teaching and exist to strengthen memory.

## The lesson loop
1. **Watch.** The lesson plays line by line, and the learner can pause it or skip ahead.
2. **Keep.** The learner decides which points are important and highlights them on the last screen of the lesson. The app does not choose for them.
3. **Carry.** The learner repeats the kept points to themselves during the day. This is where Shraddha grows, so it is the heart of the app.
4. **Recall.** Small questions right after the lesson, and later questions from older lessons, so the knowledge stays.

The guided path and the topic browser both open the same lessons and use the same loop.

## Not decided yet
- How the app reminds a learner to carry a point (notification, widget, or only inside the app).
- When older lessons come back for recall.
- Whether recall favours the points the learner kept.

## Design and scene rules

The patterns every lesson follows, and the ones that were tried and rejected, are in [LESSON_DESIGN.md](LESSON_DESIGN.md).

- Lesson copy lives with each lesson in `apps/scenes`. Character drawings and voices are registered in `pkg/aarya.characters`.
- Each step draws on a flat background. One character at a time stands beside one speech bubble, always in the same place; do not draw scene art behind them.
- The narrator says what happens and why it matters before a character acts or decides, so no line comes without its reason.
- A character says only words or thoughts the source gives them. Everything else is the narrator's, and `shows` puts the character on stage while she tells it.
- A lesson that goes through several things in turn lists them as `topics`. They become the circles of the bottom bar.
- Every line names its speaker when it is character dialogue. A line without `speaker` belongs to the narrator. `scripts/voice.py` selects the matching Kokoro voice and writes its audio, its word timings and the shapes of the mouth.
- Update the canonical scene component once and let each route consume it. Do not copy scene art, character poses, dialogue or timing into another page.