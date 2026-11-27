import { app, BrowserWindow, dialog } from "electron";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawn } from "node:child_process";
import fs from "node:fs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
let backendProcess;

function startBackend() {
  const exe = app.isPackaged
    ? path.join(process.resourcesPath, "backend", "backend.exe")
    : path.resolve(__dirname, "../backend/dist/backend.exe");
  if (fs.existsSync(exe)) {
    backendProcess = spawn(exe, [], { windowsHide: true, stdio: "ignore" });
  } else if (!app.isPackaged) {
    const python = process.platform === "win32" ? "py" : "python3";
    backendProcess = spawn(python, ["-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", "8765"], {
      cwd: path.resolve(__dirname, ".."), windowsHide: true, stdio: "ignore"
    });
  }
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1440, height: 920, minWidth: 1100, minHeight: 700,
    backgroundColor: "#0b1220",
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false }
  });
  if (app.isPackaged) win.loadFile(path.join(__dirname, "dist", "index.html"));
  else win.loadURL("http://127.0.0.1:5173");
}

app.whenReady().then(() => {
  startBackend();
  setTimeout(createWindow, 1200);
});
app.on("before-quit", () => { if (backendProcess && !backendProcess.killed) backendProcess.kill(); });
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
