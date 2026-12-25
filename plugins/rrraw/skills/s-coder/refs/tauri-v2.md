# Tauri v2

Tauri-specific patterns for desktop apps: the frontend (§1–§7, React) and the Rust side (§8). For general Rust: see `rust.md`. For general React: see `react-18.md`.
For data fetching: see `react-query.md` (REST) or `react-apollo.md` (GraphQL).

---

## 1. Import Paths (v2 Breaking Changes)

v2 restructured all JS APIs. Core moved, OS features became plugins.

| v1 | v2 |
|----|-----|
| `@tauri-apps/api/tauri` | `@tauri-apps/api/core` |
| `@tauri-apps/api/fs` | `@tauri-apps/plugin-fs` |
| `@tauri-apps/api/dialog` | `@tauri-apps/plugin-dialog` |
| `@tauri-apps/api/shell` | `@tauri-apps/plugin-shell` |
| `@tauri-apps/api/http` | `@tauri-apps/plugin-http` |
| `@tauri-apps/api/clipboard` | `@tauri-apps/plugin-clipboard-manager` |
| `tauri-plugin-store` (Store) | `@tauri-apps/plugin-store` (LazyStore) |

Plugins require Cargo dependency + `tauri::Builder::default().plugin(...)` registration.

---

## 2. Command Invocation

Type-safe `invoke()` wrapper using `ApiResponse<T>` from `react-18.md`.

```typescript
import { invoke } from '@tauri-apps/api/core';

async function tauriCall<TResponse, TRequest = void>(
  command: string,
  args?: TRequest
): Promise<ApiResponse<TResponse>> {
  try {
    const data = await invoke<TResponse>(command, args);
    return { data, error: null };
  } catch (e) {
    return { data: null, error: parseCommandError(e) };
  }
}
```

The error arrives as the Rust error type serializes: an object for a `Serialize` struct (§8), a string for `Result<T, String>` and for Tauri's own errors. Handle both:

```typescript
function isApiError(e: unknown): e is ApiError {
  return typeof e === 'object' && e !== null
    && 'code' in e && typeof e.code === 'string'
    && 'message' in e && typeof e.message === 'string';
}

function parseCommandError(e: unknown): ApiError {
  if (isApiError(e)) {
    return e;
  }
  if (typeof e !== 'string') {
    return { code: 'UNKNOWN', message: String(e) };
  }
  try {
    const parsed: unknown = JSON.parse(e);
    if (isApiError(parsed)) {
      return parsed;
    }
  } catch {
    // Not JSON: the string is the message
  }
  return { code: 'TAURI_ERROR', message: e };
}
```

### With TanStack Query

`tauriCall` resolves also on failure, so wrap it in `unwrap` (`react-18.md`) in a `queryFn` or `mutationFn`. See `react-query.md` for patterns.

```typescript
const { data } = useQuery({
  queryKey: artifactKeys.detail(id),
  queryFn: () => unwrap(tauriCall<Artifact>('get_artifact', { id })),
});
```

---

## 3. Event System

Tauri events bridge Rust ↔ JS and support multi-window broadcast.

```typescript
import { listen, emit } from '@tauri-apps/api/event';

function useTauriEvent<T>(event: string, handler: (payload: T) => void) {
  useEffect(() => {
    const unlisten = listen<T>(event, (e) => handler(e.payload));
    // Through the promise: also cleans up when the unmount comes before listen() resolves
    return () => { unlisten.then((fn) => fn()); };
  }, [event, handler]);
}

async function broadcastEvent<T>(event: string, payload: T) {
  await emit(event, payload);
}
```

For window-scoped events:

```typescript
import { getCurrentWebviewWindow } from '@tauri-apps/api/webviewWindow';

const appWebview = getCurrentWebviewWindow();
appWebview.emit('route-changed', { url: window.location.href });
```

---

## 4. Window Management

```typescript
import { getCurrentWindow } from '@tauri-apps/api/window';

function useWindowFocus() {
  const [focused, setFocused] = useState(true);

  useEffect(() => {
    const window = getCurrentWindow();
    const unlisten = window.onFocusChanged(({ payload }) => setFocused(payload));
    return () => { unlisten.then((fn) => fn()); };
  }, []);

  return focused;
}
```

Window operations (custom titlebar, multi-window):

```typescript
const appWindow = getCurrentWindow();
await appWindow.setTitle('New Title');
await appWindow.minimize();
await appWindow.toggleMaximize();
await appWindow.close();
await appWindow.center();
```

---

## 5. Backend Persistence (via Commands)

Desktop apps persist to SQLite/filesystem through Rust commands — not `localStorage`.

```typescript
async function loadLayout(): Promise<WorkspaceLayout> {
  const json = await unwrap(tauriCall<string | null>('get_layout'));
  if (json === null) {
    return DEFAULT_LAYOUT; // nothing saved yet
  }
  return WorkspaceLayoutSchema.parse(JSON.parse(json)); // Zod
}

async function saveLayout(layout: WorkspaceLayout): Promise<void> {
  await invoke('save_layout', { layout: JSON.stringify(layout) });
}
```

