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

## Layout
| Package | Purpose |
|---|---|
| `pkg/aarya.core` | Lesson types, prerequisite graph, path and progress logic. No I/O (`caps: []`). |
| `pkg/aarya.content` | Every lesson, written as Blood code. |
| `pkg/aarya.ui` | Shared components: typed views in Blood, looks and motion in `aarya.css`. |
| `apps/design` | The `/design` gallery, one WebAssembly island. |
| `apps/web` | Builds the static site into `target/web`. |
| `apps/server` | HTTP API over the lessons. Also serves the built site. |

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

## Run it
```sh
docker compose up --build        # http://127.0.0.1:8080/design/
```
Or without Docker (needs `wasm-ld`, part of LLVM):

```sh
sh scripts/build-web.sh          # set BLOOD to the compiler path if it is not on PATH
blood run aarya.server.main
```

The API answers at `/health` and `/lessons`.
