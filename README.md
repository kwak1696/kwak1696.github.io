# Stick World project policies

Public informational pages for Stick World / Stick Walk, operated by `kwak1696`.

- Developer website: https://kwak1696.github.io/
- Privacy policy: https://kwak1696.github.io/privacy.html
- Terms: https://kwak1696.github.io/terms.html
- Support/data controls: https://kwak1696.github.io/support.html
- Authorized sellers: https://kwak1696.github.io/app-ads.txt

Contact published with the owner's instruction: `kwak1696@kakao.com`.

## Update

Edit `build_site.py`, update the effective date when appropriate, then run `python build_site.py` and commit generated HTML with the source. Static files are published from the root of the `main` branch using GitHub Pages. No credentials, app source, payout details, advertising scripts, analytics, games, purchases or backend services are hosted in this repository.

Keep policy statements aligned with shipped behavior. Current disclosures cover foreground GPS, optional device bearing, local map data, development-only online sharing, GMA/UMP, hosting and email inquiries. This site does not certify Google approval or replace the app's Data safety, age, consent, device-testing and production-service reviews.

GitHub Pages hosting is used for project information and documentation, not to run the game's commercial service. `app-ads.txt` discovery still depends on the developer website linked in a published store listing; a public file alone is not AdMob verification.

## Seobu driving course guide

The independent Korean A-D driving study guide is available at <https://kwak1696.github.io/seobu-road-guide/>. Its four course pages include maps, historical education video references, local roadview videos, sources and browser-local practice checklists. The [reference library](https://kwak1696.github.io/seobu-road-guide/materials/) provides readable HTML versions of the full guide, video analyses, comments, maps, roadviews and evidence records. Original downloads are secondary links on the detail pages. It does not represent the driving school or certify current lane, signal, speed, U-turn or stopping-point conditions.

Guide files are under `seobu-road-guide/`; the existing Stick World pages remain at the site root. Edit the guide content in `tools/seobu-road-guide/content.json`, then regenerate its HTML from the repository root:

```powershell
python tools/seobu-road-guide/build_site.py --output seobu-road-guide --origin https://kwak1696.github.io/seobu-road-guide
```

The guide works under the project subpath using relative asset links. Media for this public copy removes unrelated browser chrome where needed; historical road imagery, attribution, route content and full video durations are preserved. Evidence and derivative metadata are in `seobu-road-guide/assets/source/`.

`reference_pages.py` generates the library and detail pages from these retained sources without additional packages. Markdown source links are translated to published HTML pages and available media; unavailable local-only evidence is labeled instead of linking to a missing file. Reference text, navigation and original download links remain usable without JavaScript.

Practice notes are authored in `tools/seobu-road-guide/practice_notes.json`. They distinguish user experiences and suggested routines from official criteria and unconfirmed road conditions. B, C and D show the applicable note on their course pages, with the full [practice notes](https://kwak1696.github.io/seobu-road-guide/materials/practice-notes.html) in the library. C's exit routine explicitly separates departure and right-turn signals, pedestrian checks, conditional stopping and visibility without blocking the crossing. New checklist items are appended so existing saved item positions keep their meaning.

`tools/seobu-road-guide/lane_points.json` links visually reviewed Naver roadview landmarks to historical education-video lane guidance. The [lane preparation guide](https://kwak1696.github.io/seobu-road-guide/materials/lane-changes.html) and the four course pages keep the two timelines separate. A street-view camera lane or a panorama jump is not treated as a prescribed test lane or a verified lane-change maneuver. Unmatched scenes and C's held Unyang instruction remain explicit.

The [2종 자동 starting guide](https://kwak1696.github.io/seobu-road-guide/materials/automatic-start.html), authored in `tools/seobu-road-guide/automatic_start.json`, covers preparation, engine start, departure and parking. It separates general automatic-car operation from the examiner's actual instructions and vehicle-specific controls. Every course links to this common guide before the route sections.
