# Recline

An EPUB reader for VR headsets that runs in the browser (WebXR). Built for Quest 3. "Recline" is a working name.

## Run it

    npm install
    npm run dev        # http://localhost:5173
    npm run build      # static site in dist/, works from any folder on any HTTPS host

WebXR only works on HTTPS or localhost. To try a local copy on a Quest over USB (developer mode on):

    adb reverse tcp:5173 tcp:5173      # then open http://localhost:5173 in Quest Browser

## Where things are

| File | What it does |
| --- | --- |
| `src/epub.js` | Reads EPUB 2/3: spine, contents, covers, and chapters as text blocks |
| `src/layout.js` | Fonts, page colors, line breaking and pagination |
| `src/book-view.js` | Reading position, page turns, preloading |
| `src/styles.js` | Rendering styles: Page, Book, Screen |
| `src/places.js` | The gallery of environments |
| `src/reader.js` | Scene, menus, controllers, hands, mouse, VR sessions |
| `src/store.js` | Library and settings, saved in this browser |

New styles and environments are one entry each in `styles.js` and `places.js`; the menus pick them up. After adding a
place, run `npx vite --port 5199` and `npm run thumbs` to make its gallery picture.

`npx vite --port 5199` then `npm test` drives the app in an emulated Quest 3.

The sample, Moby-Dick, is public domain; `npm run sample` rebuilds it. Fonts are under the SIL Open Font License.
