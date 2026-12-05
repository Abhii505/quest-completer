# Discord Quest Completer

A small Windows tool that runs a dummy process under a game's executable name so Discord's quest tracking registers it. It does not modify Discord and it does not touch the real game.

![Quest Completer](docs/screenshot.png)

## How it works

Discord looks at the processes running on your PC and matches them against the `executables` list from its detectable-games API. This app copies a tiny windowed stub into a folder using the exact executable name and path suffix from that list, launches it, and keeps it alive for the duration you pick. The stub shows a window with the game's title, counts down, and exits on its own.

The game list is pulled from Discord's public API and cached for three days. You can refresh it from the app.

## Download

Grab the latest `QuestCompleter-portable.zip` from Releases and extract it somewhere you can write to, such as Desktop or Documents. Do not put it in `Program Files`. Keep the folder structure intact:

```
QuestCompleter.exe
data/
  sleeper.exe
  games_cache.json
assets/
  app.ico
  icons/
```

Run `QuestCompleter.exe`. Windows SmartScreen will warn about an unsigned exe. Click More info, then Run anyway.

## Running from source

You need Python 3.12 with Tkinter (the standard python.org installer includes it) on Windows 10 or 11.

```
py -3.12 -m pip install -r requirements.txt
py -3.12 app.py
```

`sleeper.exe` has to exist before the app can start a game. Run the build once (see below) or place a built copy at `data/sleeper.exe`.

## Building the exe

```
py -3.12 -m pip install -r requirements.txt
py -3.12 build.py
```

Output goes to `dist/`:

- `dist/QuestCompleter.exe`
- `dist/data/sleeper.exe`
- `dist/assets/`

## Notes and limits

- Only games that Discord lists with a Windows executable are supported. Quests that rely on Steam or Rich Presence with no exe in the list will not show up.
- Discord's desktop app has to be running, with Game Activity detection enabled.
- Some games need extra files next to the exe to be detected. If a quest does not register, try another game from the list.
- The app writes dummy files into `games/` next to the exe. Delete that folder if you want to clean up.
- This is not affiliated with Discord. Using it may break Discord's terms of service. Use at your own risk.

## Credits

Icons come from [Lucide](https://lucide.dev) and are licensed under the ISC license. The icon license text is in `assets/icons/LICENSE.txt`.

## License

MIT
