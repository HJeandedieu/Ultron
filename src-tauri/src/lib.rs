use serde::Serialize;
use std::io;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::{Duration, Instant};
use tauri::{Manager, State};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};
use uuid::Uuid;

mod backend_lifecycle;

#[cfg(windows)]
use std::os::windows::process::CommandExt;

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct BackendConnection {
    base_url: String,
    session_token: String,
}

#[tauri::command]
fn get_backend_connection(connection: State<'_, BackendConnection>) -> BackendConnection {
    connection.inner().clone()
}

struct BackendProcess(Mutex<Option<Child>>);

#[derive(Default)]
struct ShutdownState {
    requested: AtomicBool,
    finished: AtomicBool,
}

#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! You've been greeted from Rust!", name)
}

fn start_backend(app: &tauri::AppHandle, session_token: &str) -> io::Result<Child> {
    let backend_directory = if cfg!(debug_assertions) {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .expect("src-tauri must have a parent directory")
            .join("backend")
            .join("dist")
            .join("ultron-backend")
    } else {
        app.path()
            .resource_dir()
            .map_err(io::Error::other)?
            .join("backend")
    };

    let executable = backend_directory.join("ultron-backend.exe");

    if !executable.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            format!(
                "Packaged backend missing: {}. Build the Python bundle first.",
                executable.display()
            ),
        ));
    }

    let mut command = Command::new(&executable);

    command
        .current_dir(&backend_directory)
        .env("ULTRON_SESSION_TOKEN", session_token)
        .env("ULTRON_HOST", "127.0.0.1")
        .env("ULTRON_PORT", "8765")
        .env("PYTHONUNBUFFERED", "1")
        .stdin(Stdio::null())
        .stdout(Stdio::inherit())
        .stderr(Stdio::inherit());

    #[cfg(windows)]
    command.creation_flags(0x08000000);

    command.spawn()
}

fn wait_for_backend(
    child: &mut Child,
    base_url: &str,
    session_token: &str,
    shutdown: &ShutdownState,
) -> io::Result<()> {
    let client = reqwest::blocking::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .timeout(Duration::from_secs(2))
        .build()
        .map_err(io::Error::other)?;

    let deadline = Instant::now() + Duration::from_secs(30);
    let health_url = format!("{base_url}/api/health");

    loop {
        if shutdown.requested.load(Ordering::SeqCst) {
            return Err(io::Error::new(
                io::ErrorKind::Interrupted,
                "Backend startup cancelled because Ultron is closing",
            ));
        }

        if let Some(status) = child.try_wait()? {
            return Err(io::Error::other(format!(
                "Backend exited before becoming ready: {status}"
            )));
        }

        if Instant::now() >= deadline {
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "Backend did not become ready within 30 seconds",
            ));
        }

        let response = client
            .get(&health_url)
            .header("X-Ultron-Token", session_token)
            .send();

        match response {
            Ok(response) => {
                if response.status() == reqwest::StatusCode::UNAUTHORIZED {
                    return Err(io::Error::other(
                        "Backend rejected the generated session token",
                    ));
                }

                if response.status() != reqwest::StatusCode::OK {
                    return Err(io::Error::other(format!(
                        "Backend health returned HTTP {}",
                        response.status()
                    )));
                }

                let health: serde_json::Value = response.json().map_err(io::Error::other)?;

                if health["status"] != "ok" || health["api_version"] != "v1" {
                    return Err(io::Error::other(
                        "Backend returned an unexpected health response",
                    ));
                }

                if let Some(status) = child.try_wait()? {
                    return Err(io::Error::other(format!(
                        "Backend exited during readiness checking: {status}"
                    )));
                }

                return Ok(());
            }
            Err(error) if error.is_connect() || error.is_timeout() => {
                // Python may still be starting or running migrations.
            }
            Err(error) => {
                return Err(io::Error::other(error));
            }
        }

        thread::sleep(Duration::from_millis(200));
    }
}

