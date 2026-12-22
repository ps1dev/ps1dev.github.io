# Showcase entries

<https://tools.psx.dev/showcase/> is built from `entries/`: one `.toml` file per project and one picture beside it.

The easy way in is the [form](https://github.com/ps1dev/ps1dev.github.io/issues/new?template=showcase.yml).
A pull request that adds the two files works too. Rules:

- Your own work, sent by you. Nobody is listed without asking.
- Homebrew only: no commercial games, and nothing taken from one.
- The AI field is required, and it is your own statement.

| Field | |
| --- | --- |
| `name`, `author`, `about`, `url`, `licence` | Text. `about` is a sentence or three. `url` is the project page. |
| `kind` | `game`, `demo` or `engine` |
| `ai` | `none`: no AI-generated code, art, sound or text. `some`: people made most of it. `mostly`: AI made most or all of it. |
| `ai_note` | One line saying what AI was used for. Required unless `ai` is `none`. |
| `image`, `image_alt` | PNG or JPEG file name, at least 320 pixels wide, 4:3 looks best, under 600 kB. `image_alt` describes it for people who cannot see it. |
| `author_url` | Optional. |
| `play` | Optional, see below. |
| `play_note` | Optional. Anything the browser version lacks. |
| `watch` | Optional. A URL to watch it, for something the emulator page cannot run. |
| `based_on`, `includes`, `built_with` | Optional credits: `{ name = "...", url = "https://..." }` |
| `added` | Optional date. |

`play` puts a "Run in the browser" button on the entry, which opens the file in PCSX-Redux. It is either the name of a
file in `play/` or a full URL. It takes a `.ps-exe`, an `.iso`, a `.cue`, or a `.zip` holding the executable and its
PCdrv files. A file hosted elsewhere needs a server that sends `Access-Control-Allow-Origin`. GitHub Pages does,
GitHub release downloads do not.

`python3 build.py` in the root of the repository checks everything and builds the site into `_site/`.
