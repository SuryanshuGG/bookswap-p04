// BookSwap for Windows: opens the live BookSwap app in its own window.
// Cookies are saved between launches, so students stay signed in.
const { app, BrowserWindow, shell } = require("electron");
const path = require("path");

const APP_URL = "https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/";
const inApp = (url) => {
  try {
    const host = new URL(url).hostname;
    return host.endsWith("streamlit.app") || host.endsWith("streamlit.io");
  } catch (e) {
    return false;
  }
};

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 380,
    title: "BookSwap",
    icon: path.join(__dirname, "icon.png"),
    autoHideMenuBar: true,
    backgroundColor: "#EEF1F5",
    webPreferences: { contextIsolation: true, sandbox: true }
  });

  // Outside links (email, GitHub) open in the normal browser
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (!inApp(url)) {
      shell.openExternal(url);
      return { action: "deny" };
    }
    return { action: "allow" };
  });
  win.webContents.on("will-navigate", (event, url) => {
    if (!inApp(url)) {
      event.preventDefault();
      shell.openExternal(url);
    }
  });
  win.on("page-title-updated", (event) => event.preventDefault());
  win.loadURL(APP_URL);
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
