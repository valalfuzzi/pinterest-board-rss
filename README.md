[Español](README.es.md) · **English**

![Pinterest boards, no token](assets/banner-en.png)

# pinterest-board-rss

Pull the latest pins from any public Pinterest board, with no API token and no login, and see them all on one image.

## What this is

A small Python script. You give it a board (like `someone/their-board` or the board's link) and it lists each pin's title, description, link and image. It can also download the images and lay them out in a numbered grid, a contact sheet, so you can look at the whole board at once.

## The problem it solves

You want to study a board (yours, a client's, a competitor's) and the official Pinterest API asks for a developer app and a token with the `boards:read` permission. Scraping services like Firecrawl refuse Pinterest. Every public board already has an RSS feed at `pinterest.com/<user>/<board>.rss`; this script reads it for you.

## What's inside

- `pinterest_board.py`: the whole tool.
- `tests/`: automatic checks that run offline against an invented sample board.

## How to install it

1. Click the green **Code** button on this page, then **Download ZIP**, and unzip it.
2. Open Terminal (Mac) or Command Prompt (Windows) in that folder. You need Python 3; Macs already have it. On Windows, type `py` wherever this page says `python3`.
3. Only if you want the contact sheet, install Pillow (an image library): `python3 -m pip install --user Pillow`

**You'll know it worked when** `python3 pinterest_board.py someone/their-board` prints the board's name, how many pins it found, and one line per pin.

## How to use it

```bash
python3 pinterest_board.py someone/their-board                  # list the pins
python3 pinterest_board.py https://www.pinterest.com/someone/their-board/ --json
python3 pinterest_board.py someone/their-board --download pins  # save the images (736 px)
python3 pinterest_board.py someone/their-board --sheet board.png
```

## See it in action

![A contact sheet of 12 sample pins in a numbered grid](assets/example.png)

*Made from invented sample tiles. With a real board, each number matches the pin's number in the list.*

```mermaid
flowchart LR
  A[Board link] --> B[RSS feed] --> C[Pin list / JSON]
  B --> D[Images at 736 px] --> E[Contact sheet PNG]
```

**It's safe because** it only reads public pages from Pinterest, needs no account or key, and only writes the files you ask for (the images folder and the PNG). It doesn't send your data anywhere.

<details>
<summary>Technical background</summary>

- **Stack:** Python 3.9+, standard library only (`urllib`, `xml.etree`). Pillow is optional, for `--sheet`.
- **How it works:** turns the input into `user/board`, fetches `https://www.pinterest.com/<user>/<board>.rss` (Pinterest redirects to a country domain; `urllib` follows it), parses each `<item>`, pulls the image URL out of the HTML in `<description>`, and swaps `/236x/` for `/736x/` to get the bigger copy. Downloads try 736 px first and fall back to 236 px.
- **Limitations:** the feed only holds the most recent pins of a board, about 26. There's no pagination: `?page`, `?count`, `?limit`, `?page_size` and `?bookmark` all return the same list. For a full board you need the official API. Secret boards have no public feed. Some pins come without an image, and the script tells you which.
- **Tests:** `python3 -m unittest discover -s tests` (offline, with a fixture feed).

</details>

## Questions and next steps

- Shared as-is: open an issue and I'll look when I can.
- MIT license.

## More tools like this

I publish free tools like this one in my newsletter, [Val en Nerd Heart](https://valatnerdheart.substack.com) (in Spanish).

## Who made it

Me, [Valeria Alfuzzi](https://www.valeriaalfuzzi.com), a Notion consultant and AI systems architect at [Nerd Heart](https://nerdheart.net). If you want something like this for your business, or have an idea to make it better, email me at [team@nerdheart.net](mailto:team@nerdheart.net) or visit [valeriaalfuzzi.com](https://www.valeriaalfuzzi.com).
