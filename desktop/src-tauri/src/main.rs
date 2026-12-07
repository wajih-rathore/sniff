// Sniff desktop shell: a launcher window shown and hidden by a global shortcut, a tray icon, reminders as Windows
// notifications, and the child processes it starts and stops (the FastAPI back end and the embedding llama-server).
// The chat model server is not started here: the back end starts it when a model call needs it and stops it when idle.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::collections::HashMap;
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use serde_json::Value;
use tauri::menu::{Menu, MenuItem};
use tauri::tray::TrayIconBuilder;
use tauri::{AppHandle, LogicalSize, Manager, PhysicalPosition, RunEvent, WebviewUrl, WebviewWindow, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_notification::NotificationExt;

mod platform;
use platform::home;

// Alt+Space opens the window menu in Windows and is PowerToys Run's default, so Sniff uses Alt+Shift+Space.
// set_hotkey changes it and saves the new one in data/hotkey.txt.
const SHORTCUT: &str = "Alt+Shift+Space";
// Same port as backend/sniff/desktop.py and frontend/src/api.ts. Not 8000, so a dev back end can run alongside.
const API_PORT: u16 = 8765;
const NOTIFY_DAYS: i64 = 7; // dates this close get a notification, at most once a day per document

#[derive(Default)]
struct Children(Mutex<Vec<(String, Child)>>);

// Set when Quit starts stopping the children, so the watchers below do not start them again.
static QUITTING: AtomicBool = AtomicBool::new(false);

struct Hotkey(Mutex<String>); // the shortcut registered now

// When Windows refuses to hand the focus to the window (it does that to a program that did not get the last key or
// click, for example when a second launch asks the first one to show), the window reports a focus loss right after
// it appears. Focus losses this soon after showing are not clicks elsewhere, so they do not hide it.
static SHOWN_AT: Mutex<Option<Instant>> = Mutex::new(None);

fn log(msg: &str) {
    let dir = home().join("logs");
    let _ = fs::create_dir_all(&dir);
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(dir.join("desktop.log")) {
        let _ = writeln!(f, "{msg}");
    }
}

fn port_open(port: u16) -> bool {
    TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], port)), Duration::from_millis(300)).is_ok()
}

/// GET from the back end with a plain HTTP/1.0 request; one call an hour does not need an HTTP client crate.
fn get(path: &str) -> Option<String> {
    let mut s = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], API_PORT)), Duration::from_secs(2)).ok()?;
    s.set_read_timeout(Some(Duration::from_secs(60))).ok()?;
    write!(s, "GET {path} HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n").ok()?;
    let mut reply = String::new();
    s.read_to_string(&mut reply).ok()?;
    let (head, body) = reply.split_once("\r\n\r\n")?;
    (head.split(' ').nth(1) == Some("200")).then(|| body.to_string())
}

/// Start `exe` with its output in logs/<name>.log, and keep the handle so Quit can stop it.
fn spawn(app: &AppHandle, name: &str, exe: &Path, args: &[String]) {
    let mut cmd = Command::new(exe);
    cmd.args(args).env("SNIFF_HOME", home()).stdin(Stdio::null());
    platform::prepare(&mut cmd);
    if let Ok(out) = File::create(home().join("logs").join(format!("{name}.log"))) {
        if let Ok(err) = out.try_clone() {
            cmd.stderr(err);
        }
        cmd.stdout(out);
    }
    match cmd.spawn() {
        Ok(mut child) => {
            let adopted = platform::adopt(&child);
            log(&format!("started {name} (pid {}, ends with Sniff: {adopted})", child.id()));
            let state = app.state::<Children>();
            let mut kids = state.0.lock().unwrap();
            if QUITTING.load(Ordering::Relaxed) {
                platform::stop(&mut child); // Quit already took its list, so nobody else would stop this one
            } else {
                kids.push((name.to_string(), child));
            }
        }
        Err(e) => log(&format!("could not start {name}: {e}")),
    }
}

const MAX_RESTARTS: usize = 3; // in RESTART_WINDOW; a service that keeps dying is broken, not unlucky
const RESTART_WINDOW: Duration = Duration::from_secs(300);