#[tauri::command]
async fn restart_backend(app: tauri::AppHandle) -> Result<(), String> {
    tauri::async_runtime::spawn_blocking(move || {
        let connection = app.state::<BackendConnection>();
        let process = app.state::<BackendProcess>();
        let shutdown = app.state::<ShutdownState>();

        if shutdown.requested.load(Ordering::SeqCst) {
            return Err("Ultron is closing".to_string());
        }

        let mut guard = process
            .0
            .lock()
            .map_err(|_| "Backend process lock is unavailable".to_string())?;

        if shutdown.requested.load(Ordering::SeqCst) {
            return Err("Ultron is closing".to_string());
        }

        // Do not start a second backend if the existing child is alive.
        if let Some(child) = guard.as_mut() {
            match child.try_wait().map_err(|error| error.to_string())? {
                None => return Ok(()),
                Some(_) => {}
            }
        }

        *guard = None;

        backend_lifecycle::check_backend_port().map_err(|error| error.to_string())?;

        let mut child =
            start_backend(&app, &connection.session_token).map_err(|error| error.to_string())?;

        if let Err(error) = wait_for_backend(
            &mut child,
            &connection.base_url,
            &connection.session_token,
            shutdown.inner(),
        ) {
            // Retain ownership if cleanup fails, so shutdown can retry.
            *guard = Some(child);

            if let Some(failed_child) = guard.as_mut() {
                match failed_child.try_wait() {
                    Ok(Some(_)) => {
                        *guard = None;
                    }
                    _ => {
                        if failed_child.kill().is_ok() {
                            if wait_for_exit(failed_child, Duration::from_secs(2)).is_ok() {
                                *guard = None;
                            }
                        }
                    }
                }
            }

            return Err(error.to_string());
        }

        *guard = Some(child);
        Ok(())
    })
    .await
    .map_err(|error| error.to_string())?
}

fn shutdown_backend(child: &mut Child, connection: &BackendConnection) -> io::Result<()> {
    if child.try_wait()?.is_some() {
        return Ok(());
    }

    let deadline = Instant::now() + Duration::from_secs(5);

    let shutdown_request = (|| -> Result<(), reqwest::Error> {
        let client = reqwest::blocking::Client::builder()
            .no_proxy()
            .redirect(reqwest::redirect::Policy::none())
            .timeout(Duration::from_secs(1))
            .build()?;

        client
            .post(format!("{}/api/internal/shutdown", connection.base_url))
            .header("X-Ultron-Token", &connection.session_token)
            .send()?
            .error_for_status()?;
        Ok(())
    })();

    if let Err(error) = shutdown_request {
        eprintln!("Could not request graceful backend shutdown: {error}");
    }

    loop {
        if child.try_wait()?.is_some() {
            return Ok(());
        }

        if Instant::now() >= deadline {
            break;
        }

        thread::sleep(Duration::from_millis(50));
    }

    eprintln!("Backend exceeded the shutdown deadline; terminating owned child");

    if let Err(error) = child.kill() {
        if child.try_wait()?.is_none() {
            return Err(error);
        }
    }

    wait_for_exit(child, Duration::from_secs(2))
}

fn wait_for_exit(child: &mut Child, timeout: Duration) -> io::Result<()> {
    let deadline = Instant::now() + timeout;
    loop {
        if child.try_wait()?.is_some() {
            return Ok(());
        }
        if Instant::now() >= deadline {
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "Backend did not exit after termination",
            ));
        }
        thread::sleep(Duration::from_millis(50));
    }
}

