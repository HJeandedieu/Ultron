use std::io::{self, Write};
use tauri::Manager;

fn theme_path(app: &tauri::AppHandle) -> Result<std::path::PathBuf, String> {
    // Respect the same per-process profile used by the bundled backend and tests.
    #[cfg(windows)]
    if let Some(directory) = std::env::var_os("APPDATA").filter(|value| !value.is_empty()) {
        return Ok(std::path::PathBuf::from(directory).join(app.config().identifier.as_str()).join("theme.txt"));
    }
    app.path().app_config_dir().map(|path| path.join("theme.txt")).map_err(|error| error.to_string())
}

#[tauri::command]
pub fn read_theme(app: tauri::AppHandle) -> Result<Option<String>, String> {
    match std::fs::read_to_string(theme_path(&app)?) {
        Ok(value) if value == "light" || value == "dark" => Ok(Some(value)),
        Ok(_) => Err("Saved theme is invalid".into()),
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(error.to_string()),
    }
}

#[tauri::command]
pub fn save_theme(app: tauri::AppHandle, theme: String) -> Result<(), String> {
    if theme != "light" && theme != "dark" {
        return Err("Invalid theme".into());
    }
    let path = theme_path(&app)?;
    std::fs::create_dir_all(path.parent().ok_or("Missing settings directory")?).map_err(|error| error.to_string())?;
    let mut file = std::fs::File::create(path).map_err(|error| error.to_string())?;
    file.write_all(theme.as_bytes()).and_then(|()| file.sync_all()).map_err(|error| error.to_string())
}