/// Start `exe`, and start it again if it exits while Sniff runs (not on Quit), at most MAX_RESTARTS times in
/// RESTART_WINDOW, with a longer wait each time. Each restart is logged with the exit status.
fn keep_running(app: &AppHandle, name: &str, exe: &Path, args: &[String]) {
    spawn(app, name, exe, args);
    let (app, name, exe, args) = (app.clone(), name.to_string(), exe.to_path_buf(), args.to_vec());
    std::thread::spawn(move || {
        let mut restarts: Vec<Instant> = Vec::new();
        loop {
            std::thread::sleep(Duration::from_secs(2));
            if QUITTING.load(Ordering::Relaxed) {
                return;
            }
            let exited = {
                let state = app.state::<Children>();
                let mut kids = state.0.lock().unwrap();
                match kids.iter_mut().position(|(n, _)| *n == name) {
                    Some(i) => match kids[i].1.try_wait() {
                        Ok(Some(status)) => {
                            kids.remove(i);
                            Some(status.to_string())
                        }
                        _ => None,
                    },
                    None => Some("it never started".to_string()), // spawn failed
                }
            };
            let Some(status) = exited else { continue };
            restarts.retain(|t| t.elapsed() < RESTART_WINDOW);
            if restarts.len() >= MAX_RESTARTS {
                log(&format!("{name} exited ({status}); giving up after {MAX_RESTARTS} restarts in {} minutes", RESTART_WINDOW.as_secs() / 60));
                return;
            }
            let wait = 2 * (restarts.len() as u64 + 1);
            log(&format!("{name} exited ({status}); restarting in {wait}s"));
            std::thread::sleep(Duration::from_secs(wait));
            if QUITTING.load(Ordering::Relaxed) {
                return;
            }
            restarts.push(Instant::now());
            // keep what it printed before it died: spawn starts a fresh log file
            let log_file = home().join("logs").join(format!("{name}.log"));
            let _ = fs::rename(&log_file, log_file.with_file_name(format!("{name}.previous.log")));
            spawn(&app, &name, &exe, &args);
        }
    });
}

/// Reuse a model server that already answers on its port. Otherwise start the bundled llama-server, with the
/// flags scripts/dev.ps1 uses, as soon as its model file is on disk (on first run the download screen puts it there).
/// Only the small embedding server runs all the time; the back end owns the chat server (backend/sniff/ai/server.py).
fn model_servers(app: AppHandle, llama: PathBuf) {
    let models = home().join("models");
    let servers = [("embed-server", 8081u16, "all-minilm-l6-v2.gguf", "--embedding -c 2048 -b 2048 -ub 2048")];
    let mut waiting = [true];
    while waiting.contains(&true) {
        for (i, (name, port, model, flags)) in servers.iter().enumerate() {
            if !waiting[i] {
                continue;
            }
            let file = models.join(model);
            if port_open(*port) {
                log(&format!("{name}: reusing the server on port {port}"));
            } else if file.exists() {
                let mut args: Vec<String> = ["-m", file.to_str().unwrap(), "--port", &port.to_string()].map(String::from).into();
                args.extend(flags.split(' ').map(String::from));
                keep_running(&app, name, &llama, &args);
            } else {
                continue;
            }
            waiting[i] = false;
        }
        std::thread::sleep(Duration::from_secs(2));
    }
}

/// Every hour, ask the back end for dates in the next NOTIFY_DAYS days and show a Windows notification for each,
/// at most once a day per document (remembered in data/notified.json).
fn reminders(app: AppHandle) {
    let file = home().join("data").join("notified.json");
    loop {
        let Some(items) = get(&format!("/upcoming?days={NOTIFY_DAYS}")).and_then(|b| serde_json::from_str::<Vec<Value>>(&b).ok())
        else {
            std::thread::sleep(Duration::from_secs(30)); // the back end is still starting
            continue;
        };
        // shortcut: days are counted in UTC, so "once a day" turns over at 5 am in Pakistan; fine for reminders
        let today = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_secs() / 86_400;
        let mut sent: HashMap<String, u64> = fs::read_to_string(&file).ok().and_then(|s| serde_json::from_str(&s).ok()).unwrap_or_default();
        for it in &items {
            let (Some(path), Some(days)) = (it["path"].as_str(), it["days_left"].as_i64()) else { continue };
            if days < 0 || sent.get(path) == Some(&today) {
                continue;
            }
            let what = match it["fact"]["field"].as_str().unwrap_or("date") {
                "expiry_date" => "Expires".to_string(),
                "due_date" => "Payment due".to_string(),
                "warranty_until" => "Warranty ends".to_string(),
                other => other.replace('_', " "),
            };
            let when = match days {
                0 => "today".to_string(),
                1 => "tomorrow".to_string(),
                n => format!("in {n} days"),
            };
            let shown = app.notification().builder().title(it["document"].as_str().unwrap_or("Sniff"))
                .body(format!("{what} {when} ({})", it["fact"]["value"].as_str().unwrap_or(""))).show();
            log(&format!("notification for {path}: {what} {when} ({shown:?})"));
            sent.insert(path.to_string(), today);
        }
        let _ = fs::write(&file, serde_json::to_string(&sent).unwrap_or_default());
        std::thread::sleep(Duration::from_secs(3600));
    }
}