Let a failed load reach the caller. Falling back to the default without a word hides the error, and the next save overwrites the stored layout.

---

## 6. Prefer / Avoid

| Prefer | Avoid |
|--------|-------|
| `invoke()` for Rust backend calls | `fetch()` to localhost sidecar |
| `listen()`/`emit()` for cross-window IPC | `BroadcastChannel` or `postMessage` |
| `@tauri-apps/plugin-*` for OS features | `@tauri-apps/api/fs` (v1 paths) |
| `getCurrentWebviewWindow()` for window-scoped events | `getCurrentWindow()` for events (wrong API) |
| Rust commands for persistence (SQLite, files) | `localStorage`/`IndexedDB` for important data |
| `LazyStore` from plugin-store for key-value | Rolling custom config file handling |
| `Serialize` error struct with `code` and `message` from Rust commands | `Result<T, String>` |
| `tauriCall` wrapper + TanStack Query | Raw `invoke()` + `useState`/`useEffect` |

## 7. Common Mistakes

### Forgetting unlisten cleanup
```typescript
// BUG: listener accumulates on re-render, events fire multiple times
useEffect(() => {
  listen('update', handler);
}, []);

// FIX: the hook from §3, with a stable handler (useCallback)
useTauriEvent('update', handler);
```

### Using v1 import paths
```typescript
// BUG: module not found at runtime
import { invoke } from '@tauri-apps/api/tauri';
import { readTextFile } from '@tauri-apps/api/fs';

// FIX: v2 paths
import { invoke } from '@tauri-apps/api/core';
import { readTextFile } from '@tauri-apps/plugin-fs';
```

### Missing plugin permission in capabilities
```json
// BUG: "not allowed" error at runtime — plugin registered but not permitted
// FIX: add to src-tauri/capabilities/default.json
{
  "permissions": [
    "core:default",
    "fs:default",
    "dialog:default",
    "shell:default"
  ]
}
```

---

## 8. Rust Side

Checked on 2026-12-24 with tauri 2.13. The v1 names below do not compile in v2 with its stable features:

| v1 | v2 |
|----|-----|
| `SystemTray`, `SystemTrayEvent` | `tauri::tray::{TrayIconBuilder, TrayIconEvent}`, Cargo feature `tray-icon` |
| `CustomMenuItem`, `SystemTrayMenu` | `tauri::menu::{MenuItem, Menu}` |
| `WindowBuilder`, `WindowUrl` | `WebviewWindowBuilder`, `WebviewUrl` |
| `app.get_window(…)` | `app.get_webview_window(…)`, with `use tauri::Manager` |
| `window.emit(…)` without an import | `use tauri::Emitter`; to listen, `use tauri::Listener` |

### Commands

Keep commands thin: convert the input, call the core crate, convert the error.

```rust
#[derive(Debug, Serialize)]
pub struct CommandError {
    code: &'static str,
    message: String,
}

impl From<ArtifactError> for CommandError {
    fn from(e: ArtifactError) -> Self {
        let code = match &e {
            ArtifactError::NotFound(_) => "NOT_FOUND",
            ArtifactError::Git => "GIT_ERROR",
        };
        Self { code, message: e.to_string() }
    }
}

#[tauri::command]
async fn get_artifact(id: String, state: State<'_, AppState>) -> Result<Artifact, CommandError> {
    Ok(state.core.get_artifact(&id).await?)
}
```

- `async` for any I/O. An `async` command that borrows, such as `State<'_, T>`, must return a `Result`.
- `message` reaches the UI: log the source chain in Rust, send only what the user may see.
- A command in `lib.rs` must not be `pub` (E0255). In a module of its own it must be visible to the `generate_handler!` call (E0603).
- List every command in one `generate_handler![…]`; a second `invoke_handler` call replaces the first.

### State

- `.manage(AppState { … })` without an outer `Arc`; Tauri shares it already. Put a `std::sync::Mutex` only around fields that change; a tokio one only when the lock must live across `.await`.
- `State<'_, Wrong>` compiles and fails at runtime. The type must be exactly the one passed to `manage`, such as `Mutex<Config>` and not `Config`.
- `State` cannot move into a spawned task. Move the `AppHandle` and call `app.state::<AppState>()` inside.

### Windows and Tray

- Create windows in an `async` command: in a synchronous command or an event handler it deadlocks on Windows. Look for the window with `get_webview_window(label)` first and focus it when it exists.
- Build the tray in `setup`. Handle window errors there too, not with `unwrap()`:

```rust
let open = MenuItem::with_id(app, "open", "Open", true, None::<&str>)?;
let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
let menu = Menu::with_items(app, &[&open, &quit])?;

let mut tray = TrayIconBuilder::new()
    .menu(&menu)
    .on_menu_event(|app, event| match event.id.as_ref() {
        "open" => {
            // show_main: get_webview_window("main"), then show()? and set_focus()?
            if let Err(e) = show_main(app) {
                tracing::error!(error = %e, "cannot show the main window");
            }
        }
        "quit" => app.exit(0),
        _ => {}
    });
if let Some(icon) = app.default_window_icon() {
    tray = tray.icon(icon.clone());
}
tray.build(app)?;
```
