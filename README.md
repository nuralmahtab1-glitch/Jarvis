<p align="center">
  <img src="assets/banner.png" alt="Jarvis" width="100%">
</p>

# Jarvis

**Think it. Say it. Done.**

A voice-controlled AI desktop assistant for Windows. Talk to it and it opens apps, searches the web, controls your
browser, manages files, sets reminders, looks at your screen and more, on a glowing HUD. Powered by Google Gemini.

Made by **Nur Al Mahtab**.

## Download

1. Go to the **[Releases](../../releases/latest)** page and download **`JarvisLiveSetup.exe`**.
2. Run it (Windows may say "unknown publisher" because the installer is not code-signed: click *More info* then *Run anyway*).
3. Open **Jarvis**, paste your free Gemini API key ([get one here](https://aistudio.google.com/apikey)) and say hello.

No admin rights needed. To remove it: *Settings > Apps > Jarvis Live > Uninstall*.

## Give it your own name

Jarvis does not have to be called Jarvis. Open the settings (the gear in the top bar), change the **assistant name**
and your own name, and pick a colour. It answers to the new name straight away.

## Run from source

    cd app
    python setup.py          # installs the requirements
    python main.py

To build the installer yourself: `python installer/build.py` (needs `pyinstaller` and `pillow`).

## Licence and credits

- Made by **Nur Al Mahtab**. The changes and branding by Nur Al Mahtab may be used and shared for **non-commercial**
  purposes with the credit kept (see [`LICENSE`](LICENSE)).
- Most of the code builds on an existing open-source assistant, which in turn builds on original work by **FatihMakes**.
  That code is under **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**, so this project is
  **non-commercial only**. Changes were made, and FatihMakes does not endorse this project.
- No API keys are included. You use your own Gemini key, and you are responsible for how you use an assistant that can
  control your computer.
