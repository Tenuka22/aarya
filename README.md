# Aarya

Learn Buddhism through animations, diagrams and visuals. Keep the points that matter to you,
carry them through the day, and recall them later. See [how Aarya teaches](docs/LEARNING.md).
*Aarya* (Sinhala: noble, most valuable).

Written in [Blood](https://blood-lang.org). Blood is early pre-alpha with no
backward compatibility before 1.0, so the compiler version is pinned in
`workspace.blood`.

## Two ways to learn
- **Guided path:** start from zero and follow an ordered path toward "Nirvana".
- **Topic browser:** pick a subject (for example the Buddha) and jump to any lesson.

Both views read the same lesson graph and share one progress record.

The first unit is built: **The Birth of the Buddha**, a path of five lessons at `/`, from
the five great observations to the seven steps. Nothing is saved or locked; every lesson opens.

## Layout
| Package | Purpose |
|---|---|
| `pkg/aarya.core` | Lesson types, prerequisite graph, path and progress logic. No I/O (`caps: []`). |
| `pkg/aarya.content` | Every lesson, written as Blood code. |
| `pkg/aarya.ui` | Shared components: typed views in Blood, looks and motion in `aarya.css`. |
| `pkg/aarya.rig` | The character rig: bones, states, expressions and live layers. Every shared motion is a few poses in `moves/everyday.blood`. No drawing. |
| `pkg/aarya.figure` | Tools that draw a rigged figure in simple flat shapes, from any angle. No characters. |
| `pkg/aarya.characters` | The characters, one folder each. `registry.blood` lists them. People share the rig; an animal such as `elephant` has its own bones and its own drawing. |
| `apps/design` | The `/design` gallery, one WebAssembly island. |
| `apps/studio` | The character studio at `/design/characters/`, one WebAssembly island. |
| `pkg/aarya.backgrounds` | The pictures of places and ideas, drawn once by the build into `/pictures/`. |
| `apps/scenes` | Step-by-step lessons, one WebAssembly island: one character and one bubble at a time, lines that play by themselves, and a question every few lines. |
| `apps/web` | The web app: builds the pages and serves them on port 4000. It builds the learning path at `/`, a lesson page at `/learn/<unit>/<scene>/` for each scene on it, and the `/design/` pages. |
| `apps/server` | The API over the lessons, on port 8080. |

Planned, not built yet: lesson pages, iOS, Android, desktop.
See [docs/PLATFORMS.md](docs/PLATFORMS.md).

## Develop
Install Blood 0.0.25 (Windows needs LLVM/Clang 16+ and Visual Studio Build Tools),
then:

```sh
blood check
blood test
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).

### The voice of a lesson
Each English line uses the speaker named in its scene script; lines without a speaker use the narrator. `scripts/voice.py` maps each character to their Kokoro voice, records the line, its word timings and the shapes of the mouth, and writes the MP3 beside the lesson assets. After changing English copy or a speaker, regenerate that lesson:

```sh
uv run scripts/voice.py five-observations
```

Sound is on by default. Browsers allow no sound on a page opened from its address until the first click or key press, so the lesson waits for that gesture before playing. The mute button turns it off afterwards.
### Type
English and Pāli are set in Nunito Sans (real italic, variable weight); Sinhala is set in Yaldevi. Both are bundled in
`apps/web/public/fonts` under the SIL Open Font License, so text looks the same on every device.

## Run it
The server and the web app are separate programs.

| App | Address |
|---|---|
| Web | http://127.0.0.1:4000/ (the path) and http://127.0.0.1:4000/design/ |
| Server | http://127.0.0.1:8080/health and `/lessons` |

```sh
docker compose up --build            # both
docker compose up --build server     # only one
```
Or without Docker, each in its own terminal (building the pages needs `wasm-ld`, part of LLVM):

```sh
blood run aarya.server.main
```
```sh
sh scripts/build-web.sh              # set BLOOD to the compiler path if it is not on PATH
blood run aarya.web.main
```
