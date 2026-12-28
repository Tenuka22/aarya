# Platforms

Aarya is intended to run everywhere. Only the web target is being built now.

| Target | Status | Notes |
|---|---|---|
| Web (WebAssembly) | Next | `wasm32-unknown`, `ui.web` host. 3D must be prototyped first: `ui.web` looks 2D-only. |
| Server | Planned | `http.Api` service shared with clients. Hosting on Cloudflare is unproven for Blood. |
| iOS | Planned | Blood `staticlib` (`ios-arm64`) behind a native shell, or the web build in a WebView. Needs macOS. |
| Android | Planned | Blood `cdylib` (`android-arm64`) via JNI, or the web build in a WebView. |
| macOS / Linux desktop | Planned | `pkg/ui` runs natively. |
| Windows desktop | Planned | Blood on Windows is experimental. |

`pkg/aarya.core` stays free of I/O so it compiles for every target above.
