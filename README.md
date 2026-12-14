# WOOP masked links (GitHub Pages)

Every row in `links.csv` becomes a masked page at `https://go.woop.world/<key>`
that shows the Gleam campaign through Gleam's Embedded Widget Code.

## Add a link

1. Open `links.csv` on GitHub, click the pencil.
2. Add a row: `key,url,mode,title,image,notes`
3. Commit to `main`. About a minute later the link is live.
   The run page under **Actions** lists every live link.

| column | meaning |
|---|---|
| key | Part after `go.woop.world/`. Optional: blank = made from the end of the Gleam URL. a-z, 0-9, `-`, `_`, `/` |
| url | The `href` from Gleam's Embedded Widget Code |
| mode | Optional, default `mask` (Gleam embedded, woop.world URL stays). iPhone/iPad and desktop Safari block the embed's cookies, so those visitors are sent straight to Gleam automatically. `redirect` = forward to Gleam |
| title | Optional. Link text from the embed code; also used in the browser tab and link previews |
| image | Optional. The `og:image` URL from Gleam's Open Graph Tags |
| notes | For people only |

To change a link, edit its row. To remove one, delete its row.

## Check locally (optional)

```bash
python scripts/build_site.py --check
```
