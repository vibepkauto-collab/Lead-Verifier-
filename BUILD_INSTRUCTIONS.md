# Lead Verifier — Build Instructions (Windows)

This folder turns your Lead Verifier app into a single double-clickable
`LeadVerifier.exe`. Because Windows executables must be built **on Windows**,
there's one one-time build step before you get the final .exe — after that,
the .exe itself is fully one-click for you or anyone else.

## What you need

- A Windows computer
- Python 3.12 installed — get it from https://python.org/downloads
  - ⚠️ During install, **check the box "Add python.exe to PATH"** — this is
    easy to miss and the build script will fail without it.

## Build steps (one time)

1. Copy this whole folder onto the Windows machine.
2. Double-click **`BUILD_ON_WINDOWS.bat`**.
3. Wait — it will download dependencies and build the exe. This usually
   takes 3–8 minutes depending on your internet connection.
4. When it finishes, you'll find **`dist\LeadVerifier.exe`**.

That's the final file. Copy `LeadVerifier.exe` anywhere — your Desktop, a
USB drive, another computer — and double-click it to run the app. No
Python needs to be installed on machines that just *run* the .exe, only
on the one used to *build* it.

## What happens when you double-click LeadVerifier.exe

1. A console window opens and starts a local server.
2. Your default browser automatically opens to the Lead Verifier interface.
3. Upload your leads CSV, click **Start Processing**, and download results
   as before.
4. To close the app, just close the console window.

## Notes

- First launch may take a few seconds longer than later launches.
- Windows Defender / SmartScreen may show a warning the first time you run
  an .exe from an unrecognized publisher (this is normal for any
  unsigned, independently-built executable, not specific to this app) —
  click "More info" → "Run anyway."
- The app still uses the free Nominatim/Photon geocoding services over the
  internet, so the machine running the .exe needs an internet connection.
- If you ever update the Python source code, just re-run
  `BUILD_ON_WINDOWS.bat` to produce a fresh .exe.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Python was not found" | Reinstall Python and check "Add to PATH" during setup |
| Build fails installing a package | Check your internet connection, then rerun the .bat |
| .exe opens then closes immediately | Run it from Command Prompt instead (`dist\LeadVerifier.exe`) to see the error message |
| Browser doesn't open automatically | Manually go to the address shown in the console window (e.g. `http://localhost:8501`) |