fn begin_shutdown(app: tauri::AppHandle) {
    if app
        .state::<ShutdownState>()
        .requested
        .swap(true, Ordering::SeqCst)
    {
        return;
    }

    thread::spawn(move || {
        let connection = app.state::<BackendConnection>();
        let process = app.state::<BackendProcess>();
        let child = {
            let mut guard = match process.0.lock() {
                Ok(guard) => guard,
                Err(poisoned) => poisoned.into_inner(),
            };
            guard.take()
        };

        if let Some(mut child) = child {
            if let Err(error) = shutdown_backend(&mut child, connection.inner()) {
                eprintln!("Backend shutdown failed: {error}");
            }
        }

        app.state::<ShutdownState>()
            .finished
            .store(true, Ordering::SeqCst);
        app.exit(0);
    });
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    backend_lifecycle::protect_child_processes()
        .expect("Could not enable Windows child-process cleanup");

    let session_token = format!("{}{}", Uuid::new_v4().simple(), Uuid::new_v4().simple(),);

    let app = tauri::Builder::default()
        .manage(BackendConnection {
            base_url: "http://127.0.0.1:8765".to_string(),
            session_token,
        })
        .manage(BackendProcess(Mutex::new(None)))
        .manage(ShutdownState::default())
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if let Some(window) = app.get_webview_window("dashboard") {
                if let Err(error) = window.show() {
                    eprintln!("Could not show Control Center: {error}");
                }

                if let Err(error) = window.unminimize() {
                    eprintln!("Could not restore Control Center: {error}");
                }

                if let Err(error) = window.set_focus() {
                    eprintln!("Could not focus Control Center: {error}");
                }
            }
        }))
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, shortcut, event| {
                    let hud_shortcut =
                        Shortcut::new(Some(Modifiers::CONTROL | Modifiers::SHIFT), Code::Space);

                    if shortcut != &hud_shortcut || event.state() != ShortcutState::Pressed {
                        return;
                    }

                    let Some(hud) = app.get_webview_window("hud") else {
                        eprintln!("Cannot open HUD: window 'hud' was not found");
                        return;
                    };

                    match hud.is_visible() {
                        Ok(true) => {
                            if let Err(error) = hud.hide() {
                                eprintln!("Could not hide HUD: {error}");
                            }

                            return;
                        }
                        Ok(false) => {}
                        Err(error) => {
                            eprintln!("Could not inspect HUD visibility: {error}");
                            return;
                        }
                    }

                    let placement = (|| -> tauri::Result<()> {
                        let pointer = hud.cursor_position()?;

                        let monitor = match hud.monitor_from_point(pointer.x, pointer.y)? {
                            Some(monitor) => Some(monitor),
                            None => hud.primary_monitor()?,
                        };

                        if let Some(monitor) = monitor {
                            hud.set_size(*monitor.size())?;
                            hud.set_position(*monitor.position())?;
                        }

                        Ok(())
                    })();

                    if let Err(error) = placement {
                        eprintln!("Could not position HUD: {error}");
                        return;
                    }

                    if let Err(error) = hud.show() {
                        eprintln!("Could not show HUD: {error}");
                        return;
                    }

                    if let Err(error) = hud.unminimize() {
                        eprintln!("Could not restore HUD: {error}");
                        return;
                    }

                    if let Err(error) = hud.set_focus() {
                        eprintln!("Could not focus HUD: {error}");
                    }
                })
                .build(),
        )
        .plugin(tauri_plugin_opener::init())
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                match window.label() {
                    "hud" => {
                        api.prevent_close();

                        if let Err(error) = window.hide() {
                            eprintln!("Could not hide HUD: {error}");
                        }
                    }
                    "dashboard" => {
                        api.prevent_close();
                        begin_shutdown(window.app_handle().clone());
                    }
                    _ => {}
                }
            }
        })
        .setup(|app| {
            let hud_shortcut =
                Shortcut::new(Some(Modifiers::CONTROL | Modifiers::SHIFT), Code::Space);

            app.global_shortcut()
                .register(hud_shortcut)
                .map_err(|error| {
                    io::Error::other(format!(
                        "Could not register Ctrl+Shift+Space. \
                        Another application may already use it: {error}"
                    ))
                })?;

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            greet,
            get_backend_connection,
            restart_backend
        ])
        .build(tauri::generate_context!())
        .expect("error while building Ultron");

    app.run(|app_handle, event| {
        if let tauri::RunEvent::ExitRequested { api, .. } = event {
            if !app_handle
                .state::<ShutdownState>()
                .finished
                .load(Ordering::SeqCst)
            {
                api.prevent_exit();
                begin_shutdown(app_handle.clone());
            }
        }
    });
}
