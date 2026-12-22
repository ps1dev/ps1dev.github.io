# ps1dev.github.io

The front page and the showcase of <https://tools.psx.dev/>.

## Tools

Each tool lives in its own repository and deploys to its own path under the same domain.

| Tool | What it does | Repository |
| --- | --- | --- |
| [PCSX-Redux](https://tools.psx.dev/redux/) | The PlayStation emulator and debugger, running in the browser | [pcsx-redux/pcsx-redux](https://github.com/pcsx-redux/pcsx-redux), deployed to [ps1dev/redux](https://github.com/ps1dev/redux) |
| [timweb](https://tools.psx.dev/timweb/) | TIM converter and VRAM layout editor | [ps1dev/timweb](https://github.com/ps1dev/timweb) |
| [loopy](https://tools.psx.dev/loopy/) | Audio loop point editor, aligned for the SPU | [ps1dev/loopy](https://github.com/ps1dev/loopy) |
| [clutter](https://tools.psx.dev/clutter/) | Palette animation editor | [ps1dev/clutter](https://github.com/ps1dev/clutter) |
| [shell-patcher](https://tools.psx.dev/shell-patcher/) | Replaces the shell in a BIOS ROM with a PS-EXE | [ps1dev/shell-patcher](https://github.com/ps1dev/shell-patcher) |

To add a tool, add it here, in `index.html`, and in the `PAGES` list of `build.py` (the sitemap).

## Showcase

<https://tools.psx.dev/showcase/> lists games, demos and engines made for the PlayStation, and says how much AI went
into each. Made one? [Ask to be listed](https://github.com/ps1dev/ps1dev.github.io/issues/new?template=showcase.yml).
The entry format is in [showcase/README.md](showcase/README.md).

## Building

`python3 build.py` (3.11 or later, no packages) checks the showcase entries and writes the site to `_site/`.
A push to `main` deploys it.