/// The launcher on the monitor it is on, in logical pixels: width min(880, 92%) and height cap min(540, 80%) of the
/// work area (the screen without the taskbar). The frontend uses the same cap (screen.availHeight).
fn limits(w: &WebviewWindow) -> Option<(tauri::Monitor, f64, f64)> {
    let m = w.current_monitor().ok().flatten().or_else(|| w.primary_monitor().ok().flatten())?;
    let (s, wa) = (m.scale_factor(), *m.work_area());
    let width = (wa.size.width as f64 / s * 0.92).floor().min(880.0);
    let max_h = (wa.size.height as f64 / s * 0.8).floor().min(540.0);
    Some((m, width, max_h))
}

/// Size the window to its content (never past the cap) and centre it in the work area, its top where a window of the
/// full cap would have its middle a third of the way down; so it grows downwards and never leaves the work area.
fn place(w: &WebviewWindow, height: Option<f64>) {
    let Some((m, width, max_h)) = limits(w) else { return };
    let (s, wa) = (m.scale_factor(), *m.work_area());
    let h = height.unwrap_or_else(|| w.inner_size().map(|p| p.height as f64 / s).unwrap_or(max_h)).clamp(60.0, max_h);
    let _ = w.set_size(LogicalSize::new(width, h));
    let x = wa.position.x + ((wa.size.width as f64 - width * s) / 2.0).round() as i32;
    let y = wa.position.y + ((wa.size.height as f64 - max_h * s) / 3.0).round() as i32;
    let _ = w.set_position(PhysicalPosition::new(x, y));
}

/// The frontend reports its content height after every change; the window follows it.
#[tauri::command]
fn fit_window(window: WebviewWindow, height: f64) {
    if window.label() != "main" {
        return; // only the launcher follows its content height
    }
    place(&window, Some(height));
}

static BACKDROP: AtomicBool = AtomicBool::new(false); // platform::backdrop(): the window has a see-through backdrop
static PICKING: AtomicBool = AtomicBool::new(false); // the folder picker is open: the launcher stays up behind it

