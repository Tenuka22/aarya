# Platforms

Aarya is intended to run everywhere. Only the web target and a local server are being built now.

| Target | Status | Notes |
|---|---|---|
| Server | Building | `apps/server`, the API only (port 8080). Runs locally and in Docker. |
| Web (WebAssembly) | Building | `apps/web`, its own app and container (port 4000). `blood-web` islands on `wasm32-unknown-unknown`. The `/design` gallery runs; lesson pages are next. `blood-web` calls itself experimental, so it is pinned to one commit. |
| iOS | Planned | Blood `staticlib` (`ios-arm64`) behind a native shell, or the web build in a WebView. Needs macOS. |
| Android | Planned | Blood `cdylib` (`android-arm64`), `pkg/jni`, or the web build in a WebView. |
| macOS / Linux desktop | Planned | `pkg/ui` runs natively. |
| Windows desktop | Planned | Blood on Windows is experimental. |

## Decisions
- **Hosting:** Docker, run locally for now (`docker compose up --build`). No cloud deployment is planned yet.
- **3D:** Blood draws WebGL2 from the browser through `blood-web`'s `web.GpuBuf` command buffers, with no user-written JS (blood-lang.org does this). The 3D spike should confirm what a lesson shape needs (meshes, lighting, picking).
- `pkg/aarya.core` stays free of I/O so it compiles for every target above.
