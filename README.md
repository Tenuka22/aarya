# Aarya

Interactive learning material for explaining Buddhism, in the spirit of Duolingo.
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

Planned, not built yet: web app (WebAssembly), server, iOS, Android, desktop.
See [docs/PLATFORMS.md](docs/PLATFORMS.md).

## Develop
Install Blood 0.0.25 (Windows needs LLVM/Clang 16+ and Visual Studio Build Tools),
then:

```sh
blood check
blood test
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).