/// "see-through", or "solid" when there is no see-through backdrop (Linux) or Windows transparency effects are off
/// (Settings, Personalization, Colors); the frontend then paints an opaque background.
#[tauri::command]
fn backdrop() -> String {
    let mut reg = Command::new("reg"); // only on Windows; elsewhere it does not start and nothing is switched off
    reg.args(["query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "/v", "EnableTransparency"]);
    platform::prepare(&mut reg);
    let off = reg.output().is_ok_and(|o| String::from_utf8_lossy(&o.stdout).contains("0x0"));
    if BACKDROP.load(Ordering::Relaxed) && !off { "see-through" } else { "solid" }.to_string()
}

fn show(w: &WebviewWindow) {
    *SHOWN_AT.lock().unwrap() = Some(Instant::now());
    place(w, None);
    let _ = w.show();
    let _ = w.unminimize();
    let _ = w.set_focus();
}

fn register(app: &AppHandle, hotkey: &str) -> Result<(), String> {
    app.global_shortcut()
        .on_shortcut(hotkey, |app, _, e| {
            if e.state == ShortcutState::Pressed {
                toggle(app);
            }
        })
        .map_err(|e| e.to_string())?;
    *app.state::<Hotkey>().0.lock().unwrap() = hotkey.to_string();
    if let Some(tray) = app.tray_by_id("main") {
        let _ = tray.set_tooltip(Some(format!("Sniff ({hotkey})")));
    }
    Ok(())
}

fn toggle(app: &AppHandle) {
    let Some(w) = app.get_webview_window("main") else { return };
    let (visible, focused) = (w.is_visible().unwrap_or(false), w.is_focused().unwrap_or(false));
    log(&format!("hotkey: visible={visible} focused={focused}"));
    if visible && focused {
        let _ = w.hide();
    } else {
        show(&w);
    }
}

/// Open a file in its default app, at the page where the platform allows it (platform::open).
#[tauri::command]
fn open_file(path: String, page: Option<u32>) -> Result<(), String> {
    let file = Path::new(&path);
    if !file.is_file() {
        return Err(format!("File not found: {path}"));
    }
    platform::open(file, page)
}

/// The system's folder picker, for Add folder; None when the person cancels. Async, so it runs off the main thread,
/// as the blocking picker must.
#[tauri::command]
async fn pick_folder(app: AppHandle) -> Option<String> {
    PICKING.store(true, Ordering::Relaxed);
    let picked = app.dialog().file().set_title("Choose a folder for Sniff to read").blocking_pick_folder();
    PICKING.store(false, Ordering::Relaxed);
    picked.and_then(|p| p.into_path().ok()).map(|p| p.display().to_string())
}

/// Show the file selected in the file manager.
#[tauri::command]
fn reveal(path: String) -> Result<(), String> {
    platform::reveal(Path::new(&path))
}

/// Use another global shortcut, such as "Ctrl+Alt+K". If it cannot be registered, the old one stays.
#[tauri::command]
fn set_hotkey(app: AppHandle, hotkey: String) -> Result<(), String> {
    let old = app.state::<Hotkey>().0.lock().unwrap().clone();
    app.global_shortcut().unregister_all().map_err(|e| e.to_string())?;
    if let Err(e) = register(&app, &hotkey) {
        let _ = register(&app, &old);
        return Err(format!("Could not use {hotkey}: {e}"));
    }
    let data = home().join("data");
    let _ = fs::create_dir_all(&data);
    fs::write(data.join("hotkey.txt"), &hotkey).map_err(|e| e.to_string())
}

/// Save an .ics reminder from the back end (a path such as /reminders/ics?fact_id=3, or the full URL) to a temp
/// file and open it in the default calendar app.
#[tauri::command]
fn open_ics(url: String) -> Result<(), String> {
    let base = tauri::Url::parse(&format!("http://127.0.0.1:{API_PORT}/")).unwrap();
    let url = base.join(&url).map_err(|e| e.to_string())?;
    if url.origin() != base.origin() {
        return Err("Only .ics files from the Sniff back end can be opened".into());
    }
    let path = format!("{}{}", url.path(), url.query().map(|q| format!("?{q}")).unwrap_or_default());
    let ics = get(&path).ok_or_else(|| format!("Could not get {path} from the back end"))?;
    let millis = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_millis();
    let file = std::env::temp_dir().join(format!("sniff-reminder-{millis}.ics"));
    fs::write(&file, ics).map_err(|e| e.to_string())?;
    platform::open(&file, None)
}

/// Open Google Calendar's own new-event page, filled in, in the default browser; the person checks it and clicks Save
/// there. No Google sign-in inside Sniff and no API key. Only Google Calendar event links are opened.
#[tauri::command]
fn open_google_calendar(url: String) -> Result<(), String> {
    if !url.starts_with("https://calendar.google.com/calendar/render?") {
        return Err("Only Google Calendar event links can be opened".into());
    }
    platform::open(Path::new(&url), None)
}

/// The shortcut in use, so the settings show the saved one after a restart.
#[tauri::command]
fn get_hotkey(app: AppHandle) -> String {
    app.state::<Hotkey>().0.lock().unwrap().clone()
}

/// The normal "Inside Sniff" window (same front end, #inside); shown again if it is already open.
#[tauri::command]
async fn open_inside(app: AppHandle) -> Result<(), String> {
    show_inside(&app) // async: building a window in a sync command can deadlock on Windows
}

fn show_inside(app: &AppHandle) -> Result<(), String> {
    if let Some(w) = app.get_webview_window("inside") {
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(());
    }
    WebviewWindowBuilder::new(app, "inside", WebviewUrl::App("index.html#inside".into()))
        .title("Inside Sniff")
        .inner_size(1100.0, 760.0)
        .min_inner_size(800.0, 560.0)
        .build()
        .map(|_| ())
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn hide_window(window: WebviewWindow) {
    let _ = window.hide();
}

/// Start at sign-in, in the tray (--hidden).
#[tauri::command]
fn set_autostart(app: AppHandle, enabled: bool) -> Result<(), String> {
    platform::set_autostart(&app, enabled)
}

#[tauri::command]
fn autostart_enabled(app: AppHandle) -> bool {
    platform::autostart_enabled(&app)
}

/// Why the global shortcut may not work here (a Wayland session), for Settings; None when it should.
#[tauri::command]
fn hotkey_note() -> Option<String> {
    platform::hotkey_note()
}

fn main() {
    platform::plugins(tauri::Builder::default())
        // Opening Sniff again (say from the Start menu while it sits in the tray) shows the running one instead.
        // `sniff --toggle` shows or hides it, for a system shortcut where the global one cannot work (Wayland).
        .plugin(tauri_plugin_single_instance::init(|app, args, _| {
            if args.iter().any(|a| a == "--toggle") {
                toggle(app);
            } else if let Some(w) = app.get_webview_window("main") {
                show(&w);
            }
        }))
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_dialog::init())
        .manage(Children::default())
        .manage(Hotkey(Mutex::new(SHORTCUT.to_string())))
        .invoke_handler(tauri::generate_handler![open_file, reveal, hide_window, set_autostart, autostart_enabled, set_hotkey, get_hotkey, open_ics, open_google_calendar, hotkey_note, fit_window, backdrop, pick_folder, open_inside])
        .setup(|app| {
            let _ = fs::create_dir_all(home().join("logs"));
            let open = MenuItem::with_id(app, "open", "Open", true, None::<&str>)?;
            let inside = MenuItem::with_id(app, "inside", "Inside Sniff", true, None::<&str>)?;
            let settings = MenuItem::with_id(app, "settings", "Settings", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            TrayIconBuilder::with_id("main")
                .icon(app.default_window_icon().unwrap().clone())
                .tooltip(format!("Sniff ({SHORTCUT})"))
                .menu(&Menu::with_items(app, &[&open, &inside, &settings, &quit])?)
                .on_menu_event(|app, e| {
                    let Some(w) = app.get_webview_window("main") else { return };
                    match e.id.as_ref() {
                        "open" => show(&w),
                        "inside" => {
                            let _ = show_inside(app);
                        }
                        "settings" => {
                            show(&w);
                            let _ = w.eval("window.dispatchEvent(new CustomEvent('sniff:go', { detail: 'settings' }))");
                        }
                        "quit" => app.exit(0),
                        _ => {}
                    }
                })
                .build(app)?;

            // another program may hold the shortcut; then the default is tried, and the tray icon still opens the window
            let saved = fs::read_to_string(home().join("data").join("hotkey.txt")).map(|s| s.trim().to_string());
            let hotkey = saved.unwrap_or_else(|_| SHORTCUT.to_string());
            match register(app.handle(), &hotkey).or_else(|e| {
                log(&format!("could not register {hotkey}: {e}"));
                register(app.handle(), SHORTCUT)
            }) {
                Ok(()) => log(&format!("shortcut {} registered", app.state::<Hotkey>().0.lock().unwrap())),
                Err(e) => log(&format!("could not register {SHORTCUT}: {e}")),
            }

            // In `tauri dev` the resource folder has no back end or llama-server: run them by hand (scripts/dev.ps1).
            let res = app.path().resource_dir()?;
            let backend = res.join("backend").join(format!("sniff-backend{}", std::env::consts::EXE_SUFFIX));
            if port_open(API_PORT) {
                log(&format!("backend: port {API_PORT} is already in use, reusing it"));
            } else if backend.exists() {
                keep_running(app.handle(), "backend", &backend, &[]);
            }
            let llama = res.join("llama").join(format!("llama-server{}", std::env::consts::EXE_SUFFIX));
            if llama.exists() {
                let handle = app.handle().clone();
                std::thread::spawn(move || model_servers(handle, llama));
            }
            let handle = app.handle().clone();
            std::thread::spawn(move || reminders(handle));

            if let Some(w) = app.get_webview_window("main") {
                BACKDROP.store(platform::backdrop(&w), Ordering::Relaxed);
                // started at sign-in (--hidden): stay in the tray until the shortcut is pressed
                if !std::env::args().any(|a| a == "--hidden") {
                    show(&w);
                }
            }
            Ok(())
        })
        .on_window_event(|w, e| match e {
            _ if w.label() != "main" => {} // Inside Sniff is an ordinary window: it closes and loses focus like one
            WindowEvent::CloseRequested { api, .. } => {
                api.prevent_close(); // closing hides to the tray; Quit in the tray menu ends the app
                let _ = w.hide();
            }
            WindowEvent::Focused(false) => {
                let just_shown = SHOWN_AT.lock().unwrap().is_some_and(|t| t.elapsed() < Duration::from_millis(800));
                if !just_shown && !PICKING.load(Ordering::Relaxed) {
                    let _ = w.hide(); // a launcher goes away when you click elsewhere
                }
            }
            _ => {}
        })
        .build(tauri::generate_context!())
        .expect("could not start Sniff")
        .run(|app, e| {
            if let RunEvent::Exit = e {
                QUITTING.store(true, Ordering::Relaxed);
                for (_, mut child) in app.state::<Children>().0.lock().unwrap().drain(..) {
                    platform::stop(&mut child);
                }
                log("quit: child processes stopped");
            }
        });
}
